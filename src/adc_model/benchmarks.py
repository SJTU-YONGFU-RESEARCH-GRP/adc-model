"""Benchmarking suite comparing Nyquist, SAR, Pipelined, and ΔΣ ADCs."""

from __future__ import annotations

from dataclasses import dataclass
import os
from pathlib import Path
import shutil
import tempfile

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from adc_model.config import AdcConfig, AdcNoiseConfig
from adc_model.dynamic import compute_dynamic_metrics
from adc_model.flash import FlashConfig, simulate_flash_dynamic, simulate_flash_static
from adc_model.io import read_waveform_csv
from adc_model.lc_adc import LcAdcConfig, simulate_lc_adc_dynamic, simulate_lc_adc_static
from adc_model.model import simulate_dynamic, simulate_static
from adc_model.ngspice_engine import run_dynamic_testbench as run_ngspice_dynamic
from adc_model.pipeline import PipelineConfig, simulate_pipeline_dynamic, simulate_pipeline_static
from adc_model.plot_style import (
    BAR_COLOR,
    FIGSIZE,
    LABEL_SIZE,
    LINE_COLORS,
    LINEWIDTH_MAIN,
    LINEWIDTH_SECONDARY,
    TITLE_SIZE,
    apply_rcparams,
    apply_style,
    downsample_stride,
)
from adc_model.sar import SarConfig, simulate_sar_dynamic, simulate_sar_static
from adc_model.sigma_delta import (
    SigmaDeltaConfig,
    compute_sigma_delta_metrics,
    simulate_sigma_delta_dynamic,
)
from adc_model.spectre_engine import run_spectre_testbench
from adc_model.static import compute_inl_dnl, decode_codes


@dataclass(frozen=True)
class ArchitectureBenchmarkRow:
    """Summary row for one ADC architecture in the benchmark table."""

    name: str
    category: str
    sndr_db: float
    sfdr_db: float
    enob_bits: float
    max_abs_dnl: float | None
    max_abs_inl: float | None


def _run_osr_sweep(
    osr_values: tuple[int, ...],
    *,
    num_samples: int = 8192,
) -> dict[str, list[float]]:
    """Sweep OSR for 1st-order ΔΣ, 2nd-order ΔΣ, and Nyquist baseline."""
    sndr_o1: list[float] = []
    sndr_o2: list[float] = []
    sndr_nyq: list[float] = []

    nyq_cfg = AdcConfig(bits=10)
    nyq_wf = simulate_dynamic(nyq_cfg, num_samples=2048, coherent_bin=311)
    nyq_m = compute_dynamic_metrics(
        decode_codes(nyq_wf["v_code"], nyq_cfg),
        nyq_cfg,
        fin_hz=float(nyq_wf["fin_hz"][0]),
    )

    for osr in osr_values:
        for order, target in ((1, sndr_o1), (2, sndr_o2)):
            sd_cfg = SigmaDeltaConfig(order=order, osr=osr, quantizer_bits=1)
            wf = simulate_sigma_delta_dynamic(sd_cfg, num_samples=num_samples, coherent_bin=7)
            m = compute_sigma_delta_metrics(
                wf["codes"], sd_cfg, fin_hz=float(wf["fin_hz"][0])
            )
            target.append(m.sndr_db)
        # Ideal Nyquist oversampling processing gain: +10*log10(OSR)
        sndr_nyq.append(nyq_m.sndr_db + 10.0 * np.log10(osr))

    return {
        "osr": [float(v) for v in osr_values],
        "order1_sndr": sndr_o1,
        "order2_sndr": sndr_o2,
        "nyquist_os_sndr": sndr_nyq,
    }


