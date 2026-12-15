"""Behavioral SAR (Successive Approximation Register) ADC model.

Models binary-weighted CDAC capacitor mismatch (Pelgrom-style unit-cap
variance scaling ``sqrt(2^i) * cap_mismatch_sigma``) alongside the shared
analog front-end (aperture jitter, gain/offset, A2/A3 nonlinearity, and
input-referred thermal noise).
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray

from adc_model.config import AdcConfig, AdcNoiseConfig
from adc_model.io import (
    adc_capture_edge_indices,
    clock_pulse_waveform,
    static_capture_edge_indices,
)
from adc_model.noise import apply_analog_front_end_at_edges


@dataclass(frozen=True)
class SarConfig:
    """Configuration for a binary-weighted SAR ADC.

    Fields:
        adc: Base resolution, reference, gain, offset, and sample rate.
        cap_mismatch_sigma: Relative standard deviation of a unit capacitor
            (e.g. ``0.005`` for 0.5% unit-cap mismatch). Bit ``i`` has weight
            ``2**i + Normal(0, sqrt(2**i) * cap_mismatch_sigma)``.
        cap_mismatch_seed: Seed for deterministic CDAC mismatch profile.
    """

    adc: AdcConfig = AdcConfig()
    cap_mismatch_sigma: float = 0.0
    cap_mismatch_seed: int = 101


def build_sar_bit_weights(cfg: SarConfig) -> NDArray[np.float64]:
    """Build binary-weighted CDAC bit weights (LSB-normalized) with mismatch.

    Returns an array of length ``cfg.adc.bits`` ordered from LSB (index 0)
    to MSB (index ``bits - 1``). When ``cap_mismatch_sigma == 0``, weights
    equal ``[1, 2, 4, ..., 2**(bits-1)]``.
    """
    bits = cfg.adc.bits
    ideal = (1 << np.arange(bits, dtype=np.int64)).astype(np.float64)
    if cfg.cap_mismatch_sigma <= 0.0:
        return ideal

    rng = np.random.default_rng(cfg.cap_mismatch_seed)
    # Unit-cap variance sums across 2^i unit elements per bit capacitor.
    sigma_per_bit = np.sqrt(ideal) * cfg.cap_mismatch_sigma
    delta = rng.normal(0.0, sigma_per_bit)
    weights = np.maximum(ideal + delta, 0.1 * ideal)
    return weights


def quantize_sar_array(
    v_front: NDArray[np.float64],
    cfg: SarConfig,
    *,
    bit_weights: NDArray[np.float64] | None = None,
) -> NDArray[np.int64]:
    """Run N-step SAR binary search on front-end voltages ``v_front``."""
    adc = cfg.adc
    weights = bit_weights if bit_weights is not None else build_sar_bit_weights(cfg)
    x = (v_front - adc.vrefn) / (adc.vrefp - adc.vrefn) * adc.max_code

    codes = np.zeros(len(v_front), dtype=np.int64)
    acc = np.zeros(len(v_front), dtype=np.float64)

    for bit in range(adc.bits - 1, -1, -1):
        w = float(weights[bit])
        trial = acc + w
        # Mid-tread threshold at (trial - 0.5) LSB matches ideal round(x) when mismatch=0.
        take = x >= (trial - 0.5)
        acc = np.where(take, trial, acc)
        codes = np.where(take, codes | (1 << bit), codes)

    return np.clip(codes, 0, adc.max_code)


def _expand_edge_codes(
    time: NDArray[np.float64],
    edge_indices: NDArray[np.int64],
    codes_at_edges: NDArray[np.int64],
    adc: AdcConfig,
) -> NDArray[np.float64]:
    """Expand per-edge integer codes into a full-rate S&H ``v_code`` bus."""
    v_code = np.empty(len(time), dtype=np.float64)
    for idx in range(len(edge_indices)):
        start = int(edge_indices[idx])
        end = int(edge_indices[idx + 1]) if idx + 1 < len(edge_indices) else len(time)
        v_code[start:end] = codes_at_edges[idx] * adc.lsb
    if edge_indices[0] > 0:
        v_code[: int(edge_indices[0])] = 0.0
    return v_code


def _evaluate_front_end_at_edges(
    vin: NDArray[np.float64],
    edge_indices: NDArray[np.int64],
    adc: AdcConfig,
    noise_cfg: AdcNoiseConfig,
) -> NDArray[np.float64]:
    """Evaluate the shared analog front-end at clock edges."""
    if not noise_cfg.enabled:
        return adc.gain * vin[edge_indices] + adc.offset_v
    rng = np.random.default_rng(noise_cfg.noise_seed)
    return apply_analog_front_end_at_edges(
        vin, edge_indices, adc, noise_cfg, dt=1.0 / adc.fs_hz, rng=rng
    )


def simulate_sar_static(
    cfg: SarConfig,
    *,
    samples_per_code: int = 8,
    noise: AdcNoiseConfig | None = None,
) -> dict[str, NDArray[np.float64]]:
    """Simulate a slow ramp through the SAR ADC for INL/DNL characterization."""
    adc = cfg.adc
    noise_cfg = noise or AdcNoiseConfig()
    num_samples = adc.num_codes * samples_per_code
    time = np.arange(num_samples, dtype=np.float64) / adc.fs_hz
    vin = np.linspace(
        adc.vrefn + 0.5 * adc.lsb,
        adc.vrefp - 0.5 * adc.lsb,
        num_samples,
        dtype=np.float64,
    )
    clk = clock_pulse_waveform(time, adc.fs_hz)
    edge_indices = static_capture_edge_indices(
        num_samples,
        clk=clk,
        samples_per_code=samples_per_code,
        time=time,
        fs_hz=adc.fs_hz,
    )
    v_edges = _evaluate_front_end_at_edges(vin, edge_indices, adc, noise_cfg)
    codes_at_edges = quantize_sar_array(v_edges, cfg)
    v_code = _expand_edge_codes(time, edge_indices, codes_at_edges, adc)
    return {
        "time": time,
        "vin": vin,
        "clk": clk,
        "v_code": v_code,
        "codes": codes_at_edges.astype(np.float64),
    }


def simulate_sar_dynamic(
    cfg: SarConfig,
    *,
    num_samples: int = 2048,
    coherent_bin: int = 311,
    noise: AdcNoiseConfig | None = None,
    amplitude_scale: float = 0.98,
) -> dict[str, NDArray[np.float64]]:
    """Simulate a coherent sine wave through the SAR ADC."""
    adc = cfg.adc
    noise_cfg = noise or AdcNoiseConfig()
    fin_hz = coherent_bin * adc.fs_hz / num_samples
    time = np.arange(num_samples, dtype=np.float64) / adc.fs_hz
    vcm = 0.5 * (adc.vrefp + adc.vrefn)
    amp = 0.5 * (adc.vrefp - adc.vrefn) * amplitude_scale
    vin = vcm + amp * np.sin(2.0 * np.pi * fin_hz * time)
    clk = clock_pulse_waveform(time, adc.fs_hz)
    edge_indices = adc_capture_edge_indices(time, adc.fs_hz, clk=clk, min_edges=num_samples)
    v_edges = _evaluate_front_end_at_edges(vin, edge_indices, adc, noise_cfg)
    codes_at_edges = quantize_sar_array(v_edges, cfg)
    v_code = _expand_edge_codes(time, edge_indices, codes_at_edges, adc)
    return {
        "time": time,
        "vin": vin,
        "clk": clk,
        "v_code": v_code,
        "codes": codes_at_edges.astype(np.float64),
        "fin_hz": np.array([fin_hz], dtype=np.float64),
    }
