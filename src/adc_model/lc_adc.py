"""Behavioral Level-Crossing (LC) ADC model (ideal and non-ideal).

Models an asynchronous / event-driven tracking level-crossing ADC with a
feedback DAC. Supports both ideal operation (exact threshold crossings,
zero loop delay, continuous-time timestamps) and non-ideal operation:

- Feedback DAC static level mismatch (``dac_mismatch_sigma``)
- Feedback DAC 1st-order RC settling (``dac_settling_tau_s``)
- Comparator hysteresis (``hysteresis_lsb``)
- Asynchronous loop propagation delay / blind time (``loop_delay_s``)
- Timer / TDC time quantization (``timer_lsb_s``)
- Shared analog front-end thermal noise, gain, offset, and A2/A3 nonlinearity
"""

from __future__ import annotations

from dataclasses import dataclass
import math

import numpy as np
from numpy.typing import NDArray

from adc_model.config import AdcConfig, AdcNoiseConfig


@dataclass(frozen=True)
class LcAdcConfig:
    """Configuration for a tracking Level-Crossing ADC.

    Fields:
        adc: Base resolution, reference, gain, offset, and output/reference rate.
        hysteresis_lsb: Comparator hysteresis in LSBs (0.0 for ideal).
        loop_delay_s: Asynchronous loop propagation delay / blind time in seconds.
        timer_lsb_s: Time-quantization step (TDC LSB) in seconds (0.0 for ideal).
        dac_mismatch_sigma: Relative standard deviation of feedback DAC step
            mismatch in LSBs (0.0 for ideal).
        dac_mismatch_seed: Seed for deterministic DAC mismatch profile.
        dac_settling_tau_s: Feedback DAC 1st-order settling time constant in
            seconds (0.0 for instantaneous settling).
        oversample_factor: Fine continuous-time simulation grid multiplier
            relative to ``adc.fs_hz`` for crossing detection.
    """

    adc: AdcConfig = AdcConfig()
    hysteresis_lsb: float = 0.0
    loop_delay_s: float = 0.0
    timer_lsb_s: float = 0.0
    dac_mismatch_sigma: float = 0.0
    dac_mismatch_seed: int = 404
    dac_settling_tau_s: float = 0.0
    oversample_factor: int = 32
    timer_quant_mode: str = "round"

    def __post_init__(self) -> None:
        if self.hysteresis_lsb < 0.0:
            msg = f"hysteresis_lsb must be >= 0, got {self.hysteresis_lsb}"
            raise ValueError(msg)
        if self.loop_delay_s < 0.0:
            msg = f"loop_delay_s must be >= 0, got {self.loop_delay_s}"
            raise ValueError(msg)
        if self.timer_lsb_s < 0.0:
            msg = f"timer_lsb_s must be >= 0, got {self.timer_lsb_s}"
            raise ValueError(msg)
        if self.dac_mismatch_sigma < 0.0:
            msg = f"dac_mismatch_sigma must be >= 0, got {self.dac_mismatch_sigma}"
            raise ValueError(msg)
        if self.dac_settling_tau_s < 0.0:
            msg = f"dac_settling_tau_s must be >= 0, got {self.dac_settling_tau_s}"
            raise ValueError(msg)
        if self.oversample_factor < 2:
            msg = f"oversample_factor must be >= 2, got {self.oversample_factor}"
            raise ValueError(msg)
        if self.timer_quant_mode not in ("round", "ceil"):
            msg = f"timer_quant_mode must be 'round' or 'ceil', got {self.timer_quant_mode!r}"
            raise ValueError(msg)