def _plot_osr_sweep(sweep: dict[str, list[float]], output_path: Path) -> None:
    """Plot SNDR vs OSR for 1st/2nd-order ΔΣ and Nyquist baseline."""
    apply_rcparams()
    fig, ax = plt.subplots(figsize=FIGSIZE)

    osr = np.asarray(sweep["osr"], dtype=np.float64)
    ax.semilogx(
        osr,
        sweep["order2_sndr"],
        color=LINE_COLORS["sndr"],
        linewidth=LINEWIDTH_MAIN,
        marker="o",
        markersize=7,
        markerfacecolor="white",
        markeredgewidth=1.5,
        label="2nd-Order ΔΣ (1-bit)",
    )
    ax.semilogx(
        osr,
        sweep["order1_sndr"],
        color=LINE_COLORS["inl"],
        linewidth=LINEWIDTH_SECONDARY,
        marker="s",
        markersize=6,
        label="1st-Order ΔΣ (1-bit)",
    )
    ax.semilogx(
        osr,
        sweep["nyquist_os_sndr"],
        color=LINE_COLORS["thd"],
        linewidth=LINEWIDTH_SECONDARY,
        linestyle="--",
        marker="^",
        markersize=6,
        label="10-bit Nyquist (+10·log10(OSR))",
    )

    ax.set_xscale("log", base=2)
    ax.set_xticks(osr)
    ax.set_xticklabels([str(int(v)) for v in osr])
    ax.set_title("Oversampling Ratio (OSR) vs. In-Band SNDR", fontsize=TITLE_SIZE)
    ax.set_xlabel("Oversampling Ratio (OSR)", fontsize=LABEL_SIZE)
    ax.set_ylabel("In-Band SNDR (dB)", fontsize=LABEL_SIZE)
    ax.legend(fontsize=10, loc="upper left")
    apply_style(ax)

    fig.tight_layout()
    fig.savefig(output_path, format="svg")
    plt.close(fig)


def _plot_architecture_comparison(
    rows: list[ArchitectureBenchmarkRow],
    output_path: Path,
) -> None:
    """Plot SNDR and ENOB comparison across ADC architectures."""
    apply_rcparams()
    fig, ax1 = plt.subplots(figsize=FIGSIZE)

    names = [r.name for r in rows]
    x = np.arange(len(names), dtype=np.float64)
    sndr = [r.sndr_db for r in rows]
    enob = [r.enob_bits for r in rows]

    bars = ax1.bar(
        x - 0.18,
        sndr,
        width=0.35,
        color=BAR_COLOR,
        edgecolor="#002080",
        linewidth=1.0,
        label="SNDR (dB)",
    )
    ax1.set_ylabel("SNDR (dB)", fontsize=LABEL_SIZE, color=BAR_COLOR)
    ax1.set_xticks(x)
    ax1.set_xticklabels(names, rotation=15, ha="right")
    ax1.set_ylim(0, max(sndr) * 1.18)
    apply_style(ax1, grid_axis="y")

    ax2 = ax1.twinx()
    ax2.plot(
        x + 0.18,
        enob,
        color=LINE_COLORS["enob"],
        linewidth=LINEWIDTH_SECONDARY,
        marker="v",
        markersize=8,
        label="ENOB (bits)",
    )
    ax2.set_ylabel("ENOB (bits)", fontsize=LABEL_SIZE, color=LINE_COLORS["enob"])
    ax2.set_ylim(0, max(enob) * 1.18)
    ax2.tick_params(axis="y", labelsize=10)

    for bar, val in zip(bars, sndr):
        ax1.text(
            bar.get_x() + bar.get_width() / 2.0,
            val + 1.0,
            f"{val:.1f}",
            ha="center",
            va="bottom",
            fontsize=9,
        )

    ax1.set_title("Dynamic Performance Across ADC Architectures", fontsize=TITLE_SIZE)
    lines1, labels1 = ax1.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax1.legend(lines1 + lines2, labels1 + labels2, loc="upper left", fontsize=10)

    fig.tight_layout()
    fig.savefig(output_path, format="svg")
    plt.close(fig)


