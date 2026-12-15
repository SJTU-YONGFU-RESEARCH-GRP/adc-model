"""Multi-architecture, multi-resolution, ideal vs non-ideal verification matrix."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from adc_model.config import AdcConfig, AdcNoiseConfig
from adc_model.dynamic import compute_dynamic_metrics, plot_spectrum
from adc_model.flash import FlashConfig, simulate_flash_dynamic, simulate_flash_static
from adc_model.lc_adc import LcAdcConfig, simulate_lc_adc_dynamic, simulate_lc_adc_static
from adc_model.model import simulate_dynamic, simulate_static
from adc_model.pipeline import PipelineConfig, simulate_pipeline_dynamic, simulate_pipeline_static
from adc_model.plot_style import (
    FIGSIZE,
    LABEL_SIZE,
    LINE_COLORS,
    LINEWIDTH_MAIN,
    LINEWIDTH_SECONDARY,
    TITLE_SIZE,
    apply_rcparams,
    apply_style,
)
from adc_model.sar import SarConfig, simulate_sar_dynamic, simulate_sar_static
from adc_model.sigma_delta import (
    SigmaDeltaConfig,
    compute_sigma_delta_metrics,
    simulate_sigma_delta_dynamic,
)
from adc_model.static import compute_inl_dnl, decode_codes, plot_inl_dnl


@dataclass(frozen=True)
class MatrixCaseResult:
    """Verification result for a single (architecture, resolution/OSR, condition) case."""

    case_id: str
    architecture: str
    resolution_or_osr: str
    condition: str
    sndr_db: float
    sfdr_db: float
    thd_db: float
    enob_bits: float
    max_dnl_lsb: float | None
    max_inl_lsb: float | None
    passed: bool
    notes: str


def _nyquist_noise(condition: str) -> AdcNoiseConfig:
    if condition == "ideal":
        return AdcNoiseConfig()
    return AdcNoiseConfig(
        sigma_thermal_v=250e-6,
        jitter_rms_s=400e-15,
        nonlinearity_a2=0.0005,
        nonlinearity_a3=-0.002,
        dnl_sigma_lsb=0.08,
        noise_seed=1,
    )


def _run_nyquist_family_case(
    arch: str,
    bits: int,
    condition: str,
    case_dir: Path,
    *,
    quick: bool,
) -> MatrixCaseResult:
    adc_cfg = AdcConfig(bits=bits)
    noise_cfg = _nyquist_noise(condition)
    num_samples = 1024 if quick else 2048
    coherent_bin = 157 if quick else 311
    ramp_spc = 2 if quick else 4

    st: dict[str, np.ndarray] | None = None
    st_codes: np.ndarray | None = None

    if arch == "Nyquist":
        dyn = simulate_dynamic(
            adc_cfg, num_samples=num_samples, coherent_bin=coherent_bin, noise=noise_cfg
        )
        dyn_codes = decode_codes(dyn["v_code"], adc_cfg)
        if bits <= 12:
            st = simulate_static(adc_cfg, samples_per_code=ramp_spc, noise=noise_cfg)
            st_codes = decode_codes(st["v_code"], adc_cfg)
    elif arch == "SAR":
        mis = 0.0 if condition == "ideal" else 0.02
        sar_cfg = SarConfig(adc=adc_cfg, cap_mismatch_sigma=mis, cap_mismatch_seed=101)
        dyn = simulate_sar_dynamic(
            sar_cfg, num_samples=num_samples, coherent_bin=coherent_bin, noise=noise_cfg
        )
        dyn_codes = dyn["codes"].astype(np.int64)
        if bits <= 12:
            st = simulate_sar_static(sar_cfg, samples_per_code=ramp_spc, noise=noise_cfg)
            st_codes = st["codes"].astype(np.int64)
    elif arch == "Pipelined":
        g_err = 0.0 if condition == "ideal" else 0.008
        pipe_cfg = PipelineConfig(
            adc=adc_cfg,
            bits_per_stage=2,
            stage_gain_error_sigma=g_err,
            pipeline_seed=202,
        )
        dyn = simulate_pipeline_dynamic(
            pipe_cfg, num_samples=num_samples, coherent_bin=coherent_bin, noise=noise_cfg
        )
        dyn_codes = dyn["codes"].astype(np.int64)
        if bits <= 12:
            st = simulate_pipeline_static(pipe_cfg, samples_per_code=ramp_spc, noise=noise_cfg)
            st_codes = st["codes"].astype(np.int64)
    elif arch == "Flash":
        comp_off = 0.0 if condition == "ideal" else 0.25
        res_mis = 0.0 if condition == "ideal" else 0.01
        flash_cfg = FlashConfig(
            adc=adc_cfg,
            comparator_offset_sigma_lsb=comp_off,
            resistor_mismatch_sigma=res_mis,
            flash_seed=303,
        )
        dyn = simulate_flash_dynamic(
            flash_cfg, num_samples=num_samples, coherent_bin=coherent_bin, noise=noise_cfg
        )
        dyn_codes = dyn["codes"].astype(np.int64)
        if bits <= 12:
            st = simulate_flash_static(flash_cfg, samples_per_code=ramp_spc, noise=noise_cfg)
            st_codes = st["codes"].astype(np.int64)
    elif arch == "LC-ADC":
        lc_bin = 17 if quick else 31
        if condition == "ideal":
            lc_cfg = LcAdcConfig(adc=adc_cfg, oversample_factor=32)
        else:
            dt_ref = 1.0 / adc_cfg.fs_hz
            lc_cfg = LcAdcConfig(
                adc=adc_cfg,
                hysteresis_lsb=0.15,
                loop_delay_s=0.01 * dt_ref,
                timer_lsb_s=0.01 * dt_ref,
                dac_mismatch_sigma=0.02,
                dac_mismatch_seed=404,
                dac_settling_tau_s=0.005 * dt_ref,
                oversample_factor=32,
            )
        dyn = simulate_lc_adc_dynamic(
            lc_cfg, num_samples=num_samples, coherent_bin=lc_bin, noise=noise_cfg
        )
        dyn_codes = dyn["codes"].astype(np.int64)
        if bits <= 12:
            st = simulate_lc_adc_static(lc_cfg, samples_per_code=ramp_spc, noise=noise_cfg)
            st_codes = st["codes"].astype(np.int64)
    else:
        msg = f"Unsupported architecture: {arch}"
        raise ValueError(msg)

    dyn_m = compute_dynamic_metrics(dyn_codes, adc_cfg, fin_hz=float(dyn["fin_hz"][0]))
    case_dir.mkdir(parents=True, exist_ok=True)
    plot_spectrum(
        dyn_m,
        adc_cfg,
        case_dir / "spectrum.svg",
        title=f"{arch} {bits}-bit ({condition}) Spectrum",
    )

    max_dnl: float | None = None
    max_inl: float | None = None
    if bits <= 12:
        method = "transition" if condition == "ideal" else "histogram"
        lin = compute_inl_dnl(st["vin"], st_codes, adc_cfg, method=method)
        max_dnl = lin.max_dnl_lsb
        max_inl = lin.max_inl_lsb
        plot_inl_dnl(
            lin,
            adc_cfg,
            case_dir / "inl_dnl.svg",
            title=f"{arch} {bits}-bit ({condition}) Static Linearity",
        )

    if condition == "ideal":
        dnl_ok = True if max_dnl is None else (max_dnl < 0.5)
        passed = (dyn_m.enob_bits >= bits - 0.35) and dnl_ok
        notes = "Quantizer-limited"
    else:
        passed = np.isfinite(dyn_m.sndr_db) and (dyn_m.enob_bits > min(bits, 10) - 4.0)
        notes = "Noise + mismatch active"

    return MatrixCaseResult(
        case_id=f"{arch.lower()}_{bits}b_{condition}",
        architecture=arch,
        resolution_or_osr=f"{bits}-bit",
        condition=condition,
        sndr_db=dyn_m.sndr_db,
        sfdr_db=dyn_m.sfdr_db,
        thd_db=dyn_m.thd_db,
        enob_bits=dyn_m.enob_bits,
        max_dnl_lsb=max_dnl,
        max_inl_lsb=max_inl,
        passed=bool(passed),
        notes=notes,
    )


def _run_sigma_delta_case(
    order: int,
    osr: int,
    qbits: int,
    condition: str,
    case_dir: Path,
    *,
    quick: bool,
) -> MatrixCaseResult:
    cfg = SigmaDeltaConfig(order=order, osr=osr, quantizer_bits=qbits, input_amplitude_scale=0.5)
    noise_cfg = (
        AdcNoiseConfig()
        if condition == "ideal"
        else AdcNoiseConfig(sigma_thermal_v=250e-6, nonlinearity_a3=-0.002, noise_seed=1)
    )
    num_samples = 4096 if quick else 16384
    wf = simulate_sigma_delta_dynamic(cfg, num_samples=num_samples, coherent_bin=11, noise=noise_cfg)
    dyn_m = compute_sigma_delta_metrics(wf["codes"], cfg, fin_hz=float(wf["fin_hz"][0]))

    case_dir.mkdir(parents=True, exist_ok=True)
    plot_spectrum(
        dyn_m,
        cfg.to_adc_config(),
        case_dir / "spectrum.svg",
        title=f"ΔΣ Order-{order} ({qbits}b, OSR={osr}, {condition})",
        nyquist_only=True,
        annotate_harmonics=False,
    )

    min_expected_sndr = 25.0 if order == 1 else 45.0
    passed = np.isfinite(dyn_m.sndr_db) and (dyn_m.sndr_db > min_expected_sndr)
    notes = f"{qbits}-bit quantizer, BW={cfg.bw_hz/1e3:.2f} kHz"

    return MatrixCaseResult(
        case_id=f"sd_o{order}_{qbits}b_osr{osr}_{condition}",
        architecture=f"ΔΣ Order-{order} ({qbits}b)",
        resolution_or_osr=f"OSR={osr}",
        condition=condition,
        sndr_db=dyn_m.sndr_db,
        sfdr_db=dyn_m.sfdr_db,
        thd_db=dyn_m.thd_db,
        enob_bits=dyn_m.enob_bits,
        max_dnl_lsb=None,
        max_inl_lsb=None,
        passed=bool(passed),
        notes=notes,
    )


def _plot_resolution_scaling(results: list[MatrixCaseResult], output_path: Path) -> None:
    apply_rcparams()
    fig, ax = plt.subplots(figsize=FIGSIZE)

    bits_list = [6, 8, 10, 12, 14, 16, 18, 20]
    styles = [
        ("Nyquist", "ideal", LINE_COLORS["sndr"], "-", "o"),
        ("Nyquist", "non_ideal", LINE_COLORS["sndr"], "--", "o"),
        ("SAR", "non_ideal", LINE_COLORS["inl"], "--", "s"),
        ("Pipelined", "non_ideal", LINE_COLORS["thd"], "--", "^"),
    ]
    for arch, cond, color, ls, marker in styles:
        ys = [
            next(
                r.enob_bits
                for r in results
                if r.architecture == arch and r.resolution_or_osr == f"{b}-bit" and r.condition == cond
            )
            for b in bits_list
        ]
        ax.plot(
            bits_list,
            ys,
            color=color,
            linestyle=ls,
            linewidth=LINEWIDTH_MAIN if cond == "ideal" else LINEWIDTH_SECONDARY,
            marker=marker,
            markersize=7,
            label=f"{arch} ({cond.replace('_', '-')})",
        )

    ax.set_xticks(bits_list)
    ax.set_title("Resolution Scaling: Ideal vs. Non-Ideal ENOB", fontsize=TITLE_SIZE)
    ax.set_xlabel("Nominal Resolution (bits)", fontsize=LABEL_SIZE)
    ax.set_ylabel("Effective Number of Bits (ENOB)", fontsize=LABEL_SIZE)
    ax.legend(fontsize=9, loc="upper left")
    apply_style(ax)

    fig.tight_layout()
    fig.savefig(output_path, format="svg")
    plt.close(fig)


def _plot_sigma_delta_matrix(results: list[MatrixCaseResult], output_path: Path) -> None:
    apply_rcparams()
    fig, ax = plt.subplots(figsize=FIGSIZE)

    osrs = [32, 64, 128]
    series = [
        ("ΔΣ Order-1 (1b)", "ideal", LINE_COLORS["inl"], "-", "s"),
        ("ΔΣ Order-1 (1b)", "non_ideal", LINE_COLORS["inl"], "--", "s"),
        ("ΔΣ Order-2 (1b)", "ideal", LINE_COLORS["sndr"], "-", "o"),
        ("ΔΣ Order-2 (1b)", "non_ideal", LINE_COLORS["sndr"], "--", "o"),
        ("ΔΣ Order-2 (3b)", "ideal", LINE_COLORS["thd"], "-", "^"),
    ]
    for arch, cond, color, ls, marker in series:
        ys = [
            next(
                r.sndr_db
                for r in results
                if r.architecture == arch and r.resolution_or_osr == f"OSR={osr}" and r.condition == cond
            )
            for osr in osrs
        ]
        ax.semilogx(
            osrs,
            ys,
            color=color,
            linestyle=ls,
            linewidth=LINEWIDTH_MAIN if cond == "ideal" else LINEWIDTH_SECONDARY,
            marker=marker,
            markersize=7,
            label=f"{arch} ({cond.replace('_', '-')})",
        )

    ax.set_xscale("log", base=2)
    ax.set_xticks(osrs)
    ax.set_xticklabels([str(v) for v in osrs])
    ax.set_title("ΔΣ Verification Matrix: In-Band SNDR vs. OSR", fontsize=TITLE_SIZE)
    ax.set_xlabel("Oversampling Ratio (OSR)", fontsize=LABEL_SIZE)
    ax.set_ylabel("In-Band SNDR (dB)", fontsize=LABEL_SIZE)
    ax.legend(fontsize=9, loc="upper left")
    apply_style(ax)

    fig.tight_layout()
    fig.savefig(output_path, format="svg")
    plt.close(fig)


def run_verification_matrix(
    output_dir: Path,
    *,
    quick: bool = False,
) -> dict[str, object]:
    """Run full verification matrix across architectures, resolutions, OSRs, and conditions."""
    output_dir.mkdir(parents=True, exist_ok=True)
    results: list[MatrixCaseResult] = []

    for arch in ("Nyquist", "SAR", "Pipelined"):
        for bits in (6, 8, 10, 12, 14, 16, 18, 20):
            for cond in ("ideal", "non_ideal"):
                case_dir = output_dir / f"{arch.lower()}_{bits}b_{cond}"
                results.append(
                    _run_nyquist_family_case(arch, bits, cond, case_dir, quick=quick)
                )

    for bits in (6, 8, 10, 12):
        for cond in ("ideal", "non_ideal"):
            case_dir = output_dir / f"flash_{bits}b_{cond}"
            results.append(
                _run_nyquist_family_case("Flash", bits, cond, case_dir, quick=quick)
            )

    for bits in (6, 8, 10):
        for cond in ("ideal", "non_ideal"):
            case_dir = output_dir / f"lc_adc_{bits}b_{cond}"
            results.append(
                _run_nyquist_family_case("LC-ADC", bits, cond, case_dir, quick=quick)
            )

    for order, qbits in ((1, 1), (2, 1), (2, 3)):
        for osr in (32, 64, 128):
            for cond in ("ideal", "non_ideal"):
                if qbits == 3 and cond == "non_ideal":
                    continue
                case_dir = output_dir / f"sd_o{order}_{qbits}b_osr{osr}_{cond}"
                results.append(
                    _run_sigma_delta_case(order, osr, qbits, cond, case_dir, quick=quick)
                )

    res_svg = output_dir / "resolution_scaling.svg"
    sd_svg = output_dir / "sigma_delta_matrix.svg"
    _plot_resolution_scaling(results, res_svg)
    _plot_sigma_delta_matrix(results, sd_svg)

    passed_count = sum(1 for r in results if r.passed)
    lines = [
        "# ADC Verification Matrix Report",
        "",
        f"Total cases: **{len(results)}** | Passed: **{passed_count}** | Failed: **{len(results) - passed_count}**",
        "",
        "## Summary Plots",
        "",
        "![Resolution Scaling](resolution_scaling.svg)",
        "",
        "![Sigma-Delta Matrix](sigma_delta_matrix.svg)",
        "",
        "## Verification Cases",
        "",
        "| Case ID | Architecture | Res / OSR | Condition | SNDR (dB) | SFDR (dB) | THD (dB) | ENOB (bits) | Max \\|DNL\\| | Max \\|INL\\| | Status | Artifacts |",
        "| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | :---: | --- |",
    ]
    for r in results:
        dnl_s = f"{r.max_dnl_lsb:.3f}" if r.max_dnl_lsb is not None else "—"
        inl_s = f"{r.max_inl_lsb:.3f}" if r.max_inl_lsb is not None else "—"
        status = "PASS" if r.passed else "FAIL"
        artifacts = f"[spectrum]({r.case_id}/spectrum.svg)"
        if r.max_dnl_lsb is not None:
            artifacts += f", [inl_dnl]({r.case_id}/inl_dnl.svg)"
        lines.append(
            f"| `{r.case_id}` | {r.architecture} | {r.resolution_or_osr} | {r.condition} | "
            f"{r.sndr_db:.2f} | {r.sfdr_db:.2f} | {r.thd_db:.2f} | {r.enob_bits:.2f} | "
            f"{dnl_s} | {inl_s} | **{status}** | {artifacts} |"
        )

    report_path = output_dir / "VERIFICATION_MATRIX.md"
    report_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    return {
        "results": results,
        "passed_count": passed_count,
        "total_count": len(results),
        "report_path": report_path,
        "plots": [res_svg, sd_svg],
    }