def build_lc_dac_levels(cfg: LcAdcConfig) -> NDArray[np.float64]:
    """Build feedback DAC output voltage levels (V) for codes ``0 .. max_code``.

    When ``dac_mismatch_sigma == 0``, levels are uniformly spaced at
    ``vrefn + code * lsb``. When ``> 0``, each unit step receives Gaussian
    mismatch scaled by ``dac_mismatch_sigma * lsb``, normalized to span
    ``[vrefn, vrefp - lsb]``.
    """
    adc = cfg.adc
    num_codes = adc.num_codes
    ideal = adc.vrefn + np.arange(num_codes, dtype=np.float64) * adc.lsb
    if cfg.dac_mismatch_sigma <= 0.0 or num_codes <= 2:
        return ideal

    rng = np.random.default_rng(cfg.dac_mismatch_seed)
    steps = np.ones(num_codes - 1, dtype=np.float64)
    delta = rng.normal(0.0, cfg.dac_mismatch_sigma, size=num_codes - 1)
    steps = np.maximum(steps + delta, 0.1)
    steps *= (num_codes - 1) / float(np.sum(steps))
    levels = np.empty(num_codes, dtype=np.float64)
    levels[0] = adc.vrefn
    levels[1:] = adc.vrefn + np.cumsum(steps) * adc.lsb
    return levels


def _apply_front_end_fine_grid(
    vin: NDArray[np.float64],
    adc: AdcConfig,
    noise_cfg: AdcNoiseConfig,
) -> NDArray[np.float64]:
    """Apply gain, offset, A2/A3 nonlinearity, and thermal noise on the fine grid."""
    v = adc.gain * vin + adc.offset_v
    if not noise_cfg.enabled:
        return v

    vcm = 0.5 * (adc.vrefp + adc.vrefn)
    v_centered = v - vcm
    v = v + noise_cfg.nonlinearity_a2 * (v_centered**2) + noise_cfg.nonlinearity_a3 * (v_centered**3)
    if noise_cfg.sigma_thermal_v > 0.0:
        rng = np.random.default_rng(noise_cfg.noise_seed)
        v = v + rng.normal(0.0, noise_cfg.sigma_thermal_v, size=len(v))
    return v