def _plot_linearity_comparison(
    sar_lin: tuple[np.ndarray, np.ndarray],
    pipe_lin: tuple[np.ndarray, np.ndarray],
    output_path: Path,
) -> None:
    """Plot INL/DNL signatures as separate standalone SVGs (1 plot per image)."""
    apply_rcparams()

    sar_dnl, sar_inl = sar_lin
    pipe_dnl, pipe_inl = pipe_lin
    codes = np.arange(len(sar_dnl))
    stride = downsample_stride(len(codes))

    fig, ax_dnl = plt.subplots(figsize=(11, 5.0))
    ax_dnl.plot(
        codes[::stride],
        sar_dnl[::stride],
        color=LINE_COLORS["dnl"],
        linewidth=LINEWIDTH_SECONDARY,
        label="SAR (3% unit-cap mismatch)",
    )
    ax_dnl.plot(
        codes[::stride],
        pipe_dnl[::stride],
        color=LINE_COLORS["inl"],
        linewidth=LINEWIDTH_SECONDARY,
        alpha=0.85,
        label="Pipelined (1% stage gain error)",
    )
    ax_dnl.set_xlabel("Output Code", fontsize=LABEL_SIZE)
    ax_dnl.set_ylabel("DNL (LSB)", fontsize=LABEL_SIZE)
    ax_dnl.set_title("Static DNL Signatures: SAR vs. Pipelined", fontsize=TITLE_SIZE)
    ax_dnl.legend(fontsize=9, loc="upper left")
    apply_style(ax_dnl)
    fig.tight_layout()
    fig.savefig(output_path, format="svg")
    plt.close(fig)

    inl_path = output_path.with_name(f"{output_path.stem}_inl{output_path.suffix}")
    fig, ax_inl = plt.subplots(figsize=(11, 5.0))
    ax_inl.plot(
        codes[::stride],
        sar_inl[::stride],
        color=LINE_COLORS["dnl"],
        linewidth=LINEWIDTH_SECONDARY,
        label="SAR INL",
    )
    ax_inl.plot(
        codes[::stride],
        pipe_inl[::stride],
        color=LINE_COLORS["inl"],
        linewidth=LINEWIDTH_SECONDARY,
        alpha=0.85,
        label="Pipelined INL",
    )
    ax_inl.set_xlabel("Output Code", fontsize=LABEL_SIZE)
    ax_inl.set_ylabel("INL (LSB)", fontsize=LABEL_SIZE)
    ax_inl.set_title("Static INL Signatures: SAR vs. Pipelined", fontsize=TITLE_SIZE)
    ax_inl.legend(fontsize=9, loc="upper left")
    apply_style(ax_inl)
    fig.tight_layout()
    fig.savefig(inl_path, format="svg")
    plt.close(fig)


@dataclass(frozen=True)
class CrossEngineRow:
    """Cross-engine dynamic benchmark row for one (bits, condition, engine)."""

    bits: int
    condition: str
    engine: str
    sndr_db: float
    sfdr_db: float
    thd_db: float
    enob_bits: float
    delta_sndr_db: float
    delta_enob_bits: float


def detect_available_engines() -> tuple[str, ...]:
    """Return available simulation engines among ('python', 'ngspice', 'spectre')."""
    engines = ["python"]
    if shutil.which("ngspice") is not None:
        engines.append("ngspice")
    has_spectre = shutil.which("spectre") is not None
    has_lic = bool(os.environ.get("CDS_LIC_FILE") or os.environ.get("LM_LICENSE_FILE")) or Path(
        "/eda/license/cadence.dat"
    ).exists()
    if has_spectre and has_lic:
        engines.append("spectre")
    return tuple(engines)


def _evaluate_dynamic_engine(
    engine: str,
    cfg: AdcConfig,
    noise: AdcNoiseConfig,
    *,
    num_samples: int,
    coherent_bin: int,
    work_dir: Path,
) -> tuple[float, float, float, float]:
    """Run dynamic simulation on ``engine`` and return (sndr, sfdr, thd, enob)."""
    fin_hz = coherent_bin * cfg.fs_hz / num_samples
    if engine == "python":
        wf = simulate_dynamic(
            cfg, num_samples=num_samples, coherent_bin=coherent_bin, noise=noise
        )
        codes = decode_codes(wf["v_code"], cfg)
    elif engine == "ngspice":
        eng_dir = work_dir / f"ng_{cfg.bits}b"
        wf = run_ngspice_dynamic(
            output_dir=eng_dir,
            cfg=cfg,
            noise=noise,
            num_samples=num_samples,
            fin_hz=fin_hz,
            log_path=eng_dir / "logs" / "ngspice.log",
        )
        codes = decode_codes(wf["v_code"], cfg)
    elif engine == "spectre":
        repo_root = Path(__file__).resolve().parents[2]
        eng_dir = work_dir / f"sp_{cfg.bits}b"
        csv_path = eng_dir / "dynamic_waveform.csv"
        run_spectre_testbench(
            repo_root=repo_root,
            scs_path=repo_root / "testbench" / "spectre" / "dynamic_spectrum.scs",
            output_csv=csv_path,
            log_path=eng_dir / "logs" / "spectre.log",
            fs_hz=cfg.fs_hz,
            cfg=cfg,
            noise=noise,
            num_samples=num_samples,
            coherent_bin=coherent_bin,
        )
        wf = read_waveform_csv(csv_path)
        codes = decode_codes(wf["v_code"], cfg)
    else:
        msg = f"Unknown engine: {engine}"
        raise ValueError(msg)

    m = compute_dynamic_metrics(codes, cfg, fin_hz=fin_hz)
    return m.sndr_db, m.sfdr_db, m.thd_db, m.enob_bits


