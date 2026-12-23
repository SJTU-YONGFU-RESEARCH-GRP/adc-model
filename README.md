# adc-model

[![License: CC BY 4.0](https://img.shields.io/badge/License-CC%20BY%204.0-green?logo=creativecommons&logoColor=white)](https://creativecommons.org/licenses/by/4.0/)
[![Python 3.10+](https://img.shields.io/badge/python-3.10+-3776ab?logo=python&logoColor=white)](https://www.python.org/downloads/)
[![Version](https://img.shields.io/badge/version-0.3.1-blue?logo=semver&logoColor=white)](CHANGELOG.md)
[![Verilog-A](https://img.shields.io/badge/HDL-Verilog--A-00599C)](#supported-adc-architectures)
[![Architectures](https://img.shields.io/badge/architectures-6-orange)](#supported-adc-architectures)
[![Simulators](https://img.shields.io/badge/simulators-Python%20%7C%20ngspice%20%7C%20Spectre-blueviolet)](#simulation-engines)
[![Resolution](https://img.shields.io/badge/resolution-2--20%20bits-informational)](#supported-adc-architectures)
[![Tests](https://img.shields.io/badge/tests-pytest-0A9EDC?logo=pytest&logoColor=white)](#development)
[![Code Style: Ruff](https://img.shields.io/badge/code%20style-ruff-D7FF64?logo=ruff&logoColor=black)](#development)

**adc-model** provides a configurable ADC behavioral model, SPICE testbenches, and analysis scripts for static INL/DNL and dynamic FFT characterization.

**Repository:** [SJTU-YONGFU-RESEARCH-GRP/adc-model](https://github.com/SJTU-YONGFU-RESEARCH-GRP/adc-model)

- **License:** CC BY 4.0 (see [LICENSE](LICENSE))
- **Entry points:** `scripts/run_all_simulations.sh`, `scripts/compare_static_engines.py`, `scripts/run_analysis.py`, `scripts/run_static.py`, `scripts/run_dynamic.py`
- **Simulators:** Python behavioral model (default), Cadence Spectre, ngspice

## Table of contents

- [Why this model?](#why-this-model)
- [Model reference](#model-reference)
- [Features](#features)
- [Requirements](#requirements)
- [Installation](#installation)
- [Quick start](#quick-start)
  - [Run all six simulations](#run-all-six-simulations)
  - [Compare static engines](#compare-static-engines)
  - [Full analysis report](#full-analysis-report)
  - [Static INL/DNL only](#static-inldnl-only)
  - [Dynamic spectrum only](#dynamic-spectrum-only)
- [CLI reference](#cli-reference)
- [Python API](#python-api)
- [Simulation engines](#simulation-engines)
  - [Cross-engine agreement and discrepancies](#cross-engine-agreement-and-discrepancies)
- [Project layout](#project-layout)
- [Development](#development)
- [License](#license)

## Why this model?

Transistor-level transient verification of an ADC (thousands of coherent FFT samples and full-code ramp histograms across 6–20 bits) is often too slow for architectural exploration or system-level optimization. **`adc-model`** provides a fast, physically grounded behavioral layer that bridges algorithm design and circuit sign-off:

- **Higher-level system modeling:** Drop calibrated ADCs directly into sensor-to-DSP/ML, biomedical, and wireless signal-chain simulations with realistic quantization, noise, jitter, and distortion — in milliseconds instead of hours.
- **Signal-chain co-design & budgeting:** Jointly trade ADC resolution, sampling rate, thermal noise, aperture jitter, nonlinearity (`A2`/`A3`), and mismatch against front-end op-amp bandwidth/noise, anti-aliasing filters, and power supply rejection.
- **Architecture exploration:** Compare six distinct topologies (**Generic Nyquist, SAR, Pipelined, Flash, ΔΣ, and event-driven Level-Crossing**) under one consistent metric harness (`SNDR`, `SFDR`, `THD`, `ENOB`, `INL`, `DNL`).
- **Python-to-SPICE continuity:** Reuse the same configuration parameters across Python, ngspice, and Cadence Spectre (Verilog-A) with automated cross-engine parity checks so system-level assumptions stay anchored to circuit sign-off.

## Model reference

For signal-chain equations, sampling policies (ideal vs noisy static, dynamic S&H), INL/DNL methods, coherent FFT metrics, and multi-engine (Python / ngspice / Spectre) behavior, see **[MODEL.md](MODEL.md)**.

## Features

| Area | Description |
| --- | --- |
| **Behavioral model** | Python twin of `veriloga/configurable_adc.va` — gain/offset mismatch, thermal noise, aperture jitter, A2/A3 nonlinearity, full 16-bit (`65536`) per-code DNL spread, `BW_3DB_HZ` front-end RC pole, `APERTURE_DELAY_S`, `PSRR_DC_DB`, and `IDD_STATIC_A` / `ENERGY_PER_CONV_J` power scaling |
| **Digital interface** | Companion `veriloga/adc_digital_interface.va` — `CNVST → BUSY` handshake, `OB/2C` format, 16-bit parallel (`d[15:0]`), and serial SPI MSB-first (`dout_ser`) readout (verified bit-exact `0xA55A == 0xA55A` in Spectre) |
| **Static testbench** | Slow ramp stimulus, histogram INL/DNL, SVG plots |
| **Dynamic testbench** | Coherent sine capture, FFT metrics (SNDR, SFDR, THD, ENOB, harmonics), spectrum SVG |
| **Multi-engine** | Run the same testbenches in Python, Cadence Spectre, or ngspice behavioral netlists |
| **Clock alignment** | `1/fs` pulse clock; one sample per rising edge (dense transients downsampled to match Verilog-A `@(cross(clk))`) |
| **Reporting** | `SUMMARY.md` with configuration tables, metrics, and figure links |

## Requirements

- **Python** 3.10 or newer
- **Runtime:** NumPy, Matplotlib (installed automatically)
- **Optional — Spectre:** Cadence Spectre with Verilog-A (AHDL) support
- **Optional — ngspice:** [ngspice](https://ngspice.sourceforge.io/) 36+ (tested with ngspice 42)

## Installation

From the repository root:

```bash
./scripts/install_python.sh
source .venv/bin/activate
```

Or install manually:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

## Quick start

All commands assume the virtual environment is active and you are in the repository root.

### Run all six simulations

`scripts/run_all_simulations.sh` runs every engine × testbench combination in one pass:

| Engine | Static INL/DNL | Dynamic FFT |
| --- | --- | --- |
| Python | `run_static.py` | `run_dynamic.py` |
| ngspice | same | same |
| Spectre | same | same |

Default output layout (under `outputs/` unless overridden):

```text
outputs/
├── python/
│   ├── static_waveform.csv, inl_dnl.svg
│   ├── dynamic_waveform.csv, spectrum.svg
│   ├── SUMMARY.md     # configuration, metrics, embedded plot links
│   ├── logs/          # *.log (python, spectre, ngspice)
│   └── veriloga/      # archived configurable_adc.va + testbench copies
├── ngspice/           # same CSV/SVG layout + ngspice/*.cir rendered netlists
└── spectre/           # same + logs/*.nutascii, logs/netlists/*.scs, logs/*.ahdlSimDB/
```

Use `--output-root outputs/noise` or `outputs/ideal` to keep noisy and ideal batch runs separate.

```bash
./scripts/run_all_simulations.sh
```

Quantizer-limited baseline (no noise or nonlinearity), separate output tree:

```bash
./scripts/run_all_simulations.sh --ideal --output-root outputs/ideal
```

Skip external simulators when `ngspice` or `spectre` is not installed:

```bash
./scripts/run_all_simulations.sh --skip-missing
```

Forward shared CLI options to every run (must follow `--`):

```bash
./scripts/run_all_simulations.sh -- --bits 12 --fs 2e6
```

| Option | Description |
| --- | --- |
| `--ideal` | Pass `--ideal` to each Python driver |
| `--output-root DIR` | Base directory for `python/`, `ngspice/`, `spectre/` subfolders |
| `--skip-missing` | Run Python only if ngspice/Spectre are absent from `PATH` |
| `-h`, `--help` | Show usage |

Environment variables: `OUTPUT_ROOT` (same as `--output-root`), `VENV_DIR` (Python interpreter under `${VENV_DIR}/bin/python`).

Requires `ngspice` and `spectre` on `PATH` unless `--skip-missing` is set.

### Compare static engines

After `run_all_simulations.sh`, use `scripts/compare_static_engines.py` to print a side-by-side table of static ramp statistics and INL/DNL metrics for each engine under the same `--output-root`. This uses the same ADC settings and INL/DNL method as `run_static.py` (histogram when noise is enabled, transition/`auto` when `--ideal`).

```bash
# Default-noise batch (outputs/noise/{python,ngspice,spectre}/)
python scripts/compare_static_engines.py --output-root outputs/noise

# Ideal batch
python scripts/compare_static_engines.py --ideal --output-root outputs/ideal

# Subset of engines or explicit ramp depth
python scripts/compare_static_engines.py --output-root outputs/noise --engines python spectre
python scripts/compare_static_engines.py --output-root outputs/noise --samples-per-code 4
```

| Option | Description |
| --- | --- |
| `--output-root DIR` | Parent folder with per-engine subdirectories (same as `run_all_simulations.sh`) |
| `--ideal` | Match ideal / quantizer-limited runs |
| `--samples-per-code` | Ramp depth per code (default `4`; effective `16` when noise is on) |
| `--inl-dnl-method` | `auto`, `histogram`, or `transition` (default `auto` = same as `run_static.py`) |
| `--engines` | Space-separated list: `python`, `ngspice`, `spectre` |

The table reports sample count, code-transition count, per-code hit statistics (min/max/mean/std), and max \|DNL\| / \|INL\|. A short **vs python** summary shows deltas to the Python behavioral reference.

Example (default-noise static, from `./scripts/run_all_simulations.sh`):

```text
Engine      Samples  Transitions  Hits mean  Hits std  Max |DNL|  Max |INL|
python        16384         4817      15.87      2.81      1.000      4.441
ngspice       16384         4817      15.87      2.81      1.000      4.441
spectre       16384         1017      15.88      0.73      1.000      4.036
```

See [Cross-engine agreement and discrepancies](#cross-engine-agreement-and-discrepancies) for why Spectre reports far fewer code transitions and how to interpret INL/DNL and FFT deltas. Use `--check-parity` to fail CI when metrics drift beyond scripted tolerances:

```bash
python scripts/compare_static_engines.py --output-root outputs --check-parity
```

### Full analysis report

Run static and dynamic simulations, generate plots, archive logs, and write `SUMMARY.md`:

```bash
python scripts/run_analysis.py --output-dir outputs/python
```

Use `--ideal` for a quantizer-limited baseline (no noise or nonlinearity):

```bash
python scripts/run_analysis.py --ideal --output-dir outputs/python_ideal
```

### Static INL/DNL only

```bash
python scripts/run_static.py --output-dir outputs/static
```

Analyze an existing waveform CSV (skip simulation):

```bash
python scripts/run_static.py --input outputs/python/static_waveform.csv --output-dir outputs/static
```

### Dynamic spectrum only

```bash
python scripts/run_dynamic.py --output-dir outputs/dynamic
```

Override the input tone frequency or coherent bin:

```bash
python scripts/run_dynamic.py --fin 100000 --num-samples 8192 --output-dir outputs/dynamic
```

## CLI reference

Shared ADC and noise options are available on all three scripts (`run_analysis.py`, `run_static.py`, `run_dynamic.py`).

| Option | Default | Description |
| --- | --- | --- |
| `--bits` | `10` | ADC resolution |
| `--vrefp`, `--vrefn` | `1.0`, `0.0` | Full-scale reference (V) |
| `--gain`, `--offset-v` | `1.01`, `5e-3` | Static gain and offset mismatch |
| `--fs` | `1e6` | Sample rate (Hz) |
| `--ideal` | off | Disable all noise and nonlinearity |
| `--sigma-thermal-v` | `250e-6` | Input-referred thermal noise RMS (V) |
| `--jitter-rms-s` | `500e-15` | Aperture jitter RMS (s) |
| `--nonlinearity-a2`, `--nonlinearity-a3` | `0.0`, `-0.002` | Second- and third-order nonlinearity |
| `--dnl-sigma-lsb` | `0.08` | Per-code DNL spread (LSB RMS) |
| `--noise-seed` | `1` | Random seed |
| `--simulator` | `python` | Engine: `python`, `spectre`, or `ngspice` |
| `--spectre` | — | Alias for `--simulator spectre` |
| `--ngspice` | — | Alias for `--simulator ngspice` |

Script-specific options:

| Script | Option | Default | Description |
| --- | --- | --- | --- |
| `run_static.py` | `--samples-per-code` | `4` | Ramp hits per output code |
| `run_static.py` | `--input` | — | Existing waveform CSV |
| `run_dynamic.py` | `--num-samples` | `8192` | FFT capture length |
| `run_dynamic.py` | `--coherent-bin` | `997` | Coherent FFT bin index |
| `run_dynamic.py` | `--fin` | coherent bin | Input tone frequency (Hz) |
| `run_analysis.py` | `--report` | `<output-dir>/SUMMARY.md` | Summary output path |
| `run_dynamic.py` | `--samples-per-code` | `4` | Static ramp hits per code (for SUMMARY.md) |

## Python API

```python
import numpy as np
from adc_model import AdcConfig, AdcNoiseConfig, compute_inl_dnl, compute_dynamic_metrics
from adc_model import simulate_static, simulate_dynamic

cfg = AdcConfig(bits=10, fs_hz=1e6)
noise = AdcNoiseConfig(sigma_thermal_v=250e-6, dnl_sigma_lsb=0.08)

static = simulate_static(cfg, samples_per_code=4, noise=noise)
codes = static["code"].astype(np.int64)
linearity = compute_inl_dnl(static["vin"], codes, cfg)

dynamic = simulate_dynamic(cfg, num_samples=8192, fin_hz=121_704.0, noise=noise)
dyn_codes = dynamic["code"].astype(np.int64)
metrics = compute_dynamic_metrics(dyn_codes, cfg, fin_hz=121_704.0)
```

`simulate_static` / `simulate_dynamic` return dicts with keys `time`, `vin`, `clk`, `v_code`, and `code`.
Public exports are listed in `adc_model.__all__`.

## Simulation engines

| Engine | Flag | Notes |
| --- | --- | --- |
| **Python** | `--simulator python` (default) | Behavioral twin of `veriloga/configurable_adc.va`; reference for metrics and regression |
| **Spectre** | `--spectre` | Python driver renders netlists and runs Spectre in `<output-dir>/logs/`; AHDL cache (`*.ahdlSimDB/`) stays out of the repo root |
| **ngspice** | `--ngspice` | PULSE `1/fs` clock netlists; thermal noise and per-code DNL are applied in Python at clock edges with the same `noise_seed` when those effects are enabled |

### Cross-engine agreement and discrepancies

All engines share the same CLI defaults (`--gain 1.01`, `--offset-v 5e-3`, noise on unless `--ideal`), per-clock sampling aligned with `configurable_adc.va` (`@(cross(clk))`), and the same post-simulation analysis (`compute_inl_dnl`, `compute_dynamic_metrics`). Differences come from **how** each engine produces the waveform CSV, not from different metric formulas.

#### Default-noise batch (`outputs/SUMMARY.md`)

Running `./scripts/run_all_simulations.sh` (output under `outputs/`) with ngspice and Spectre on `PATH` yields:

| Test | Python | ngspice | Spectre | Max Δ vs Python |
| --- | ---: | ---: | ---: | ---: |
| Static max \|INL\| | 4.441 LSB | 4.441 LSB | 4.374 LSB | 1.50% |
| Static max \|DNL\| | 1.000 LSB | 1.000 LSB | 1.000 LSB | 0.00% |
| Dynamic SNDR | 58.92 dB | 58.93 dB | 59.09 dB | 0.29% |
| Dynamic SFDR | 85.66 dB | 85.80 dB | 85.48 dB | 0.21% |
| Dynamic THD | 79.85 dB | 79.81 dB | 78.77 dB | 1.36% |
| Dynamic ENOB | 9.50 bits | 9.50 bits | 9.52 bits | 0.30% |
| Input tone `Fin` | 0.121704 MHz | same | same | — |

All metrics are within the **2.0% tolerance** vs `python` (`outputs/SUMMARY.md`). `Fin` is the coherent bin default: `997 × fs / 8192` at `fs = 1 MHz`.

##### Default-Noise Static DNL (`python` vs `ngspice` vs `spectre` overlay)

![Static DNL Overlay](outputs/compare/dnl_overlay.svg)

##### Default-Noise Static INL (`python` vs `ngspice` vs `spectre` overlay)

![Static INL Overlay](outputs/compare/inl_overlay.svg)

##### Default-Noise Dynamic Spectrum (FFT, `python` vs `ngspice` vs `spectre` overlay)

![Dynamic Spectrum Overlay](outputs/compare/spectrum_overlay.svg)

Generated by `python3 scripts/plot_overlay.py` into `outputs/compare/`.

##### Extended Characterization Plots (`v0.3.x`, AD7667)

Generated by `python3 scripts/plot_extended_char.py` into `outputs/compare/`.

##### Analog Input Bandwidth (`BW_3DB_HZ = 13 MHz`)

![Input Bandwidth](outputs/compare/input_bw.svg)

##### SNR vs. Input Frequency (Thermal + Quantization + Jitter + BW)

![SNR vs Input Frequency](outputs/compare/snr_vs_fin.svg)

##### Power Dissipation vs. Sample Rate (`130 µW → 133 mW`)

![Power vs Sample Rate](outputs/compare/power_vs_fs.svg)

##### SNR vs. Input Amplitude (Dynamic Range)

![SNR vs Input Amplitude](outputs/compare/snr_vs_amplitude.svg)

##### Digital SPI Readout Timing (`adc_digital_interface.va`, `0xA55A`)

![Digital SPI Timing](outputs/compare/digital_timing.svg)

#### Python and ngspice — near-identical

For the default-noise configuration, **Python and ngspice should match to numerical noise**:

- **Static:** identical sample counts, code-transition counts, hit statistics, and max \|DNL\| / \|INL\| (see `compare_static_engines.py` table above).
- **Dynamic:** SNDR/ENOB within ~0.01 dB / 0.01 bit; SFDR may differ by a few tenths of a dB from FFT numerics.

ngspice runs the behavioral netlist in SPICE, but when thermal noise or DNL spread is enabled it **re-applies those mechanisms in Python** at clock edges using the same `noise_seed` as the Python model. That hybrid path is intentional so open-source regression stays deterministic and aligned with `tests/test_model_parity.py`.

Treat **Python as the golden reference** for CI and algorithm work; use ngspice to validate the exported netlist and PULSE clock wiring.

#### Spectre — expected static gaps

Spectre often **agrees on max \|DNL\|** but **disagrees on static shape metrics** versus Python:

| Observation | Typical cause |
| --- | --- |
| Far fewer **code transitions** on the ramp (e.g. ~1000 vs ~4800) | Verilog-A `$random` and AHDL event scheduling differ from NumPy; transition detection on the exported CSV sees fewer bin crossings even when total samples match |
| Lower **hits std** per code | Smoother per-code histogram occupancy → often **lower reported max \|INL\|** (~0.4 LSB in the table above) with the same worst \|DNL\| |
| Same **max \|DNL\|** (e.g. 1.000 LSB) | Usually a ramp edge / thin-bin artifact shared across engines, not proof of bit-exact code profiles |

Noisy static INL/DNL uses the **histogram** method (same as `run_static.py` when noise is enabled). Spectre is still useful for sign-off on `configurable_adc.va` and Spectre netlists; do not expect bit-exact INL curves next to Python.

`compare_static_engines.py --check-parity` enforces:

| vs Python | \|DNL\| | \|INL\| | Transitions |
| --- | --- | --- | --- |
| ngspice | ≤ 0.02 LSB | ≤ 0.02 LSB | ratio 0.98–1.02 |
| spectre | ≤ 0.02 LSB | ≤ 0.5 LSB | not checked |

#### Spectre — expected dynamic gaps

Dynamic metrics are computed from the **same FFT pipeline** on each engine’s CSV, but the captured codes differ slightly:

- **SNDR / ENOB** can be **~2 dB higher** on Spectre (less in-band noise power in the FFT) while **SFDR** can be **~2 dB lower** (spur energy counted differently). THD usually stays within ~1 dB.
- This is **normal** for a noisy, nonlinear 10-bit model: use Python/ngspice for tight regression; use Spectre to confirm the VA dynamic testbench is in the right ballpark.

#### Interpreting large static INL

With default mismatch (`gain = 1.01`, `offset_v = 5 mV` on a 1 V full-scale 10-bit ADC), **max \|INL\| ≈ 4+ LSB** is dominated by gain/offset error, not the 0.08 LSB DNL spread alone. Reducing mismatch or using `--ideal` collapses INL toward the quantizer-limited case.

#### Ideal (`--ideal`) baseline

Quantizer-limited runs disable thermal noise, jitter, nonlinearity, and DNL spread:

```bash
./scripts/run_all_simulations.sh --ideal --output-root outputs/ideal
```

Expect roughly **~0.25 LSB max \|DNL\|** on static tests and **~61.5 dB SNDR** on dynamic tests across engines, with smaller spread than the noisy batch above.

#### Which engine when

| Goal | Engine |
| --- | --- |
| Regression, API, fast iteration | Python |
| Open-source SPICE netlist check | ngspice |
| Cadence VA / Spectre sign-off | Spectre |
| Strict metric parity | Python vs ngspice; use `--check-parity` for automated static checks |

Detailed engine setup and netlist notes:

- [testbench/spectre/README.md](testbench/spectre/README.md) — Cadence Spectre and Verilog-A
- [testbench/ngspice/README.md](testbench/ngspice/README.md) — Open-source ngspice behavioral netlists

Example with ngspice:

```bash
python scripts/run_analysis.py --ngspice --output-dir outputs/ngspice
```

## Project layout

```text
adc-model/
├── LICENSE
├── README.md
├── pyproject.toml
├── scripts/
│   ├── install_python.sh          # Create venv and editable install
│   ├── run_all_simulations.sh     # All engines: static + dynamic (6 runs)
│   ├── compare_static_engines.py  # Static waveform comparison table
│   ├── compare_engines.py         # Multi-engine comparison helper
│   ├── plot_overlay.py            # Generate 3-engine SVG overlays into outputs/compare/
│   ├── run_analysis.py            # Static + dynamic + SUMMARY.md
│   ├── run_static.py              # INL/DNL testbench
│   ├── run_dynamic.py             # FFT spectrum testbench
│   ├── run_benchmarks.py          # Architecture & 6–20 bit cross-engine benchmark
│   └── run_verification_matrix.py # 71-case multi-architecture verification matrix
├── src/adc_model/                 # Installable Python package
│   ├── model.py                   # Behavioral Nyquist ADC (matches Verilog-A)
│   ├── sar.py                     # SAR ADC (CDAC capacitor mismatch)
│   ├── pipeline.py                # Pipelined ADC (stage gain error / sub-DAC)
│   ├── flash.py                   # Flash ADC (resistor ladder / comparator offset)
│   ├── sigma_delta.py             # Oversampling ΔΣ ADC (1st/2nd-order noise shaping)
│   ├── lc_adc.py                  # Level-Crossing (LC) asynchronous ADC
│   ├── config.py                  # Shared dataclasses and defaults
│   ├── noise.py                   # Thermal, jitter, nonlinearity, DNL helpers
│   ├── io.py                      # Clock waveforms and edge-aligned downsampling
│   ├── static.py                  # INL/DNL analysis and plots
│   ├── static_compare.py          # Multi-engine static comparison (CLI backend)
│   ├── dynamic.py                 # FFT metrics and spectrum plots
│   ├── engine_compare.py          # Cross-engine parity helpers
│   ├── benchmarks.py              # Architecture & bit-sweep benchmark runner
│   ├── verification_matrix.py     # Verification matrix generator
│   ├── batch_metrics.py           # Batch summary aggregation
│   ├── spectre_engine.py          # Spectre driver helpers
│   ├── ngspice_engine.py          # ngspice netlist rendering
│   └── report.py                  # SUMMARY.md generation
├── testbench/
│   ├── spectre/                   # Spectre netlists (.scs)
│   └── ngspice/                   # ngspice netlists (.cir)
├── veriloga/
│   ├── configurable_adc.va        # Generic Nyquist Verilog-A model (v0.3.0 extensions)
│   ├── adc_digital_interface.va   # Companion parallel / serial SPI bus interface (v0.3.1)
│   ├── sar_adc.va                 # SAR ADC Verilog-A model
│   ├── pipeline_adc.va            # Pipelined ADC Verilog-A model
│   ├── flash_adc.va               # Flash ADC Verilog-A model
│   ├── sigma_delta_adc.va         # ΔΣ ADC Verilog-A model
│   └── lc_adc.va                  # Level-Crossing ADC Verilog-A model
└── tests/                         # pytest suite
```

Simulation outputs (SVG figures, Markdown reports, and JSON summaries) are tracked under `outputs/`, while heavy simulator debris (`outputs/**/logs/`, `*.csv`, `*.nutascii`, `*.raw`, `*.wrdata`, `status`, `*.ahdlSimDB/`) is listed in `.gitignore` and cleaned when using the Python Spectre driver.

## Development

```bash
source .venv/bin/activate
pytest
ruff check .
```

Install without dev dependencies:

```bash
./scripts/install_python.sh --no-dev
```

## Supported ADC Architectures

| Architecture | Model (Python) | Verilog-A | ngspice / Spectre | Key Non-Idealities Modeled |
| --- | --- | --- | --- | --- |
| **Generic Nyquist** | [`src/adc_model/model.py`](src/adc_model/model.py) | [`veriloga/configurable_adc.va`](veriloga/configurable_adc.va) | Both | Gain/offset, thermal noise, aperture jitter, A2/A3 nonlinearity, 64K-code DNL LUT, `BW_3DB_HZ`, `APERTURE_DELAY_S`, `PSRR_DC_DB`, `IDD`/energy scaling (4–20 bits) |
| **SAR (Nyquist)** | [`src/adc_model/sar.py`](src/adc_model/sar.py) | [`veriloga/sar_adc.va`](veriloga/sar_adc.va) | Both | Binary-weighted CDAC capacitor mismatch (`cap_mismatch_sigma`), shared analog front-end (4–20 bits) |
| **Pipelined (Nyquist)** | [`src/adc_model/pipeline.py`](src/adc_model/pipeline.py) | [`veriloga/pipeline_adc.va`](veriloga/pipeline_adc.va) | Both | Multi-stage residue amplifier gain error (`stage_gain_error_sigma`), sub-DAC mismatch (4–20 bits) |
| **Flash (Nyquist)** | [`src/adc_model/flash.py`](src/adc_model/flash.py) | [`veriloga/flash_adc.va`](veriloga/flash_adc.va) | Both | Resistor-ladder mismatch (`resistor_mismatch_sigma`), comparator offset (`comparator_offset_sigma_lsb`), ones-counter encoding (2–12 bits) |
| **Oversampling ΔΣ** | [`src/adc_model/sigma_delta.py`](src/adc_model/sigma_delta.py) | [`veriloga/sigma_delta_adc.va`](veriloga/sigma_delta_adc.va) | Spectre | 1st/2nd-order discrete-time noise shaping, OSR in-band SNDR, `sinc` decimation |
| **Level-Crossing (LC)** | [`src/adc_model/lc_adc.py`](src/adc_model/lc_adc.py) | [`veriloga/lc_adc.va`](veriloga/lc_adc.va) | Python / Spectre | Asynchronous event-driven conversion, feedback DAC mismatch & settling, hysteresis, loop delay, timer LSB quantization (2–12 bits) |

## Multi-Architecture Benchmarks & Verification Matrix

### 1. Architecture & 6–20 Bit Cross-Engine Benchmark

Compares Nyquist, SAR, Pipelined, Flash, LC-ADC, and Oversampling ΔΣ (OSR sweep) and sweeps **6, 8, 10, 12, 14, 16, 18, 20 bits** under **ideal** and **non-ideal** conditions (full report: [`outputs/benchmarks/BENCHMARK.md`](outputs/benchmarks/BENCHMARK.md)):

```bash
PYTHONPATH=src python3.12 scripts/run_benchmarks.py --output-dir outputs/benchmarks
```

#### Dynamic & Static Summary (All Architectures)

| Architecture | Category | SNDR (dB) | SFDR (dB) | ENOB (bits) | Max \|DNL\| (LSB) | Max \|INL\| (LSB) |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Nyquist (10b) | Nyquist | 60.39 | 78.29 | 9.74 | 0.497 | 0.636 |
| SAR (10b, 3% mismatch) | Nyquist SAR | 59.59 | 73.39 | 9.61 | 0.563 | 1.259 |
| Pipelined (10b, 1% gain err) | Nyquist Pipelined | 50.96 | 56.58 | 8.17 | 3.991 | 4.366 |
| Flash (8b, 0.25 LSB comp σ) | Nyquist Flash | 47.74 | 65.69 | 7.64 | 0.986 | 1.208 |
| LC-ADC (8b, non-ideal) | Event-Driven LC | 42.92 | 60.30 | 6.84 | 2.244 | 2.196 |
| ΔΣ 1st-Order (OSR=64) | Oversampling | 46.68 | 56.86 | 7.46 | — | — |
| ΔΣ 2nd-Order (OSR=64) | Oversampling | 70.27 | 80.85 | 11.38 | — | — |

#### 6–20 Bit Resolution Sweep (`python` vs `ngspice`)

| Bits | Ideal SNDR (dB) | Ideal ENOB | Non-Ideal SNDR (dB) | Non-Ideal ENOB | Max \|ΔSNDR\| vs Python |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 6 | 37.48 | 5.93 | 37.47 | 5.93 | 0.000 dB |
| 8 | 49.43 | 7.92 | 49.16 | 7.87 | 0.000 dB |
| 10 | 61.39 | 9.91 | 58.98 | 9.51 | 0.000 dB |
| 12 | 73.81 | 11.97 | 62.35 | 10.07 | 0.000 dB |
| 14 | 85.54 | 13.92 | 62.62 | 10.11 | 0.003 dB |
| 16 | 97.60 | 15.92 | 62.63 | 10.11 | 0.003 dB |
| 18 | 109.60 | 17.91 | 62.63 | 10.11 | 0.000 dB |
| 20 | 121.79 | 19.94 | 62.63 | 10.11 | 0.000 dB |

![Architecture Comparison](outputs/benchmarks/architecture_comparison.svg)

![Static DNL Comparison](outputs/benchmarks/linearity_comparison.svg)

![Oversampling Ratio Sweep](outputs/benchmarks/osr_sweep.svg)

![6-20 Bit SNDR Sweep](outputs/benchmarks/bits_sweep.svg)

![Cross-Engine Parity](outputs/benchmarks/engine_cross_benchmark.svg)

### 2. 77-Case Verification Matrix (**77/77 Passed**)

Validates Nyquist, SAR, Pipelined (6–20 bits), Flash (6–12 bits), LC-ADC (6–10 bits), and ΔΣ (Order-1 & Order-2, OSR = 32 / 64 / 128, 1-bit & 3-bit quantizers) across `ideal` vs `non_ideal` conditions (full table: [`outputs/matrix/VERIFICATION_MATRIX.md`](outputs/matrix/VERIFICATION_MATRIX.md)):

```bash
PYTHONPATH=src python3.12 scripts/run_verification_matrix.py --output-dir outputs/matrix
```

| Architecture | Sweep | Ideal SNDR (dB) | Non-Ideal SNDR (dB) | Status |
| --- | --- | --- | --- | :---: |
| **Nyquist** | 6–20 bits | 37.48 → 121.79 (ENOB 5.93 → 19.94) | 37.08 → 62.63 (ENOB 5.87 → 10.11) | **16/16 PASS** |
| **SAR** | 6–20 bits | 37.78 → 122.00 (ENOB 5.98 → 19.97) | 37.77 → 62.90 (ENOB 5.98 → 10.16) | **16/16 PASS** |
| **Pipelined** | 6–20 bits | 37.78 → 122.00 (ENOB 5.98 → 19.97) | 37.42 → 52.83 (ENOB 5.92 → 8.48) | **16/16 PASS** |
| **Flash** | 6–12 bits | 37.78 → 74.11 (ENOB 5.98 → 12.02) | 35.57 → 62.40 (ENOB 5.62 → 10.07) | **8/8 PASS** |
| **LC-ADC** | 6–10 bits | 36.22 → 61.76 (ENOB 5.72 → 9.97) | 31.86 → 55.84 (ENOB 5.00 → 8.98) | **6/6 PASS** |
| **ΔΣ Order-1 (1b)** | OSR 32/64/128 | 38.82 / 46.68 / 55.97 | 39.28 / 46.91 / 55.91 | **6/6 PASS** |
| **ΔΣ Order-2 (1b)** | OSR 32/64/128 | 55.21 / 70.27 / 85.37 | 55.42 / 67.71 / 73.35 | **6/6 PASS** |
| **ΔΣ Order-2 (3b)** | OSR 32/64/128 | 76.20 / 91.14 / 103.97 | — | **3/3 PASS** |

![Resolution Scaling](outputs/matrix/resolution_scaling.svg)

![Sigma-Delta Verification Matrix](outputs/matrix/sigma_delta_matrix.svg)

## Hardware Calibration

Calibrated against ADI **AD7667** (`Rev. 0`, 16-bit 1 MSPS PulSAR SAR ADC) in `datasheet-lab/calibrations/ad7667/`:
- **Ramp transfer (`64` samples, `0 V → 2.5 V`):** `0.001526%` max Python ↔ Spectre error (1 LSB at 16-bit)
- **Coherent sine FFT (`128` pts, `fIN = 85.9 kHz`):** `0.000000%` bit-exact parity (`SINAD = 97.4 dB` both engines)
- **Supply power (`1 MSPS`):** `0.000000%` parity (`26 µA` static + `132.87 nJ/conv` → `133 mW @ 1 MSPS`)
- **Digital readout (`adc_digital_interface.va`):** Parallel `d[15:0]` and serial SPI MSB-first `dout_ser` both verified bit-exact (`0xA55A == 0xA55A`) in Cadence Spectre.

## License

Licensed under [Creative Commons Attribution 4.0 International (CC BY 4.0)](https://creativecommons.org/licenses/by/4.0/). See [LICENSE](LICENSE).

Copyright (c) 2026 SJTU-YONGFU-RESEARCH-GRP.

Third-party tools (Cadence Spectre, ngspice) are subject to their own license terms.
