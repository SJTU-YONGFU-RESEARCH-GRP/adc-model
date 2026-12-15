"""Oversampling Delta-Sigma (ΔΣ) behavioral ADC model.

Supports 1st-order and 2nd-order discrete-time modulators with configurable
oversampling ratio (OSR), quantizer resolution (1-bit or multi-bit), gain/offset,
input-referred thermal noise, and weak A2/A3 nonlinearity.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray

from adc_model.config import AdcConfig, AdcNoiseConfig
from adc_model.dynamic import DynamicMetrics, _find_signal_bin, _identify_harmonics
from adc_model.io import adc_capture_edge_indices, clock_pulse_waveform


@dataclass(frozen=True)
class SigmaDeltaConfig:
    """Configuration for a discrete-time oversampling ΔΣ ADC.

    Fields:
        order: Modulator loop order (1 or 2).
        osr: Oversampling ratio (``fs_hz / (2 * bw_hz)``), must be >= 2.
        quantizer_bits: Internal quantizer resolution (1 for 1-bit, or 2..8).
        vrefp: Positive reference voltage (V).
        vrefn: Negative reference voltage (V).
        gain: Input gain error (dimensionless).
        offset_v: Input-referred DC offset (V).
        fs_hz: Modulator sampling clock rate (Hz).
        input_amplitude_scale: Normalized peak input amplitude (0..1) relative to Vfs/2.
    """

    order: int = 2
    osr: int = 64
    quantizer_bits: int = 1
    vrefp: float = 1.0
    vrefn: float = 0.0
    gain: float = 1.0
    offset_v: float = 0.0
    fs_hz: float = 1.0e6
    input_amplitude_scale: float = 0.5

    def __post_init__(self) -> None:
        if self.order not in (1, 2):
            msg = f"SigmaDeltaConfig.order must be 1 or 2, got {self.order}."
            raise ValueError(msg)
        if self.osr < 2:
            msg = f"SigmaDeltaConfig.osr must be >= 2, got {self.osr}."
            raise ValueError(msg)
        if not 1 <= self.quantizer_bits <= 8:
            msg = f"SigmaDeltaConfig.quantizer_bits must be in [1, 8], got {self.quantizer_bits}."
            raise ValueError(msg)

    @property
    def bw_hz(self) -> float:
        """Signal bandwidth ``fs_hz / (2 * osr)`` (Hz)."""
        return self.fs_hz / (2.0 * self.osr)

    @property
    def vcm(self) -> float:
        """Common-mode / mid-scale voltage (V)."""
        return 0.5 * (self.vrefp + self.vrefn)

    @property
    def vfs(self) -> float:
        """Full-scale voltage span (V)."""
        return self.vrefp - self.vrefn

    @property
    def max_code(self) -> int:
        """Maximum integer code of the internal quantizer."""
        return (1 << self.quantizer_bits) - 1

    def to_adc_config(self) -> AdcConfig:
        """Return an :class:`AdcConfig` view for shared FFT/reporting helpers."""
        return AdcConfig(
            bits=self.quantizer_bits,
            vrefp=self.vrefp,
            vrefn=self.vrefn,
            gain=self.gain,
            offset_v=self.offset_v,
            fs_hz=self.fs_hz,
        )


def _quantize_normalized(v_norm: float, quantizer_bits: int) -> tuple[int, float]:
    """Quantize a normalized signal in ``[-1, 1]`` to ``(code, y_norm)``."""
    if quantizer_bits == 1:
        if v_norm >= 0.0:
            return 1, 1.0
        return 0, -1.0

    max_code = (1 << quantizer_bits) - 1
    scaled = 0.5 * (v_norm + 1.0) * max_code
    code = int(np.clip(np.floor(scaled + 0.5), 0, max_code))
    y_norm = 2.0 * (code / max_code) - 1.0
    return code, y_norm


def run_sigma_delta_modulator(
    vin: NDArray[np.float64],
    cfg: SigmaDeltaConfig,
    noise: AdcNoiseConfig | None = None,
    *,
    rng: np.random.Generator | None = None,
) -> tuple[NDArray[np.int64], NDArray[np.float64]]:
    """Run discrete-time 1st- or 2nd-order ΔΣ modulator on sampled ``vin``.

    Args:
        vin: Input voltage samples at modulator rate ``cfg.fs_hz`` (V).
        cfg: Modulator configuration.
        noise: Optional front-end thermal noise and A2/A3 nonlinearity.
        rng: Optional NumPy random generator.

    Returns:
        ``(codes, y_fb_v)`` where ``codes`` are integer quantizer outputs
        and ``y_fb_v`` is the DAC feedback voltage sequence (V).
    """
    noise_cfg = noise or AdcNoiseConfig()
    generator = rng if rng is not None else np.random.default_rng(noise_cfg.noise_seed)
    n = len(vin)
    half_fs = 0.5 * cfg.vfs

    # Front-end gain, offset, A2/A3 nonlinearity, and input-referred thermal noise.
    v_eff = cfg.gain * vin + cfg.offset_v
    if noise_cfg.nonlinearity_a2 != 0.0 or noise_cfg.nonlinearity_a3 != 0.0:
        x_norm = (v_eff - cfg.vcm) / cfg.vfs
        v_eff = v_eff + cfg.vfs * (
            noise_cfg.nonlinearity_a2 * (x_norm**2)
            + noise_cfg.nonlinearity_a3 * (x_norm**3)
        )
    if noise_cfg.sigma_thermal_v > 0.0:
        v_eff = v_eff + generator.normal(0.0, noise_cfg.sigma_thermal_v, n)

    u = (v_eff - cfg.vcm) / half_fs

    codes = np.zeros(n, dtype=np.int64)
    y_norm_seq = np.zeros(n, dtype=np.float64)

    x1 = 0.0
    x2 = 0.0
    u_prev = 0.0
    y_prev = 0.0

    for k in range(n):
        if cfg.order == 1:
            x1 = x1 + (u_prev - y_prev)
            v_q = x1
        else:
            # Boser-Wooley scaled 2nd-order loop: Y(z) = z^-1 U(z) + (1 - z^-1)^2 E(z)
            x1 = x1 + 0.5 * (u_prev - y_prev)
            x2 = x2 + x1 - 0.5 * y_prev
            v_q = 2.0 * x2

        code, y_k = _quantize_normalized(v_q, cfg.quantizer_bits)
        codes[k] = code
        y_norm_seq[k] = y_k
        u_prev = float(u[k])
        y_prev = y_k

    y_fb_v = cfg.vcm + half_fs * y_norm_seq
    return codes, y_fb_v


def sinc_decimate(
    y_v: NDArray[np.float64],
    osr: int,
    *,
    order: int = 2,
) -> NDArray[np.float64]:
    """Apply a simple cascaded moving-average (sinc^order) decimation filter.

    Args:
        y_v: Modulator output voltage sequence at ``fs_hz``.
        osr: Oversampling / decimation ratio.
        order: Filter order (1 for sinc1, 2 for sinc2, 3 for sinc3).

    Returns:
        Decimated output waveform at ``fs_hz / osr``.
    """
    filtered = np.asarray(y_v, dtype=np.float64)
    kernel = np.ones(osr, dtype=np.float64) / osr
    for _ in range(order):
        filtered = np.convolve(filtered, kernel, mode="same")
    return filtered[::osr]


def simulate_sigma_delta_dynamic(
    cfg: SigmaDeltaConfig,
    *,
    num_samples: int = 16384,
    coherent_bin: int | None = None,
    noise: AdcNoiseConfig | None = None,
    amplitude_scale: float | None = None,
    samples_per_clock: int = 1,
) -> dict[str, NDArray[np.float64]]:
    """Simulate a coherent in-band sine wave through the ΔΣ modulator.

    Args:
        cfg: ΔΣ configuration.
        num_samples: Number of modulator clock periods (power of 2 recommended).
        coherent_bin: Integer FFT bin inside the signal band ``[1, num_samples/(2*osr) - 1]``.
            Defaults to a prime bin near ``0.25 * bw_hz``.
        noise: Optional front-end noise/nonlinearity config.
        amplitude_scale: Override normalized sine amplitude (0..1 of Vfs/2).
        samples_per_clock: Waveform grid points per modulator clock period.

    Returns:
        Dictionary with ``time``, ``vin``, ``clk``, ``v_code``, ``codes``, ``fin_hz``.
    """
    max_inband_bin = max(2, (num_samples // 2) // cfg.osr - 1)
    if coherent_bin is None:
        target = max(3, max_inband_bin // 2)
        if target % 2 == 0:
            target += 1
        coherent_bin = min(target, max_inband_bin)
    if coherent_bin <= 0 or coherent_bin > max_inband_bin:
        msg = (
            f"coherent_bin={coherent_bin} must be in [1, {max_inband_bin}] "
            f"for num_samples={num_samples}, osr={cfg.osr}."
        )
        raise ValueError(msg)

    scale = cfg.input_amplitude_scale if amplitude_scale is None else amplitude_scale
    fin_hz = coherent_bin * cfg.fs_hz / num_samples
    t_edge = np.arange(num_samples, dtype=np.float64) / cfg.fs_hz
    amp_v = 0.5 * cfg.vfs * scale
    vin_edge = cfg.vcm + amp_v * np.sin(2.0 * np.pi * fin_hz * t_edge)

    codes, y_fb_v = run_sigma_delta_modulator(vin_edge, cfg, noise=noise)

    if samples_per_clock <= 1:
        time = t_edge
        vin = vin_edge
        clk = clock_pulse_waveform(time, cfg.fs_hz)
        v_code = y_fb_v
    else:
        dt = 1.0 / (cfg.fs_hz * samples_per_clock)
        time = np.arange(num_samples * samples_per_clock, dtype=np.float64) * dt
        vin = cfg.vcm + amp_v * np.sin(2.0 * np.pi * fin_hz * time)
        clk = clock_pulse_waveform(time, cfg.fs_hz)
        edge_indices = adc_capture_edge_indices(time, cfg.fs_hz, clk=clk, min_edges=num_samples)
        v_code = np.empty_like(time)
        for idx in range(len(edge_indices)):
            start = int(edge_indices[idx])
            end = int(edge_indices[idx + 1]) if idx + 1 < len(edge_indices) else len(time)
            v_code[start:end] = y_fb_v[idx]
        if edge_indices[0] > 0:
            v_code[: int(edge_indices[0])] = y_fb_v[0]

    return {
        "time": time,
        "vin": vin,
        "clk": clk,
        "v_code": v_code,
        "codes": codes.astype(np.float64),
        "fin_hz": np.array([fin_hz], dtype=np.float64),
    }


def compute_sigma_delta_metrics(
    codes: NDArray[np.int64] | NDArray[np.float64],
    cfg: SigmaDeltaConfig,
    fin_hz: float,
    *,
    num_harmonics: int = 5,
    exclude_bins: int = 0,
    min_harmonic_dbfs: float = -120.0,
) -> DynamicMetrics:
    """Compute in-band SNDR, SFDR, ENOB, and THD for an oversampled ΔΣ output.

    Integrates noise and distortion only over the signal band ``[1, bw_bin]``
    where ``bw_bin = floor((N / 2) / OSR)``. Uses a Hann window when ``exclude_bins > 0``
    or rectangular window for coherent single-tone FFTs.
    """
    codes_arr = np.asarray(codes, dtype=np.float64)
    num_samples = len(codes_arr)
    if num_samples < 32:
        msg = "Need at least 32 samples for ΔΣ FFT analysis."
        raise ValueError(msg)

    coherent_bin = int(round(fin_hz * num_samples / cfg.fs_hz))
    nyquist_bin = num_samples // 2
    bw_bin = max(coherent_bin + 1, nyquist_bin // cfg.osr)

    centered = codes_arr - np.mean(codes_arr)
    # Apply Hann window for general/SPICE captures if exclude_bins > 0; rectangular for coherent.
    if exclude_bins > 0:
        win = np.hanning(num_samples)
        win_norm = np.sum(win) / num_samples
        centered = centered * (win / win_norm)

    spectrum = np.fft.rfft(centered)
    power = np.abs(spectrum) ** 2
    power[1:-1] *= 2.0

    amplitude = max(cfg.max_code, 1) / 2.0
    full_scale_power = float((num_samples * amplitude / np.sqrt(2.0)) ** 2)
    magnitude_dbfs = 10.0 * np.log10(np.maximum(power / full_scale_power, 1.0e-30))
    if power[0] <= 1.0e-30:
        magnitude_dbfs[0] = np.nan
    freq_hz = np.fft.rfftfreq(num_samples, d=1.0 / cfg.fs_hz)

    signal_bin = _find_signal_bin(power, coherent_bin)
    sig_lo = max(1, signal_bin - exclude_bins)
    sig_hi = min(bw_bin, signal_bin + exclude_bins)
    signal_power = float(np.sum(power[sig_lo : sig_hi + 1]))

    adc_cfg = cfg.to_adc_config()
    harmonics = _identify_harmonics(
        signal_bin=signal_bin,
        num_samples=num_samples,
        fs_hz=cfg.fs_hz,
        power=power,
        magnitude_dbfs=magnitude_dbfs,
        num_harmonics=num_harmonics,
        exclude_bins=max(exclude_bins, 1),
        min_harmonic_dbfs=min_harmonic_dbfs,
    )

    inband_harmonics = [h for h in harmonics if h.order > 1 and h.bin_index <= bw_bin]
    harmonic_power = float(sum(power[h.bin_index] for h in inband_harmonics))

    # In-band SNDR includes all non-signal in-band bins (quantization noise + harmonics).
    sig_set = set(range(sig_lo, sig_hi + 1))
    noise_dist_bins = [idx for idx in range(1, bw_bin + 1) if idx not in sig_set]
    noise_dist_power = float(np.sum(power[noise_dist_bins])) if noise_dist_bins else 1.0e-30

    sndr_db = 10.0 * np.log10(signal_power / max(noise_dist_power, 1.0e-30))
    thd_db = 10.0 * np.log10(max(harmonic_power, 1.0e-30) / max(signal_power, 1.0e-30))

    spur_power = 0.0
    for idx in noise_dist_bins:
        spur_power = max(spur_power, float(power[idx]))
    sfdr_db = 10.0 * np.log10(signal_power / max(spur_power, 1.0e-30))
    enob_bits = (sndr_db - 1.76) / 6.02

    return DynamicMetrics(
        freq_hz=freq_hz,
        magnitude_dbfs=magnitude_dbfs,
        fin_hz=fin_hz,
        signal_bin=signal_bin,
        harmonics=inband_harmonics,
        sndr_db=float(sndr_db),
        sfdr_db=float(sfdr_db),
        enob_bits=float(enob_bits),
        thd_db=float(-thd_db),
    )