def run_cross_engine_bit_sweep(
    *,
    bits_list: tuple[int, ...] = (6, 8, 10, 12, 14, 16, 18, 20),
    engines: tuple[str, ...] | None = None,
    quick: bool = False,
) -> list[CrossEngineRow]:
    """Sweep 6..20 bits under ideal and non-ideal conditions across engines."""
    selected = engines if engines is not None else detect_available_engines()
    num_samples = 1024 if quick else 2048
    coherent_bin = 157 if quick else 311

    conditions = (
        ("ideal", AdcNoiseConfig()),
        (
            "non_ideal",
            AdcNoiseConfig(
                sigma_thermal_v=250e-6,
                jitter_rms_s=400e-15,
                nonlinearity_a3=-0.002,
                noise_seed=1,
            ),
        ),
    )

    rows: list[CrossEngineRow] = []
    with tempfile.TemporaryDirectory() as tmp:
        work_root = Path(tmp)
        for cond_name, noise_cfg in conditions:
            for bits in bits_list:
                cfg = AdcConfig(bits=bits)
                py_sndr = 0.0
                py_enob = 0.0
                for eng in selected:
                    sndr, sfdr, thd, enob = _evaluate_dynamic_engine(
                        eng,
                        cfg,
                        noise_cfg,
                        num_samples=num_samples,
                        coherent_bin=coherent_bin,
                        work_dir=work_root / cond_name,
                    )
                    if eng == "python":
                        py_sndr = sndr
                        py_enob = enob
                    rows.append(
                        CrossEngineRow(
                            bits=bits,
                            condition=cond_name,
                            engine=eng,
                            sndr_db=sndr,
                            sfdr_db=sfdr,
                            thd_db=thd,
                            enob_bits=enob,
                            delta_sndr_db=sndr - py_sndr,
                            delta_enob_bits=enob - py_enob,
                        )
                    )
    return rows


