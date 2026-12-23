#!/usr/bin/env python3
"""Generate 3-engine (Python / ngspice / Spectre) SVG overlay plots for adc-model."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

_ROOT = Path(__file__).resolve().parents[1]
_SRC = _ROOT / "src"
if _SRC.is_dir() and str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

from adc_model.config import AdcConfig
from adc_model.dynamic import compute_dynamic_metrics
from adc_model.io import read_waveform_csv
from adc_model.static import compute_inl_dnl

COLORS = ("#0033cc", "#cc0000", "#7f3fbf")
LABELS = ("python", "ngspice", "spectre")
STYLES = ("-", "--", ":")
LWS = (3.0, 2.2, 2.0)


def _apply_style(ax: plt.Axes) -> None:
    ax.grid(alpha=0.35, lw=1.1)
    ax.tick_params(axis="both", labelsize=10)
    for sp in ax.spines.values():
        sp.set_linewidth(2.0)


def _new_fig() -> tuple[plt.Figure, plt.Axes]:
    plt.rcParams["font.family"] = "sans-serif"
    plt.rcParams["font.sans-serif"] = ["DejaVu Sans", "Liberation Sans", "Arial"]
    plt.rcParams["font.weight"] = "bold"
    plt.rcParams["axes.labelweight"] = "bold"
    plt.rcParams["axes.titleweight"] = "bold"
    return plt.subplots(figsize=(11, 5.0))


def _plot_static_overlays(root: Path, out_dir: Path, cfg: AdcConfig) -> None:
    dnl_fig, dnl_ax = _new_fig()
    inl_fig, inl_ax = _new_fig()
    plotted = False

    for idx, eng in enumerate(LABELS):
        csv_path = root / eng / "static_waveform.csv"
        if not csv_path.is_file():
            continue
        data = read_waveform_csv(csv_path)
        if "vin" not in data or "code" not in data:
            continue
        res = compute_inl_dnl(data["vin"], data["code"].astype(np.int64), cfg, method="histogram")
        dnl_ax.plot(
            res.codes,
            res.dnl_lsb,
            STYLES[idx],
            color=COLORS[idx],
            lw=LWS[idx],
            alpha=0.85,
            label=f"{eng} (max |DNL| = {res.max_dnl_lsb:.3f} LSB)",
        )
        inl_ax.plot(
            res.codes,
            res.inl_lsb,
            STYLES[idx],
            color=COLORS[idx],
            lw=LWS[idx],
            alpha=0.90,
            label=f"{eng} (max |INL| = {res.max_inl_lsb:.3f} LSB)",
        )
        plotted = True

    if not plotted:
        plt.close(dnl_fig)
        plt.close(inl_fig)
        return

    dnl_ax.set_xlabel("Output Code", fontsize=13)
    dnl_ax.set_ylabel("DNL (LSB)", fontsize=13)
    dnl_ax.set_title("ADC Static DNL (Python / ngspice / Spectre)", fontsize=17)
    _apply_style(dnl_ax)
    dnl_ax.legend(loc="best", fontsize=10)
    dnl_fig.tight_layout()
    dnl_fig.savefig(out_dir / "dnl_overlay.svg", format="svg")
    plt.close(dnl_fig)

    inl_ax.set_xlabel("Output Code", fontsize=13)
    inl_ax.set_ylabel("INL (LSB)", fontsize=13)
    inl_ax.set_title("ADC Static INL (Python / ngspice / Spectre)", fontsize=17)
    _apply_style(inl_ax)
    inl_ax.legend(loc="best", fontsize=10)
    inl_fig.tight_layout()
    inl_fig.savefig(out_dir / "inl_overlay.svg", format="svg")
    plt.close(inl_fig)


def _plot_spectrum_overlay(root: Path, out_dir: Path, cfg: AdcConfig) -> None:
    fig, ax = _new_fig()
    plotted = False

    for idx, eng in enumerate(LABELS):
        csv_path = root / eng / "dynamic_waveform.csv"
        if not csv_path.is_file():
            continue
        data = read_waveform_csv(csv_path)
        if "code" not in data:
            continue
        codes = data["code"].astype(np.int64)
        n = len(codes)
        fin_hz = 997 * cfg.fs_hz / n
        m = compute_dynamic_metrics(codes, cfg, fin_hz=fin_hz)
        ax.plot(
            m.freq_hz / 1e3,
            m.magnitude_dbfs,
            STYLES[idx],
            color=COLORS[idx],
            lw=1.4 if idx == 0 else 1.1,
            alpha=0.75,
            label=f"{eng} (SNDR {m.sndr_db:.2f} dB, ENOB {m.enob_bits:.2f} b)",
        )
        plotted = True

    if not plotted:
        plt.close(fig)
        return

    ax.set_ylim(-140.0, 5.0)
    ax.set_xlabel("Frequency (kHz)", fontsize=13)
    ax.set_ylabel("Magnitude (dBFS)", fontsize=13)
    ax.set_title("ADC Dynamic FFT Spectrum (Python / ngspice / Spectre)", fontsize=17)
    _apply_style(ax)
    ax.legend(loc="upper right", fontsize=9.5)
    fig.tight_layout()
    fig.savefig(out_dir / "spectrum_overlay.svg", format="svg")
    plt.close(fig)


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate 3-engine overlay SVGs for adc-model.")
    parser.add_argument("--input-root", type=Path, default=_ROOT / "outputs")
    parser.add_argument("--output-dir", type=Path, default=_ROOT / "outputs" / "compare")
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    cfg = AdcConfig(bits=10, fs_hz=1e6)
    _plot_static_overlays(args.input_root, args.output_dir, cfg)
    _plot_spectrum_overlay(args.input_root, args.output_dir, cfg)
    print(f"Wrote overlay SVGs to {args.output_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