def _run_lc_loop(
    t_fine: NDArray[np.float64],
    v_fine: NDArray[np.float64],
    cfg: LcAdcConfig,
) -> tuple[NDArray[np.float64], NDArray[np.int64], NDArray[np.float64], NDArray[np.int64]]:
    """Run the asynchronous level-crossing loop on a fine time grid.

    Returns:
        event_times: Quantized/interpolated event timestamps (s).
        event_codes: Integer code after each crossing.
        event_values: Exact threshold voltage at each crossing (V).
        event_dirs: Crossing direction (+1 for up, -1 for down).
    """
    adc = cfg.adc
    levels = build_lc_dac_levels(cfg)
    max_code = adc.max_code
    half_lsb = 0.5 * adc.lsb
    hyst_v = cfg.hysteresis_lsb * adc.lsb
    thresh_mag = half_lsb + hyst_v
    dt_sim = float(t_fine[1] - t_fine[0]) if len(t_fine) > 1 else 1.0 / (adc.fs_hz * cfg.oversample_factor)
    decay = float(np.exp(-dt_sim / cfg.dac_settling_tau_s)) if cfg.dac_settling_tau_s > 0.0 else 0.0

    # Initialize code to nearest level at t=0.
    code = int(np.clip(np.argmin(np.abs(levels - v_fine[0])), 0, max_code))
    v_dac = float(levels[code])
    v_dac_target = v_dac
    busy_until = -1.0

    ev_times: list[float] = []
    ev_codes: list[int] = []
    ev_vals: list[float] = []
    ev_dirs: list[int] = []

    for i in range(1, len(t_fine)):
        t_cur = float(t_fine[i])
        t_prev = float(t_fine[i - 1])

        if cfg.dac_settling_tau_s > 0.0:
            v_dac = v_dac_target + (v_dac - v_dac_target) * decay
        else:
            v_dac = v_dac_target

        if t_cur < busy_until:
            continue

        # Handle up or down threshold crossing. When loop_delay_s == 0 (ideal),
        # resolve all monotonic crossings within the fine step so finite grid
        # spacing does not cause artificial slope overload at high resolutions.
        last_dir = 0
        t_step_start = t_prev
        while True:
            if t_cur < busy_until:
                break
            err_prev = float(v_fine[i - 1]) - v_dac
            err_cur = float(v_fine[i]) - v_dac

            if last_dir >= 0 and err_cur >= thresh_mag and code < max_code:
                last_dir = 1
                denom = err_cur - err_prev
                frac = (thresh_mag - err_prev) / denom if abs(denom) > 1e-18 else 1.0
                frac = float(np.clip(frac, 0.0, 1.0))
                t_cross = max(t_step_start, t_prev + frac * (t_cur - t_prev))
                t_rec = t_cross + cfg.loop_delay_s
                if cfg.timer_lsb_s > 0.0:
                    if cfg.timer_quant_mode == "ceil":
                        t_rec = math.ceil(t_rec / cfg.timer_lsb_s - 1e-12) * cfg.timer_lsb_s
                    else:
                        t_rec = round(t_rec / cfg.timer_lsb_s) * cfg.timer_lsb_s

                code_prev = code
                code += 1
                v_dac_target = float(levels[code])
                v_dac = v_dac_target if cfg.dac_settling_tau_s == 0.0 else v_dac
                busy_until = t_cross + cfg.loop_delay_s
                t_step_start = busy_until

                v_ev = 0.5 * (float(levels[code_prev]) + float(levels[code]))
                if cfg.timer_lsb_s > 0.0 and cfg.timer_quant_mode == "ceil" and ev_times and abs(t_rec - ev_times[-1]) < 1e-15:
                    ev_codes[-1] = code
                    ev_vals[-1] = v_ev
                    ev_dirs[-1] = 1
                else:
                    ev_times.append(t_rec)
                    ev_codes.append(code)
                    ev_vals.append(v_ev)
                    ev_dirs.append(1)
            elif last_dir <= 0 and err_cur <= -thresh_mag and code > 0:
                last_dir = -1
                denom = err_cur - err_prev
                frac = (-thresh_mag - err_prev) / denom if abs(denom) > 1e-18 else 1.0
                frac = float(np.clip(frac, 0.0, 1.0))
                t_cross = max(t_step_start, t_prev + frac * (t_cur - t_prev))
                t_rec = t_cross + cfg.loop_delay_s
                if cfg.timer_lsb_s > 0.0:
                    if cfg.timer_quant_mode == "ceil":
                        t_rec = math.ceil(t_rec / cfg.timer_lsb_s - 1e-12) * cfg.timer_lsb_s
                    else:
                        t_rec = round(t_rec / cfg.timer_lsb_s) * cfg.timer_lsb_s

                code_prev = code
                code -= 1
                v_dac_target = float(levels[code])
                v_dac = v_dac_target if cfg.dac_settling_tau_s == 0.0 else v_dac
                busy_until = t_cross + cfg.loop_delay_s
                t_step_start = busy_until

                v_ev = 0.5 * (float(levels[code_prev]) + float(levels[code]))
                if cfg.timer_lsb_s > 0.0 and cfg.timer_quant_mode == "ceil" and ev_times and abs(t_rec - ev_times[-1]) < 1e-15:
                    ev_codes[-1] = code
                    ev_vals[-1] = v_ev
                    ev_dirs[-1] = -1
                else:
                    ev_times.append(t_rec)
                    ev_codes.append(code)
                    ev_vals.append(v_ev)
                    ev_dirs.append(-1)
            else:
                break

    return (
        np.asarray(ev_times, dtype=np.float64),
        np.asarray(ev_codes, dtype=np.int64),
        np.asarray(ev_vals, dtype=np.float64),
        np.asarray(ev_dirs, dtype=np.int64),
    )


def _reconstruct_uniform(
    time_out: NDArray[np.float64],
    ev_times: NDArray[np.float64],
    ev_vals: NDArray[np.float64],
    initial_val: float,
    adc: AdcConfig,
) -> tuple[NDArray[np.float64], NDArray[np.int64]]:
    """Reconstruct uniform-rate voltage and integer codes from crossing events."""
    if len(ev_times) == 0:
        v_recon = np.full(len(time_out), initial_val, dtype=np.float64)
    elif len(ev_times) == 1:
        v_recon = np.where(time_out >= ev_times[0], ev_vals[0], initial_val)
    else:
        # Ensure strictly increasing timestamps for interpolation (timer quantization
        # can coalesce adjacent events onto the same tick).
        _, unique_idx = np.unique(ev_times, return_index=True)
        t_u = ev_times[unique_idx]
        v_u = ev_vals[unique_idx]
        v_recon = np.interp(time_out, t_u, v_u, left=v_u[0], right=v_u[-1])

    codes = np.rint((v_recon - adc.vrefn) / adc.lsb).astype(np.int64)
    codes = np.clip(codes, 0, adc.max_code)
    v_code = adc.vrefn + codes * adc.lsb
    return v_code, codes