def _plot_bits_sweep(
    rows: list[CrossEngineRow],
    output_path: Path,
) -> None:
    """Plot SNDR and ENOB vs resolution (6..20 bits) as separate standalone SVGs."""
    apply_rcparams()

    bits_vals = sorted({r.bits for r in rows})
    engines = list(dict.fromkeys(r.engine for r in rows))
    eng_colors = {
        "python": LINE_COLORS["sndr"],
        "ngspice": LINE_COLORS["inl"],
        "spectre": LINE_COLORS["thd"],
    }
    eng_markers = {"python": "o", "ngspice": "s", "spectre": "^"}

    theo_sndr = [6.02 * b + 1.76 for b in bits_vals]

    fig_s, ax_sndr = plt.subplots(figsize=(11, 5.0))
    ax_sndr.plot(
        bits_vals, theo_sndr, color="#555555", linestyle=":", linewidth=2.0, label="Ideal 6.02N+1.76"
    )
    fig_e, ax_enob = plt.subplots(figsize=(11, 5.0))
    ax_enob.plot(
        bits_vals, bits_vals, color="#555555", linestyle=":", linewidth=2.0, label="Ideal ENOB = N"
    )

    for cond, ls in (("ideal", "-"), ("non_ideal", "--")):
        for eng in engines:
            sub = [r for r in rows if r.condition == cond and r.engine == eng]
            if not sub:
                continue
            sub.sort(key=lambda r: r.bits)
            xs = [r.bits for r in sub]
            label = f"{eng} ({cond.replace('_', '-')})"
            ax_sndr.plot(
                xs,
                [r.sndr_db for r in sub],
                color=eng_colors.get(eng, "#0033cc"),
                linestyle=ls,
                linewidth=LINEWIDTH_SECONDARY,
                marker=eng_markers.get(eng, "o"),
                markersize=5,
                label=label,
            )
            ax_enob.plot(
                xs,
                [r.enob_bits for r in sub],
                color=eng_colors.get(eng, "#0033cc"),
                linestyle=ls,
                linewidth=LINEWIDTH_SECONDARY,
                marker=eng_markers.get(eng, "o"),
                markersize=5,
                label=label,
            )

    ax_sndr.set_title("SNDR vs. Resolution (6–20 Bits)", fontsize=TITLE_SIZE)
    ax_sndr.set_xlabel("Resolution (bits)", fontsize=LABEL_SIZE)
    ax_sndr.set_ylabel("SNDR (dB)", fontsize=LABEL_SIZE)
    ax_sndr.set_xticks(bits_vals)
    ax_sndr.legend(fontsize=8.5, loc="upper left")
    apply_style(ax_sndr)
    fig_s.tight_layout()
    fig_s.savefig(output_path, format="svg")
    plt.close(fig_s)

    enob_path = output_path.with_name(f"{output_path.stem}_enob{output_path.suffix}")
    ax_enob.set_title("ENOB vs. Resolution (6–20 Bits)", fontsize=TITLE_SIZE)
    ax_enob.set_xlabel("Resolution (bits)", fontsize=LABEL_SIZE)
    ax_enob.set_ylabel("ENOB (bits)", fontsize=LABEL_SIZE)
    ax_enob.set_xticks(bits_vals)
    ax_enob.legend(fontsize=8.5, loc="upper left")
    apply_style(ax_enob)
    fig_e.tight_layout()
    fig_e.savefig(enob_path, format="svg")
    plt.close(fig_e)


def _plot_cross_engine_deltas(
    rows: list[CrossEngineRow],
    output_path: Path,
) -> None:
    """Plot |ΔSNDR| vs Python for ngspice and Spectre across 6..20 bits."""
    apply_rcparams()
    fig, ax = plt.subplots(figsize=FIGSIZE)

    bits_vals = sorted({r.bits for r in rows})
    ext_engines = [e for e in dict.fromkeys(r.engine for r in rows) if e != "python"]
    colors = {"ngspice": LINE_COLORS["inl"], "spectre": LINE_COLORS["sndr"]}
    markers = {"ngspice": "s", "spectre": "^"}

    for cond, ls in (("ideal", "-"), ("non_ideal", "--")):
        for eng in ext_engines:
            sub = [r for r in rows if r.condition == cond and r.engine == eng]
            if not sub:
                continue
            sub.sort(key=lambda r: r.bits)
            ax.plot(
                [r.bits for r in sub],
                [abs(r.delta_sndr_db) for r in sub],
                color=colors.get(eng, "#7f3fbf"),
                linestyle=ls,
                linewidth=LINEWIDTH_SECONDARY,
                marker=markers.get(eng, "o"),
                markersize=6,
                label=f"|{eng} − python| ({cond.replace('_', '-')})",
            )

    ax.set_title("Cross-Engine Parity: |ΔSNDR| vs. Python (6–20 Bits)", fontsize=TITLE_SIZE)
    ax.set_xlabel("Resolution (bits)", fontsize=LABEL_SIZE)
    ax.set_ylabel("|ΔSNDR| (dB)", fontsize=LABEL_SIZE)
    ax.set_xticks(bits_vals)
    if ext_engines:
        ax.legend(fontsize=9, loc="upper left")
    apply_style(ax)

    fig.tight_layout()
    fig.savefig(output_path, format="svg")
    plt.close(fig)


