"""Verification tests for the behavioral Flash ADC model."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import numpy as np
import pytest

from adc_model.config import AdcConfig
from adc_model.dynamic import compute_dynamic_metrics
from adc_model.flash import (
    FlashConfig,
    quantize_flash_array,
    simulate_flash_dynamic,
    simulate_flash_static,
)
from adc_model.model import quantize_array
from adc_model.static import compute_inl_dnl


def test_ideal_flash_matches_generic_quantizer() -> None:
    adc = AdcConfig(bits=8)
    flash_cfg = FlashConfig(adc=adc, comparator_offset_sigma_lsb=0.0, resistor_mismatch_sigma=0.0)
    vin = np.linspace(adc.vrefn, adc.vrefp, 2000, dtype=np.float64)
    np.testing.assert_array_equal(
        quantize_flash_array(vin, flash_cfg),
        quantize_array(vin, adc),
    )


def test_flash_mismatch_degrades_linearity_and_sndr() -> None:
    adc = AdcConfig(bits=8)
    ideal_dyn = simulate_flash_dynamic(FlashConfig(adc=adc))
    mis_cfg = FlashConfig(
        adc=adc,
        comparator_offset_sigma_lsb=0.35,
        resistor_mismatch_sigma=0.02,
        flash_seed=303,
    )
    mis_dyn = simulate_flash_dynamic(mis_cfg)

    m_ideal = compute_dynamic_metrics(
        ideal_dyn["codes"].astype(np.int64), adc, fin_hz=float(ideal_dyn["fin_hz"][0])
    )
    m_mis = compute_dynamic_metrics(
        mis_dyn["codes"].astype(np.int64), adc, fin_hz=float(mis_dyn["fin_hz"][0])
    )
    assert m_mis.sndr_db < m_ideal.sndr_db - 2.0

    st = simulate_flash_static(mis_cfg, samples_per_code=4)
    lin = compute_inl_dnl(st["vin"], st["codes"].astype(np.int64), adc, method="transition")
    assert lin.max_dnl_lsb > 0.3
    assert lin.max_inl_lsb > 0.3


@pytest.mark.skipif(shutil.which("ngspice") is None, reason="ngspice not installed")
def test_ngspice_flash_testbench_runs() -> None:
    repo_root = Path(__file__).resolve().parents[1]
    cir_path = repo_root / "testbench" / "ngspice" / "flash_dynamic.cir"
    proc = subprocess.run(
        ["ngspice", "-b", str(cir_path)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
