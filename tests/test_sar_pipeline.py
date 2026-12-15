"""Verification tests for SAR and Pipelined Nyquist ADC models."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import numpy as np
import pytest

from adc_model.config import AdcConfig
from adc_model.dynamic import compute_dynamic_metrics
from adc_model.model import quantize_array
from adc_model.pipeline import (
    PipelineConfig,
    quantize_pipeline_array,
    simulate_pipeline_dynamic,
    simulate_pipeline_static,
)
from adc_model.sar import (
    SarConfig,
    quantize_sar_array,
    simulate_sar_dynamic,
    simulate_sar_static,
)
from adc_model.static import compute_inl_dnl


def test_ideal_sar_matches_generic_quantizer() -> None:
    adc = AdcConfig(bits=10)
    sar_cfg = SarConfig(adc=adc, cap_mismatch_sigma=0.0)
    vin = np.linspace(adc.vrefn, adc.vrefp, 2000, dtype=np.float64)
    np.testing.assert_array_equal(
        quantize_sar_array(vin, sar_cfg),
        quantize_array(vin, adc),
    )


def test_sar_cdac_mismatch_degrades_linearity_and_sndr() -> None:
    adc = AdcConfig(bits=10)
    ideal_dyn = simulate_sar_dynamic(SarConfig(adc=adc, cap_mismatch_sigma=0.0))
    mis_cfg = SarConfig(adc=adc, cap_mismatch_sigma=0.05, cap_mismatch_seed=101)
    mis_dyn = simulate_sar_dynamic(mis_cfg)

    m_ideal = compute_dynamic_metrics(
        ideal_dyn["codes"].astype(np.int64), adc, fin_hz=float(ideal_dyn["fin_hz"][0])
    )
    m_mis = compute_dynamic_metrics(
        mis_dyn["codes"].astype(np.int64), adc, fin_hz=float(mis_dyn["fin_hz"][0])
    )
    assert m_mis.sndr_db < m_ideal.sndr_db - 2.0

    st = simulate_sar_static(mis_cfg, samples_per_code=4)
    lin = compute_inl_dnl(st["vin"], st["codes"].astype(np.int64), adc, method="transition")
    assert lin.max_dnl_lsb > 0.3
    assert lin.max_inl_lsb > 0.3


def test_ideal_pipeline_matches_generic_quantizer() -> None:
    adc = AdcConfig(bits=10)
    pipe_cfg = PipelineConfig(
        adc=adc, bits_per_stage=2, stage_gain_error_sigma=0.0, sub_dac_mismatch_sigma=0.0
    )
    vin = np.linspace(adc.vrefn, adc.vrefp, 2000, dtype=np.float64)
    np.testing.assert_array_equal(
        quantize_pipeline_array(vin, pipe_cfg),
        quantize_array(vin, adc),
    )


def test_pipeline_residue_gain_error_degrades_sndr_and_linearity() -> None:
    adc = AdcConfig(bits=10)
    ideal_dyn = simulate_pipeline_dynamic(
        PipelineConfig(adc=adc, bits_per_stage=2, stage_gain_error_sigma=0.0)
    )
    err_cfg = PipelineConfig(
        adc=adc, bits_per_stage=2, stage_gain_error_sigma=0.015, pipeline_seed=202
    )
    err_dyn = simulate_pipeline_dynamic(err_cfg)

    m_ideal = compute_dynamic_metrics(
        ideal_dyn["codes"].astype(np.int64), adc, fin_hz=float(ideal_dyn["fin_hz"][0])
    )
    m_err = compute_dynamic_metrics(
        err_dyn["codes"].astype(np.int64), adc, fin_hz=float(err_dyn["fin_hz"][0])
    )
    assert m_err.sndr_db < m_ideal.sndr_db - 5.0
    assert m_err.sfdr_db < m_ideal.sfdr_db - 5.0

    st = simulate_pipeline_static(err_cfg, samples_per_code=4)
    lin = compute_inl_dnl(st["vin"], st["codes"].astype(np.int64), adc, method="transition")
    assert lin.max_dnl_lsb > 0.5
    assert lin.max_inl_lsb > 0.5


@pytest.mark.skipif(shutil.which("ngspice") is None, reason="ngspice not installed")
@pytest.mark.parametrize("cir_name", ["sar_dynamic.cir", "pipeline_dynamic.cir"])
def test_ngspice_architecture_testbenches_run(cir_name: str) -> None:
    repo_root = Path(__file__).resolve().parents[1]
    cir_path = repo_root / "testbench" / "ngspice" / cir_name
    proc = subprocess.run(
        ["ngspice", "-b", str(cir_path)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