def run_all_benchmarks(
    output_dir: Path,
    *,
    quick: bool = False,
    cross_engine: bool = True,
    engines: tuple[str, ...] | None = None,
) -> dict[str, object]:
    """Run all architecture benchmarks, write SVG plots and ``BENCHMARK.md``."""
    output_dir.mkdir(parents=True, exist_ok=True)
    nyq_samples = 1024 if quick else 2048
    nyq_bin = 157 if quick else 311
    sd_samples = 4096 if quick else 16384
    osr_values = (8, 16, 32, 64, 128) if quick else (8, 16, 32, 64, 128, 256)
    ramp_spc = 2 if quick else 4

    adc_cfg = AdcConfig(bits=10)
    noise_cfg = AdcNoiseConfig(sigma_thermal_v=150e-6, jitter_rms_s=300e-15, noise_seed=1)

    # 1. Generic Nyquist
    nyq_dyn = simulate_dynamic(
        adc_cfg, num_samples=nyq_samples, coherent_bin=nyq_bin, noise=noise_cfg
    )
    nyq_m = compute_dynamic_metrics(
        decode_codes(nyq_dyn["v_code"], adc_cfg),
        adc_cfg,
        fin_hz=float(nyq_dyn["fin_hz"][0]),
    )
    nyq_st = simulate_static(adc_cfg, samples_per_code=ramp_spc, noise=noise_cfg)
    nyq_lin = compute_inl_dnl(
        nyq_st["vin"], decode_codes(nyq_st["v_code"], adc_cfg), adc_cfg, method="auto"
    )

    # 2. SAR (3% unit-cap mismatch)
    sar_cfg = SarConfig(adc=adc_cfg, cap_mismatch_sigma=0.03, cap_mismatch_seed=101)
    sar_dyn = simulate_sar_dynamic(
        sar_cfg, num_samples=nyq_samples, coherent_bin=nyq_bin, noise=noise_cfg
    )
    sar_m = compute_dynamic_metrics(
        sar_dyn["codes"].astype(np.int64),
        adc_cfg,
        fin_hz=float(sar_dyn["fin_hz"][0]),
    )
    sar_st = simulate_sar_static(sar_cfg, samples_per_code=ramp_spc)
    sar_lin = compute_inl_dnl(
        sar_st["vin"], sar_st["codes"].astype(np.int64), adc_cfg, method="transition"
    )

    # 3. Pipelined (1% stage gain error)
    pipe_cfg = PipelineConfig(
        adc=adc_cfg, bits_per_stage=2, stage_gain_error_sigma=0.01, pipeline_seed=202
    )
    pipe_dyn = simulate_pipeline_dynamic(
        pipe_cfg, num_samples=nyq_samples, coherent_bin=nyq_bin, noise=noise_cfg
    )
    pipe_m = compute_dynamic_metrics(
        pipe_dyn["codes"].astype(np.int64),
        adc_cfg,
        fin_hz=float(pipe_dyn["fin_hz"][0]),
    )
    pipe_st = simulate_pipeline_static(pipe_cfg, samples_per_code=ramp_spc)
    pipe_lin = compute_inl_dnl(
        pipe_st["vin"], pipe_st["codes"].astype(np.int64), adc_cfg, method="transition"
    )

    # 3b. Flash (8b, 0.25 LSB comparator offset + 1% resistor ladder mismatch)
    flash_adc = AdcConfig(bits=8)
    flash_cfg = FlashConfig(
        adc=flash_adc,
        comparator_offset_sigma_lsb=0.25,
        resistor_mismatch_sigma=0.01,
        flash_seed=303,
    )
    flash_dyn = simulate_flash_dynamic(
        flash_cfg, num_samples=nyq_samples, coherent_bin=nyq_bin, noise=noise_cfg
    )
    flash_m = compute_dynamic_metrics(
        flash_dyn["codes"].astype(np.int64),
        flash_adc,
        fin_hz=float(flash_dyn["fin_hz"][0]),
    )
    flash_st = simulate_flash_static(flash_cfg, samples_per_code=ramp_spc)
    flash_lin = compute_inl_dnl(
        flash_st["vin"], flash_st["codes"].astype(np.int64), flash_adc, method="transition"
    )

    # 3c. Level-Crossing ADC (8b, hysteresis + loop delay + timer + DAC mismatch/settling)
    lc_adc = AdcConfig(bits=8)
    dt_lc = 1.0 / lc_adc.fs_hz
    lc_cfg = LcAdcConfig(
        adc=lc_adc,
        hysteresis_lsb=0.15,
        loop_delay_s=0.01 * dt_lc,
        timer_lsb_s=0.01 * dt_lc,
        dac_mismatch_sigma=0.02,
        dac_mismatch_seed=404,
        dac_settling_tau_s=0.005 * dt_lc,
        oversample_factor=32,
    )
    lc_dyn = simulate_lc_adc_dynamic(
        lc_cfg, num_samples=nyq_samples, coherent_bin=17 if quick else 31, noise=noise_cfg
    )
    lc_m = compute_dynamic_metrics(
        lc_dyn["codes"].astype(np.int64),
        lc_adc,
        fin_hz=float(lc_dyn["fin_hz"][0]),
    )
    lc_st = simulate_lc_adc_static(lc_cfg, samples_per_code=ramp_spc)
    lc_lin = compute_inl_dnl(
        lc_st["vin"], lc_st["codes"].astype(np.int64), lc_adc, method="transition"
    )

    # 4. Oversampling ΔΣ (1st & 2nd order, OSR=64)
    sd1_cfg = SigmaDeltaConfig(order=1, osr=64, quantizer_bits=1)
    sd1_dyn = simulate_sigma_delta_dynamic(sd1_cfg, num_samples=sd_samples, coherent_bin=11)
    sd1_m = compute_sigma_delta_metrics(
        sd1_dyn["codes"], sd1_cfg, fin_hz=float(sd1_dyn["fin_hz"][0])
    )

    sd2_cfg = SigmaDeltaConfig(order=2, osr=64, quantizer_bits=1)
    sd2_dyn = simulate_sigma_delta_dynamic(sd2_cfg, num_samples=sd_samples, coherent_bin=11)
    sd2_m = compute_sigma_delta_metrics(
        sd2_dyn["codes"], sd2_cfg, fin_hz=float(sd2_dyn["fin_hz"][0])
    )

    rows = [
        ArchitectureBenchmarkRow(
            name="Nyquist (10b)",
            category="Nyquist",
            sndr_db=nyq_m.sndr_db,
            sfdr_db=nyq_m.sfdr_db,
            enob_bits=nyq_m.enob_bits,
            max_abs_dnl=nyq_lin.max_dnl_lsb,
            max_abs_inl=nyq_lin.max_inl_lsb,
        ),
        ArchitectureBenchmarkRow(
            name="SAR (10b, 3% mismatch)",
            category="Nyquist SAR",
            sndr_db=sar_m.sndr_db,
            sfdr_db=sar_m.sfdr_db,
            enob_bits=sar_m.enob_bits,
            max_abs_dnl=sar_lin.max_dnl_lsb,
            max_abs_inl=sar_lin.max_inl_lsb,
        ),
        ArchitectureBenchmarkRow(
            name="Pipelined (10b, 1% gain err)",
            category="Nyquist Pipelined",
            sndr_db=pipe_m.sndr_db,
            sfdr_db=pipe_m.sfdr_db,
            enob_bits=pipe_m.enob_bits,
            max_abs_dnl=pipe_lin.max_dnl_lsb,
            max_abs_inl=pipe_lin.max_inl_lsb,
        ),
        ArchitectureBenchmarkRow(
            name="Flash (8b, 0.25 LSB comp σ)",
            category="Nyquist Flash",
            sndr_db=flash_m.sndr_db,
            sfdr_db=flash_m.sfdr_db,
            enob_bits=flash_m.enob_bits,
            max_abs_dnl=flash_lin.max_dnl_lsb,
            max_abs_inl=flash_lin.max_inl_lsb,
        ),
        ArchitectureBenchmarkRow(
            name="LC-ADC (8b, non-ideal)",
            category="Event-Driven LC",
            sndr_db=lc_m.sndr_db,
            sfdr_db=lc_m.sfdr_db,
            enob_bits=lc_m.enob_bits,
            max_abs_dnl=lc_lin.max_dnl_lsb,
            max_abs_inl=lc_lin.max_inl_lsb,
        ),
        ArchitectureBenchmarkRow(
            name="ΔΣ 1st-Order (OSR=64)",
            category="Oversampling",
            sndr_db=sd1_m.sndr_db,
            sfdr_db=sd1_m.sfdr_db,
            enob_bits=sd1_m.enob_bits,
            max_abs_dnl=None,
            max_abs_inl=None,
        ),
        ArchitectureBenchmarkRow(
            name="ΔΣ 2nd-Order (OSR=64)",
            category="Oversampling",
            sndr_db=sd2_m.sndr_db,
            sfdr_db=sd2_m.sfdr_db,
            enob_bits=sd2_m.enob_bits,
            max_abs_dnl=None,
            max_abs_inl=None,
        ),
    ]

    sweep = _run_osr_sweep(osr_values, num_samples=4096 if quick else 16384)

    osr_svg = output_dir / "osr_sweep.svg"
    arch_svg = output_dir / "architecture_comparison.svg"
    lin_svg = output_dir / "linearity_comparison.svg"
    _plot_osr_sweep(sweep, osr_svg)
    _plot_architecture_comparison(rows, arch_svg)
    _plot_linearity_comparison(
        (sar_lin.dnl_lsb, sar_lin.inl_lsb), (pipe_lin.dnl_lsb, pipe_lin.inl_lsb), lin_svg
    )

    plots = [osr_svg, arch_svg, lin_svg]
    cross_rows: list[CrossEngineRow] = []
    if cross_engine:
        bits_list = (6, 10, 14, 20) if quick else (6, 8, 10, 12, 14, 16, 18, 20)
        cross_rows = run_cross_engine_bit_sweep(
            bits_list=bits_list, engines=engines, quick=quick
        )
        bits_svg = output_dir / "bits_sweep.svg"
        cross_svg = output_dir / "engine_cross_benchmark.svg"
        _plot_bits_sweep(cross_rows, bits_svg)
        _plot_cross_engine_deltas(cross_rows, cross_svg)
        plots.extend([bits_svg, cross_svg])

    lines = [
        "# ADC Architecture Benchmark Report",
        "",
        "## Dynamic & Static Summary",
        "",
        "| Architecture | Category | SNDR (dB) | SFDR (dB) | ENOB (bits) | Max \\|DNL\\| (LSB) | Max \\|INL\\| (LSB) |",
        "| --- | --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for r in rows:
        dnl_str = f"{r.max_abs_dnl:.3f}" if r.max_abs_dnl is not None else "—"
        inl_str = f"{r.max_abs_inl:.3f}" if r.max_abs_inl is not None else "—"
        lines.append(
            f"| {r.name} | {r.category} | {r.sndr_db:.2f} | {r.sfdr_db:.2f} | "
            f"{r.enob_bits:.2f} | {dnl_str} | {inl_str} |"
        )

    if cross_rows:
        lines.extend(
            [
                "",
                "## Resolution Sweep (6–20 Bits) & Cross-Engine Parity",
                "",
                "| Bits | Condition | Engine | SNDR (dB) | SFDR (dB) | THD (dB) | ENOB (bits) | ΔSNDR vs Python (dB) | ΔENOB vs Python |",
                "| ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |",
            ]
        )
        for cr in cross_rows:
            lines.append(
                f"| {cr.bits} | {cr.condition} | `{cr.engine}` | {cr.sndr_db:.2f} | "
                f"{cr.sfdr_db:.2f} | {cr.thd_db:.2f} | {cr.enob_bits:.2f} | "
                f"{cr.delta_sndr_db:+.3f} | {cr.delta_enob_bits:+.3f} |"
            )

    lines.extend(
        [
            "",
            "## Figures",
            "",
            f"- [OSR Sweep]({osr_svg.name})",
            f"- [Architecture Comparison]({arch_svg.name})",
            f"- [Static Linearity Comparison]({lin_svg.name})",
        ]
    )
    if cross_rows:
        lines.extend(
            [
                f"- [6–20 Bit Resolution Sweep]({bits_svg.name})",
                f"- [Cross-Engine Parity (Python / ngspice / Spectre)]({cross_svg.name})",
            ]
        )
    lines.append("")
    report_path = output_dir / "BENCHMARK.md"
    report_path.write_text("\n".join(lines), encoding="utf-8")

    return {
        "rows": rows,
        "sweep": sweep,
        "cross_rows": cross_rows,
        "report_path": report_path,
        "plots": plots,
    }
