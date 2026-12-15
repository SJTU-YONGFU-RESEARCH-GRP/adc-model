"""Tests for the multi-condition, multi-resolution verification matrix."""

from __future__ import annotations

from pathlib import Path

from adc_model.verification_matrix import run_verification_matrix


def test_verification_matrix_quick_passes_all_cases(tmp_path: Path) -> None:
    summary = run_verification_matrix(tmp_path, quick=True)
    assert summary["total_count"] == 77
    assert summary["passed_count"] == 77

    report_path = summary["report_path"]
    assert isinstance(report_path, Path)
    assert report_path.exists()
    text = report_path.read_text(encoding="utf-8")
    assert "nyquist_6b_ideal" in text
    assert "nyquist_20b_ideal" in text
    assert "sar_12b_non_ideal" in text
    assert "pipelined_20b_non_ideal" in text
    assert "flash_8b_non_ideal" in text
    assert "lc-adc_8b_ideal" in text
    assert "lc-adc_8b_non_ideal" in text
    assert "sd_o2_3b_osr128_ideal" in text

    for plot_path in summary["plots"]:
        assert plot_path.exists()
        assert plot_path.stat().st_size > 500