def simulate_lc_adc_static(
    cfg: LcAdcConfig,
    *,
    samples_per_code: int = 8,
    noise: AdcNoiseConfig | None = None,
) -> dict[str, NDArray[np.float64]]:
    """Simulate a slow ramp through the LC-ADC for static INL/DNL characterization."""
    adc = cfg.adc
    noise_cfg = noise or AdcNoiseConfig()
    num_samples = adc.num_codes * samples_per_code
    time = np.arange(num_samples, dtype=np.float64) / adc.fs_hz
    vin = np.linspace(
        adc.vrefn,
        adc.vrefp - 0.5 * adc.lsb,
        num_samples,
        dtype=np.float64,
    )

    osr = cfg.oversample_factor
    num_fine = (num_samples - 1) * osr + 1
    t_fine = np.linspace(time[0], time[-1], num_fine, dtype=np.float64)
    vin_fine = np.linspace(vin[0], vin[-1], num_fine, dtype=np.float64)
    v_front = _apply_front_end_fine_grid(vin_fine, adc, noise_cfg)

    ev_times, ev_codes, ev_vals, ev_dirs = _run_lc_loop(t_fine, v_front, cfg)

    # Zero-order hold on event_codes at each uniform sample for static histogram/transition INL/DNL.
    if len(ev_times) == 0:
        init_code = int(np.clip(round((v_front[0] - adc.vrefn) / adc.lsb), 0, adc.max_code))
        codes = np.full(num_samples, init_code, dtype=np.int64)
    else:
        idx = np.searchsorted(ev_times, time, side="right") - 1
        init_code = int(np.clip(round((v_front[0] - adc.vrefn) / adc.lsb), 0, adc.max_code))
        codes = np.where(idx >= 0, ev_codes[np.maximum(idx, 0)], init_code)

    v_code = adc.vrefn + codes * adc.lsb
    return {
        "time": time,
        "vin": vin,
        "v_code": v_code,
        "codes": codes.astype(np.float64),
        "event_times": ev_times,
        "event_codes": ev_codes.astype(np.float64),
        "event_values": ev_vals,
        "event_dirs": ev_dirs.astype(np.float64),
    }


def simulate_lc_adc_dynamic(
    cfg: LcAdcConfig,
    *,
    num_samples: int = 2048,
    coherent_bin: int = 17,
    noise: AdcNoiseConfig | None = None,
    amplitude_scale: float = 0.98,
) -> dict[str, NDArray[np.float64]]:
    """Simulate a coherent sine wave through the LC-ADC."""
    adc = cfg.adc
    noise_cfg = noise or AdcNoiseConfig()
    fin_hz = coherent_bin * adc.fs_hz / num_samples
    time = np.arange(num_samples, dtype=np.float64) / adc.fs_hz
    vcm = 0.5 * (adc.vrefp + adc.vrefn)
    amp = 0.5 * (adc.vrefp - adc.vrefn) * amplitude_scale
    vin = vcm + amp * np.sin(2.0 * np.pi * fin_hz * time)

    osr = cfg.oversample_factor
    num_fine = num_samples * osr
    t_fine = np.arange(num_fine, dtype=np.float64) / (adc.fs_hz * osr)
    vin_fine = vcm + amp * np.sin(2.0 * np.pi * fin_hz * t_fine)
    v_front = _apply_front_end_fine_grid(vin_fine, adc, noise_cfg)

    ev_times, ev_codes, ev_vals, ev_dirs = _run_lc_loop(t_fine, v_front, cfg)
    v_code, codes = _reconstruct_uniform(time, ev_times, ev_vals, float(v_front[0]), adc)

    return {
        "time": time,
        "vin": vin,
        "v_code": v_code,
        "codes": codes.astype(np.float64),
        "fin_hz": np.array([fin_hz], dtype=np.float64),
        "event_times": ev_times,
        "event_codes": ev_codes.astype(np.float64),
        "event_values": ev_vals,
        "event_dirs": ev_dirs.astype(np.float64),
    }
