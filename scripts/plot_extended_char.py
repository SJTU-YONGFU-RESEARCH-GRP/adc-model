#!/usr/bin/env python3
"""Generate 5 extended standalone /dev-plot ADC characterization SVGs (and optional PNGs).

Covers the v0.3.x extensions beyond static INL/DNL and FFT:
  1. input_bw.svg         — Front-end RC -3 dB bandwidth (BW_3DB_HZ)
  2. snr_vs_fin.svg       — SNR / SINAD vs input frequency (thermal + jitter + BW)
  3. power_vs_fs.svg      — Supply power vs sample rate (IDD_STATIC_A + ENERGY_PER_CONV_J * fS)
  4. snr_vs_amplitude.svg — Dynamic range vs input amplitude (-60 dBFS to 0 dBFS)
  5. digital_timing.svg   — Real Spectre SPI waveform (BUSY, SCLK, dout_ser = 0xA55A)
"""

from __future__ import annotations

import json
import math
import re
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

COLOR_SEQ = ("#0033cc", "#cc0000", "#7f3fbf", "#e67300", "#006400")


def _apply_style(ax: plt.Axes) -> None:
    ax.grid(True, which="both", alpha=0.35, linewidth=1.1)
    ax.tick_params(axis="both", labelsize=10)
    for sp in ax.spines.values():
        sp.set_linewidth(2.0)
        sp.set_visible(True)


def _new_fig() -> tuple[plt.Figure, plt.Axes]:
    plt.rcParams.update({
        "font.family": "sans-serif",
        "font.sans-serif": ["Arial", "Liberation Sans", "DejaVu Sans"],
        "font.weight": "bold",
        "axes.labelweight": "bold",
        "axes.titleweight": "bold",
    })
    return plt.subplots(figsize=(11, 5.0))


def _save(fig: plt.Figure, svg_path: Path, png_dir: Path | None) -> None:
    fig.tight_layout()
    fig.savefig(svg_path, format="svg", bbox_inches="tight")
    if png_dir is not None:
        png_dir.mkdir(parents=True, exist_ok=True)
        fig.savefig(png_dir / f"{svg_path.stem}.png", dpi=180, bbox_inches="tight")
    plt.close(fig)


def _parse_tran_psf(path: Path, node: str) -> tuple[np.ndarray, np.ndarray]:
    text = path.read_text(encoding="utf-8", errors="ignore")
    idx = text.find("\nVALUE")
    body = text[idx + len("\nVALUE"):]
    end = body.find("\nEND")
    if end >= 0:
        body = body[:end]
    times, vals = [], []
    rx = re.compile(r'^\s*"([^"]+)"\s+(?:"[^"]+"\s+)?([^\s]+)')
    for line in body.splitlines():
        m = rx.match(line)
        if not m:
            continue
        name, val_s = m.groups()
        if val_s.startswith(('(', '"')):
            continue
        if name == "time":
            times.append(float(val_s))
        elif name == node:
            vals.append(float(val_s))
    return np.asarray(times, dtype=float), np.asarray(vals, dtype=float)


