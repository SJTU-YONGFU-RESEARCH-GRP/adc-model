"""Behavioral Pipelined ADC model.

Models a multi-stage pipelined ADC with configurable bits per stage,
inter-stage residue amplifier gain errors, and sub-DAC mismatch alongside
the shared analog front-end.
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
class PipelineConfig:
    """Configuration for a multi-stage Pipelined ADC.

    Fields:
        adc: Base resolution, reference, gain, offset, and sample rate.
        bits_per_stage: Bits resolved per pipeline stage (backend resolves remainder).
        stage_gain_error_sigma: Relative RMS inter-stage residue gain error
            (e.g. ``0.005`` for 0.5% RMS gain error per stage).
        sub_dac_mismatch_sigma: Relative RMS sub-DAC level mismatch (fraction of stage LSB).
        pipeline_seed: Seed for deterministic stage gain/sub-DAC error profile.
    """

    adc: AdcConfig = AdcConfig()
    bits_per_stage: int = 2
    stage_gain_error_sigma: float = 0.0
    sub_dac_mismatch_sigma: float = 0.0
    pipeline_seed: int = 202

    def __post_init__(self) -> None:
        if not 1 <= self.bits_per_stage <= self.adc.bits:
            msg = (
                f"bits_per_stage={self.bits_per_stage} must be in "
                f"[1, {self.adc.bits}]."
            )
            raise ValueError(msg)

    @property
    def stage_bits(self) -> tuple[int, ...]:
        """Return tuple of resolved bits per stage summing to ``adc.bits``."""
        remaining = self.adc.bits
        stages: list[int] = []
        while remaining > self.bits_per_stage:
            stages.append(self.bits_per_stage)
            remaining -= self.bits_per_stage
        stages.append(remaining)
        return tuple(stages)


def build_pipeline_errors(
    cfg: PipelineConfig,
) -> tuple[NDArray[np.float64], list[NDArray[np.float64]]]:
    """Generate deterministic stage gain errors and sub-DAC level errors."""
    stage_bits = cfg.stage_bits
    num_residue_stages = len(stage_bits) - 1
    rng = np.random.default_rng(cfg.pipeline_seed)

    if num_residue_stages == 0:
        return np.empty(0, dtype=np.float64), []

    gain_errors = (
        rng.normal(0.0, cfg.stage_gain_error_sigma, num_residue_stages)
        if cfg.stage_gain_error_sigma > 0.0
        else np.zeros(num_residue_stages, dtype=np.float64)
    )

    sub_dac_errors: list[NDArray[np.float64]] = []
    for b_s in stage_bits[:-1]:
        levels = 1 << b_s
        if cfg.sub_dac_mismatch_sigma > 0.0:
            errs = rng.normal(0.0, cfg.sub_dac_mismatch_sigma, levels)
        else:
            errs = np.zeros(levels, dtype=np.float64)
        sub_dac_errors.append(errs)

    return gain_errors, sub_dac_errors


def quantize_pipeline_array(
    v_front: NDArray[np.float64],
    cfg: PipelineConfig,
    *,
    gain_errors: NDArray[np.float64] | None = None,
    sub_dac_errors: list[NDArray[np.float64]] | None = None,
) -> NDArray[np.int64]:
    """Quantize front-end voltages ``v_front`` through the pipelined stages."""
    adc = cfg.adc
    stage_bits = cfg.stage_bits
    if gain_errors is None or sub_dac_errors is None:
        g_err, d_err = build_pipeline_errors(cfg)
    else:
        g_err, d_err = gain_errors, sub_dac_errors

    # Map v_front into [0, num_codes) so ideal stage floors match mid-tread round().
    residue = np.clip((v_front - adc.vrefn) / (adc.vrefp - adc.vrefn) * adc.max_code + 0.5, 0.0, adc.num_codes - 1e-12)
    # Normalize residue to [0, 1) for stage-by-stage extraction.
    residue_norm = residue / adc.num_codes

    total_code = np.zeros(len(v_front), dtype=np.float64)
    bit_weight = float(adc.num_codes)

    for s_idx, b_s in enumerate(stage_bits):
        levels = 1 << b_s
        bit_weight /= levels
        scaled = residue_norm * levels
        d_s = np.clip(np.floor(scaled), 0, levels - 1).astype(np.int64)
        total_code += d_s * bit_weight

        if s_idx < len(stage_bits) - 1:
            dac_err = d_err[s_idx][d_s] / levels
            v_sub_dac = d_s / levels + dac_err
            gain_s = levels * (1.0 + float(g_err[s_idx]))
            residue_norm = (residue_norm - v_sub_dac) * gain_s

    return np.clip(np.floor(total_code).astype(np.int64), 0, adc.max_code)


def simulate_pipeline_static(
    cfg: PipelineConfig,
    *,
    samples_per_code: int = 8,
    noise: AdcNoiseConfig | None = None,
) -> dict[str, NDArray[np.float64]]:
    """Simulate a slow ramp through the Pipelined ADC for INL/DNL characterization."""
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
    codes_at_edges = quantize_pipeline_array(v_edges, cfg)
    v_code = _expand_edge_codes(time, edge_indices, codes_at_edges, adc)
    return {
        "time": time,
        "vin": vin,
        "clk": clk,
        "v_code": v_code,
        "codes": codes_at_edges.astype(np.float64),
    }


def simulate_pipeline_dynamic(
    cfg: PipelineConfig,
    *,
    num_samples: int = 2048,
    coherent_bin: int = 311,
    noise: AdcNoiseConfig | None = None,
    amplitude_scale: float = 0.98,
) -> dict[str, NDArray[np.float64]]:
    """Simulate a coherent sine wave through the Pipelined ADC."""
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
    codes_at_edges = quantize_pipeline_array(v_edges, cfg)
    v_code = _expand_edge_codes(time, edge_indices, codes_at_edges, adc)
    return {
        "time": time,
        "vin": vin,
        "clk": clk,
        "v_code": v_code,
        "codes": codes_at_edges.astype(np.float64),
        "fin_hz": np.array([fin_hz], dtype=np.float64),
    }
