"""Verification tests for the oversampling ΔΣ ADC model."""

from __future__ import annotations

import numpy as np
import pytest

from adc_model.sigma_delta import (
    SigmaDeltaConfig,
    compute_sigma_delta_metrics,
    simulate_sigma_delta_dynamic,
    sinc_decimate,
)


def test_sigma_delta_invalid_config_raises() -> None:
    with pytest.raises(ValueError, match="order"):
        SigmaDeltaConfig(order=3)
    with pytest.raises(ValueError, match="osr"):
        SigmaDeltaConfig(osr=1)
    with pytest.raises(ValueError, match="quantizer_bits"):
        SigmaDeltaConfig(quantizer_bits=0)


def test_sigma_delta_first_order_osr_slope() -> None:
    """1st-order ΔΣ SNDR should improve by ~9 dB per doubling of OSR."""
    sndrs: list[float] = []
    for osr in (16, 32, 64, 128):
        cfg = SigmaDeltaConfig(order=1, osr=osr, quantizer_bits=1, input_amplitude_scale=0.5)
        wf = simulate_sigma_delta_dynamic(cfg, num_samples=16384, coherent_bin=11)
        m = compute_sigma_delta_metrics(wf["codes"], cfg, fin_hz=float(wf["fin_hz"][0]))
        sndrs.append(m.sndr_db)

    diffs = np.diff(sndrs)
    assert np.all(diffs > 6.5), f"Expected ~9 dB/octave for 1st-order ΔΣ, got {diffs}"
    assert np.all(diffs < 11.5), f"Unexpectedly steep 1st-order slope: {diffs}"


def test_sigma_delta_second_order_osr_slope_and_advantage() -> None:
    """2nd-order ΔΣ SNDR should improve by ~15 dB per octave and beat 1st-order."""
    sndrs_o2: list[float] = []
    for osr in (16, 32, 64, 128):
        cfg = SigmaDeltaConfig(order=2, osr=osr, quantizer_bits=1, input_amplitude_scale=0.5)
        wf = simulate_sigma_delta_dynamic(cfg, num_samples=16384, coherent_bin=11)
        m = compute_sigma_delta_metrics(wf["codes"], cfg, fin_hz=float(wf["fin_hz"][0]))
        sndrs_o2.append(m.sndr_db)

    diffs = np.diff(sndrs_o2)
    assert np.all(diffs > 12.5), f"Expected ~15 dB/octave for 2nd-order ΔΣ, got {diffs}"
    assert sndrs_o2[2] > 65.0  # OSR=64 2nd-order > 65 dB (>10.5 ENOB)


def test_sinc_decimate_reduces_rate_and_tracks_sine() -> None:
    cfg = SigmaDeltaConfig(order=2, osr=32, quantizer_bits=1, input_amplitude_scale=0.5)
    wf = simulate_sigma_delta_dynamic(cfg, num_samples=4096, coherent_bin=7)
    dec = sinc_decimate(wf["v_code"], cfg.osr, order=2)
    assert len(dec) == 4096 // 32
    assert 0.3 < float(np.mean(dec)) < 0.7
    assert float(np.std(dec)) > 0.1