def main() -> None:
    adc_root = Path(__file__).resolve().parents[1]
    repo_root = adc_root.parents[1]
    out_svg = adc_root / "outputs" / "compare"
    out_svg.mkdir(parents=True, exist_ok=True)

    cal_file = repo_root / "calibrations" / "ad7667" / "calibrated_params.json"
    png_dir = repo_root / "calibrations" / "ad7667" / "plots" if cal_file.is_file() else None
    if cal_file.is_file():
        p = json.loads(cal_file.read_text(encoding="utf-8"))["parameters"]
    else:
        p = {
            "BITS": 16, "VREFP": 2.5, "VREFN": 0.0, "SIGMA_THERMAL": 2.5e-5,
            "JITTER_RMS": 5e-12, "BW_3DB_HZ": 13e6, "VDD_NOM": 5.0,
            "IDD_STATIC_A": 26e-6, "ENERGY_PER_CONV_J": 132.87e-9,
        }

    bits = int(p["BITS"])
    fs_range = float(p["VREFP"] - p["VREFN"])
    lsb = fs_range / ((1 << bits) - 1)
    sigma_q = lsb / math.sqrt(12.0)
    sigma_th = float(p["SIGMA_THERMAL"])
    t_j = float(p["JITTER_RMS"])
    bw_hz = float(p["BW_3DB_HZ"])
    vdd = float(p["VDD_NOM"])
    idd0 = float(p["IDD_STATIC_A"])
    e_conv = float(p["ENERGY_PER_CONV_J"])
    a_fs = 0.5 * fs_range
    a_in = a_fs * (10.0 ** (-0.5 / 20.0))

    # 1. Input Bandwidth (|H(f)| vs fIN)
    f_bw = np.logspace(4, 8.2, 400)
    h_db = -10.0 * np.log10(1.0 + (f_bw / bw_hz) ** 2)
    fig, ax = _new_fig()
    ax.semilogx(f_bw * 1e-6, h_db, color=COLOR_SEQ[0], lw=4.0, label="1st-order RC Front-End (BW_3DB_HZ)")
    ax.axhline(-3.0, color=COLOR_SEQ[1], lw=2.5, ls="--", label=f"−3 dB @ {bw_hz*1e-6:.1f} MHz")
    ax.axvline(bw_hz * 1e-6, color=COLOR_SEQ[2], lw=2.2, ls=":")
    ax.set_title("AD7667 Analog Input Bandwidth (|H(f)|)", fontsize=17)
    ax.set_xlabel("Input Frequency (MHz)", fontsize=13)
    ax.set_ylabel("Magnitude (dB)", fontsize=13)
    ax.legend(loc="best")
    _apply_style(ax)
    _save(fig, out_svg / "input_bw.svg", png_dir)

    # 2. SNR / SINAD vs Input Frequency (thermal + quantization + aperture jitter + BW)
    f_in = np.logspace(3, 7.5, 300)
    sig_rms = (a_in / math.sqrt(2.0)) / np.sqrt(1.0 + (f_in / bw_hz) ** 2)
    jitter_noise_rms = 2.0 * np.pi * f_in * t_j * (a_in / math.sqrt(2.0))
    tot_noise_rms = np.sqrt(sigma_q**2 + sigma_th**2 + jitter_noise_rms**2)
    snr_f = 20.0 * np.log10(sig_rms / tot_noise_rms)
    enob_f = (snr_f - 1.76) / 6.02
    fig, ax = _new_fig()
    ax.semilogx(f_in * 1e-3, snr_f, color=COLOR_SEQ[0], lw=4.0, label="Total SNR (Thermal + Quant + Jitter + BW)")
    ax.semilogx(f_in * 1e-3, 20.0 * np.log10((a_in / math.sqrt(2.0)) / jitter_noise_rms),
                color=COLOR_SEQ[1], lw=3.0, ls="--", label=f"Jitter Limit ({t_j*1e12:.1f} ps rms)")
    ax.axhline(89.2, color=COLOR_SEQ[2], lw=2.2, ls=":", label="EC Spec SNR = 89.2 dB @ 20 kHz")
    ax.set_title("AD7667 SNR vs. Input Frequency (Jitter & Bandwidth Limited)", fontsize=17)
    ax.set_xlabel("Input Frequency (kHz)", fontsize=13)
    ax.set_ylabel("SNR (dB)", fontsize=13)
    ax.set_ylim(30, 115)
    ax.legend(loc="best")
    _apply_style(ax)
    _save(fig, out_svg / "snr_vs_fin.svg", png_dir)

    # 3. Supply Power vs Sample Rate (1 kSPS -> 1 MSPS)
    fs_vec = np.logspace(3, 6, 200)
    p_mw = (idd0 * vdd + e_conv * fs_vec) * 1e3
    fig, ax = _new_fig()
    ax.loglog(fs_vec * 1e-3, p_mw, color=COLOR_SEQ[0], lw=4.0, label="Model Power: IDD_STATIC·VDD + E_conv·fS")
    ax.scatter([1.0, 1000.0], [0.130, 133.0], s=110, color=COLOR_SEQ[1], zorder=5, label="AD7667 EC Table (130 µW @ 1k, 133 mW @ 1M)")
    ax.set_title("AD7667 Power Dissipation vs. Sample Rate", fontsize=17)
    ax.set_xlabel("Sample Rate (kSPS)", fontsize=13)
    ax.set_ylabel("Power Dissipation (mW)", fontsize=13)
    ax.legend(loc="best")
    _apply_style(ax)
    _save(fig, out_svg / "power_vs_fs.svg", png_dir)

    # 4. SNR vs Input Amplitude (-60 dBFS -> 0 dBFS)
    amp_dbfs = np.linspace(-60.0, 0.0, 120)
    amp_v = a_fs * (10.0 ** (amp_dbfs / 20.0))
    noise_base = math.sqrt(sigma_q**2 + sigma_th**2)
    snr_amp = 20.0 * np.log10((amp_v / math.sqrt(2.0)) / noise_base)
    fig, ax = _new_fig()
    ax.plot(amp_dbfs, snr_amp, color=COLOR_SEQ[0], lw=4.0, label="SNR vs. Input Level (Model)")
    ax.scatter([-60.0, -0.5], [30.0, 89.2], s=110, color=COLOR_SEQ[1], zorder=5, label="AD7667 EC Table (30 dB @ −60 dBFS, 89.2 dB @ −0.5 dBFS)")
    ax.set_title("AD7667 SNR vs. Input Amplitude (Dynamic Range)", fontsize=17)
    ax.set_xlabel("Input Level (dBFS)", fontsize=13)
    ax.set_ylabel("SNR (dB)", fontsize=13)
    ax.legend(loc="best")
    _apply_style(ax)
    _save(fig, out_svg / "snr_vs_amplitude.svg", png_dir)

    # 5. Digital Interface SPI Timing Waveform (from real Spectre PSF)
    psf_ser = repo_root / "calibrations" / "ad7667" / "spectre" / "dig_serial_psf" / "tran_ser.tran.tran"
    if psf_ser.is_file():
        t_s, busy_s = _parse_tran_psf(psf_ser, "busy")
        _, sclk_s = _parse_tran_psf(psf_ser, "sclk")
        _, dout_s = _parse_tran_psf(psf_ser, "dout_ser")
        tu = t_s * 1e6
        fig, ax = _new_fig()
        ax.plot(tu, busy_s + 8.5, color=COLOR_SEQ[0], lw=3.2, label="BUSY (3.3 V, offset +8.5 V)")
        ax.plot(tu, sclk_s * 0.66 + 4.3, color=COLOR_SEQ[1], lw=2.5, label="SCLK (scaled, offset +4.3 V)")
        ax.plot(tu, dout_s, color=COLOR_SEQ[2], lw=3.2, label="DOUT_SER (MSB-first = 0xA55A)")
        ax.set_title("AD7667 Digital SPI Readout Timing (Spectre adc_digital_interface.va)", fontsize=17)
        ax.set_xlabel("Time (µs)", fontsize=13)
        ax.set_ylabel("Logic Voltage (stacked, V)", fontsize=13)
        ax.set_yticks([])
        ax.legend(loc="upper right", fontsize=9)
        _apply_style(ax)
        _save(fig, out_svg / "digital_timing.svg", png_dir)

    print(f"Generated 5 extended ADC characterization SVGs -> {out_svg}")


if __name__ == "__main__":
    main()
