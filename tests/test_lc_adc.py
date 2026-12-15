"""Unit tests for the ideal and non-ideal Level-Crossing ADC behavioral model."""

from __future__ import annotations

import numpy as np
import pytest

from adc_model import (
    AdcConfig,
    AdcNoiseConfig,
    LcAdcConfig,
    compute_dynamic_metrics,
    compute_inl_dnl,
    simulate_lc_adc_dynamic,
    simulate_lc_adc_static,
)
from adc_model.lc_adc import build_lc_dac_levels


def test_lc_adc_config_validation() -> None:
    with pytest.raises(ValueError, match="hysteresis_lsb"):
        LcAdcConfig(hysteresis_lsb=-0.1)
    with pytest.raises(ValueError, match="loop_delay_s"):
        LcAdcConfig(loop_delay_s=-1e-9)
    with pytest.raises(ValueError, match="timer_lsb_s"):
        LcAdcConfig(timer_lsb_s=-1e-9)
    with pytest.raises(ValueError, match="dac_mismatch_sigma"):
        LcAdcConfig(dac_mismatch_sigma=-0.01)
    with pytest.raises(ValueError, match="dac_settling_tau_s"):
        LcAdcConfig(dac_settling_tau_s=-1e-9)
    with pytest.raises(ValueError, match="oversample_factor"):
        LcAdcConfig(oversample_factor=1)


def test_lc_adc_ideal_static_and_dynamic() -> None:
    adc_cfg = AdcConfig(bits=8, fs_hz=1e6)
    cfg = LcAdcConfig(adc=adc_cfg, oversample_factor=32)

    st = simulate_lc_adc_static(cfg, samples_per_code=16)
    lin = compute_inl_dnl(st["vin"], st["codes"].astype(np.int64), adc_cfg, method="transition")
    assert lin.max_dnl_lsb < 0.2
    assert lin.max_inl_lsb < 0.6
    assert len(st["event_times"]) >= adc_cfg.num_codes - 2
    assert np.all(st["event_dirs"] == 1)

    dyn = simulate_lc_adc_dynamic(cfg, num_samples=1024, coherent_bin=17)
    m = compute_dynamic_metrics(dyn["codes"].astype(np.int64), adc_cfg, fin_hz=float(dyn["fin_hz"][0]))
    assert m.enob_bits >= adc_cfg.bits - 0.35
    assert len(dyn["event_times"]) > 0


def test_lc_adc_non_idealities_degrade_metrics() -> None:
    adc_cfg = AdcConfig(bits=8, fs_hz=1e6)
    dt_ref = 1.0 / adc_cfg.fs_hz

    ideal_cfg = LcAdcConfig(adc=adc_cfg, oversample_factor=32)
    ideal_dyn = simulate_lc_adc_dynamic(ideal_cfg, num_samples=1024, coherent_bin=17)
    ideal_m = compute_dynamic_metrics(
        ideal_dyn["codes"].astype(np.int64), adc_cfg, fin_hz=float(ideal_dyn["fin_hz"][0])
    )

    # 1. Comparator hysteresis delays crossings and degrades SNDR.
    hyst_cfg = LcAdcConfig(adc=adc_cfg, hysteresis_lsb=0.4, oversample_factor=32)
    hyst_dyn = simulate_lc_adc_dynamic(hyst_cfg, num_samples=1024, coherent_bin=17)
    hyst_m = compute_dynamic_metrics(
        hyst_dyn["codes"].astype(np.int64), adc_cfg, fin_hz=float(hyst_dyn["fin_hz"][0])
    )
    assert len(hyst_dyn["event_times"]) <= len(ideal_dyn["event_times"])
    assert hyst_m.sndr_db < ideal_m.sndr_db

    # 2. Loop delay causes missed crossings (slope overload) and degrades SNDR.
    delay_cfg = LcAdcConfig(adc=adc_cfg, loop_delay_s=0.25 * dt_ref, oversample_factor=32)
    delay_dyn = simulate_lc_adc_dynamic(delay_cfg, num_samples=1024, coherent_bin=17)
    delay_m = compute_dynamic_metrics(
        delay_dyn["codes"].astype(np.int64), adc_cfg, fin_hz=float(delay_dyn["fin_hz"][0])
    )
    assert len(delay_dyn["event_times"]) < len(ideal_dyn["event_times"])
    assert delay_m.sndr_db < ideal_m.sndr_db

    # 3. Timer quantization snaps event_times to multiples of timer_lsb_s.
    t_lsb = 0.05 * dt_ref
    timer_cfg = LcAdcConfig(adc=adc_cfg, timer_lsb_s=t_lsb, oversample_factor=32)
    timer_dyn = simulate_lc_adc_dynamic(timer_cfg, num_samples=1024, coherent_bin=17)
    timer_m = compute_dynamic_metrics(
        timer_dyn["codes"].astype(np.int64), adc_cfg, fin_hz=float(timer_dyn["fin_hz"][0])
    )
    ticks = np.rint(timer_dyn["event_times"] / t_lsb) * t_lsb
    assert np.allclose(timer_dyn["event_times"], ticks, atol=1e-15)
    assert timer_m.sndr_db < ideal_m.sndr_db

    # 4. Feedback DAC mismatch creates static DNL/INL and degrades SNDR.
    dac_cfg = LcAdcConfig(
        adc=adc_cfg, dac_mismatch_sigma=0.05, dac_mismatch_seed=404, oversample_factor=32
    )
    levels = build_lc_dac_levels(dac_cfg)
    assert len(levels) == adc_cfg.num_codes
    dac_st = simulate_lc_adc_static(dac_cfg, samples_per_code=4)
    dac_lin = compute_inl_dnl(
        dac_st["vin"], dac_st["codes"].astype(np.int64), adc_cfg, method="transition"
    )
    assert dac_lin.max_dnl_lsb > 0.01
    dac_dyn = simulate_lc_adc_dynamic(dac_cfg, num_samples=1024, coherent_bin=17)
    dac_m = compute_dynamic_metrics(
        dac_dyn["codes"].astype(np.int64), adc_cfg, fin_hz=float(dac_dyn["fin_hz"][0])
    )
    assert dac_m.sndr_db < ideal_m.sndr_db

    # 5. Analog front-end noise + nonlinearity degrades SNDR.
    noise_cfg = AdcNoiseConfig(
        sigma_thermal_v=1.5e-3,
        nonlinearity_a2=0.002,
        nonlinearity_a3=-0.005,
        noise_seed=1,
    )
    noisy_dyn = simulate_lc_adc_dynamic(
        ideal_cfg, num_samples=1024, coherent_bin=17, noise=noise_cfg
    )
    noisy_m = compute_dynamic_metrics(
        noisy_dyn["codes"].astype(np.int64), adc_cfg, fin_hz=float(noisy_dyn["fin_hz"][0])
    )
    assert noisy_m.sndr_db < ideal_m.sndr_db
