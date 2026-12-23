# Changelog — `adc-model`

Current version: **`0.3.1`**

Before committing and pushing any change to `adc-model`:
1. Bump `Current version` below and `version` in `pyproject.toml`.
2. Update the version badge in `README.md` (and in parent `datasheet-lab/README.md` if pinned).
3. Record key behavioral, testbench, or verification changes in the table below.

| Version | Date | Commit | Summary |
| --- | --- | --- | --- |
| `0.3.1` | 2026-12-23 | — | Added non-breaking companion `veriloga/adc_digital_interface.va` supporting 16-bit parallel (`d[15:0]`) and serial SPI MSB-first (`dout_ser`) readout, `CNVST` → `BUSY` handshake, and `OB/2C` format; verified bit-exact (`0xA55A == 0xA55A`) in Cadence Spectre. |
| `0.3.0` | 2026-12-23 | `8deafa1` | Extended `veriloga/configurable_adc.va` with backwards-compatible real-world datasheet parameters: `BW_3DB_HZ` (unconditional 1st-order front-end RC pole), `APERTURE_DELAY_S`, `PSRR_DC_DB`/`VDD_NOM`, `IDD_STATIC_A`/`ENERGY_PER_CONV_J` (conversion-rate power scaling), and expanded `MAX_LUT` from `4096` to `65536` for full 16-bit per-code DNL. |
| `0.2.0` | 2026-12-23 | — | Added `CHANGELOG.md` and version sync policy; updated READMEs with `LC-ADC` architecture, all ngspice/Spectre netlist tables, `shields.io` badges, fresh 77/77 verification matrix (`outputs/matrix/VERIFICATION_MATRIX.md`), 6–20 bit `python`/`ngspice` cross-engine sweep (`outputs/benchmarks/BENCHMARK.md`), and embedded full-width plots. |
| `0.1.2` | 2026-12-16 | `45ad43d` | Updated Level-Crossing (`LC`) ADC Python & Verilog-A models (`src/adc_model/lc_adc.py`, `veriloga/lc_adc.va`). |
| `0.1.1` | 2026-12-15 | `2f3c738` | Expanded multi-architecture models (SAR, Pipelined, Flash, ΔΣ, LC-ADC) and benchmark/matrix runners. |
| `0.1.0` | 2026-06-04 | `98a4aff` | Initial release: configurable Nyquist ADC model in Python, Verilog-A, ngspice, and Cadence Spectre with static INL/DNL, dynamic FFT, and engine comparison scripts. |
