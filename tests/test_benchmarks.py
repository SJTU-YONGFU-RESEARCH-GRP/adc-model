"""Smoke tests for the multi-architecture and 6-20 bit cross-engine benchmarks."""

from __future__ import annotations

from pathlib import Path

from adc_model.benchmarks import run_all_benchmarks, run_cross_engine_bit_sweep


def test_run_all_benchmarks_quick_creates_report_and_svgs(tmp_path: Path) -> None:
    result = run_all_benchmarks(tmp_path, quick=True, engines=("python",))
    report_path = result["report_path"]
    assert isinstance(report_path, Path)
    assert report_path.exists()
    content = report_path.read_text(encoding="utf-8")
    assert "Nyquist (10b)" in content
    assert "SAR (10b, 3% mismatch)" in content
    assert "Pipelined (10b, 1% gain err)" in content
    assert "LC-ADC (8b, non-ideal)" in content
    assert "ΔΣ 2nd-Order (OSR=64)" in content
    assert "Resolution Sweep (6–20 Bits)" in content

    plots = result["plots"]
    assert len(plots) == 5
    for plot_path in plots:
        assert plot_path.exists()
        assert plot_path.stat().st_size > 500


def test_cross_engine_bit_sweep_reaches_20_bits_python() -> None:
    rows = run_cross_engine_bit_sweep(bits_list=(6, 12, 20), engines=("python",), quick=True)
    ideal_20 = next(r for r in rows if r.bits == 20 and r.condition == "ideal")
    nonideal_20 = next(r for r in rows if r.bits == 20 and r.condition == "non_ideal")
    assert ideal_20.enob_bits > 19.0
    assert nonideal_20.enob_bits < 14.0
