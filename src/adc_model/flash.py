"""Behavioral Flash ADC model.

Models a parallel comparator-array Flash ADC with:
  - Resistor-ladder tap mismatch (``resistor_mismatch_sigma``) causing smooth
    correlated INL bowing.
  - Per-comparator input-referred offset mismatch (``comparator_offset_sigma_lsb``)
    causing uncorrelated DNL and thermometer bubble errors.
  - Ones-counter (Wallace-tree style) thermometer-to-binary encoding.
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
from adc_model.sar import _evaluate_front_end_at_edges, _expand_edge_codes


@dataclass(frozen=True)
class FlashConfig:
    """Configuration for a parallel Flash ADC.

    Fields:
        adc: Base resolution, reference, gain, offset, and sample rate.
        comparator_offset_sigma_lsb: RMS input-referred offset per comparator (LSB).
        resistor_mismatch_sigma: Relative RMS unit-resistor mismatch in the ladder.
        flash_seed: Seed for deterministic ladder and comparator offset profile.
    """

    adc: AdcConfig = AdcConfig(bits=8)
    comparator_offset_sigma_lsb: float = 0.0
    resistor_mismatch_sigma: float = 0.0
    flash_seed: int = 303


def build_flash_thresholds(cfg: FlashConfig) -> NDArray[np.float64]:
    """Build ``2^N - 1`` comparator threshold voltages (V).

    When both mismatch parameters are zero, thresholds are placed at
    ``vrefn + (k + 0.5) * lsb`` for ``k = 0 .. max_code - 1``, matching
    ideal mid-tread quantization.
    """
    adc = cfg.adc
    num_comp = adc.max_code
    rng = np.random.default_rng(cfg.flash_seed)

    if cfg.resistor_mismatch_sigma > 0.0:
        # 2*num_comp half-LSB unit resistors so taps sit at (k + 0.5) LSB nominally.
        num_res = 2 * num_comp
        r_units = np.maximum(
            1.0 + rng.normal(0.0, cfg.resistor_mismatch_sigma, num_res),
            0.1,
        )
        cum_r = np.cumsum(r_units)
        total_r = float(cum_r[-1])
        tap_indices = np.arange(0, num_res, 2)  # 1st, 3rd, 5th, ... unit taps
        taps = adc.vrefn + (adc.vrefp - adc.vrefn) * (cum_r[tap_indices] / total_r)
    else:
        taps = adc.vrefn + (np.arange(num_comp, dtype=np.float64) + 0.5) * adc.lsb

    if cfg.comparator_offset_sigma_lsb > 0.0:
        offsets_v = rng.normal(0.0, cfg.comparator_offset_sigma_lsb * adc.lsb, num_comp)
        taps = taps + offsets_v

    return taps


def quantize_flash_array(
    v_front: NDArray[np.float64],
    cfg: FlashConfig,
    *,
    thresholds: NDArray[np.float64] | None = None,
) -> NDArray[np.int64]:
    """Quantize ``v_front`` using ``2^N - 1`` parallel comparators + ones counter."""
    thresh = thresholds if thresholds is not None else build_flash_thresholds(cfg)
    # Broadcast comparison: (num_samples, num_comparators)
    fired = v_front[:, None] >= thresh[None, :]
    codes = np.sum(fired, axis=1, dtype=np.int64)
    return np.clip(codes, 0, cfg.adc.max_code)


def simulate_flash_static(
    cfg: FlashConfig,
    *,
    samples_per_code: int = 8,
    noise: AdcNoiseConfig | None = None,
) -> dict[str, NDArray[np.float64]]:
    """Simulate a slow ramp through the Flash ADC for INL/DNL characterization."""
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
    codes_at_edges = quantize_flash_array(v_edges, cfg)
    v_code = _expand_edge_codes(time, edge_indices, codes_at_edges, adc)
    return {
        "time": time,
        "vin": vin,
        "clk": clk,
        "v_code": v_code,
        "codes": codes_at_edges.astype(np.float64),
    }


def simulate_flash_dynamic(
    cfg: FlashConfig,
    *,
    num_samples: int = 2048,
    coherent_bin: int = 311,
    noise: AdcNoiseConfig | None = None,
    amplitude_scale: float = 0.98,
) -> dict[str, NDArray[np.float64]]:
    """Simulate a coherent sine wave through the Flash ADC."""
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
    codes_at_edges = quantize_flash_array(v_edges, cfg)
    v_code = _expand_edge_codes(time, edge_indices, codes_at_edges, adc)
    return {
        "time": time,
        "vin": vin,
        "clk": clk,
        "v_code": v_code,
        "codes": codes_at_edges.astype(np.float64),
        "fin_hz": np.array([fin_hz], dtype=np.float64),
    }
