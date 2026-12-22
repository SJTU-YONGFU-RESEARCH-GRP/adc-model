# ADC Verification Matrix Report

Total cases: **77** | Passed: **77** | Failed: **0**

## Summary Plots

![Resolution Scaling](resolution_scaling.svg)

![Sigma-Delta Matrix](sigma_delta_matrix.svg)

## Verification Cases

| Case ID | Architecture | Res / OSR | Condition | SNDR (dB) | SFDR (dB) | THD (dB) | ENOB (bits) | Max \|DNL\| | Max \|INL\| | Status | Artifacts |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | :---: | --- |
| `nyquist_6b_ideal` | Nyquist | 6-bit | ideal | 37.48 | 51.79 | 52.06 | 5.93 | 0.216 | 0.587 | **PASS** | [spectrum](nyquist_6b_ideal/spectrum.svg), [inl_dnl](nyquist_6b_ideal/inl_dnl.svg) |
| `nyquist_6b_non_ideal` | Nyquist | 6-bit | non_ideal | 37.08 | 52.26 | 55.67 | 5.87 | 0.334 | 0.351 | **PASS** | [spectrum](nyquist_6b_non_ideal/spectrum.svg), [inl_dnl](nyquist_6b_non_ideal/inl_dnl.svg) |
| `nyquist_8b_ideal` | Nyquist | 8-bit | ideal | 49.43 | 66.20 | 68.49 | 7.92 | 0.241 | 0.616 | **PASS** | [spectrum](nyquist_8b_ideal/spectrum.svg), [inl_dnl](nyquist_8b_ideal/inl_dnl.svg) |
| `nyquist_8b_non_ideal` | Nyquist | 8-bit | non_ideal | 48.91 | 68.64 | 65.65 | 7.83 | 0.426 | 0.279 | **PASS** | [spectrum](nyquist_8b_non_ideal/spectrum.svg), [inl_dnl](nyquist_8b_non_ideal/inl_dnl.svg) |
| `nyquist_10b_ideal` | Nyquist | 10-bit | ideal | 61.39 | 78.59 | 77.29 | 9.91 | 0.248 | 0.623 | **PASS** | [spectrum](nyquist_10b_ideal/spectrum.svg), [inl_dnl](nyquist_10b_ideal/inl_dnl.svg) |
| `nyquist_10b_non_ideal` | Nyquist | 10-bit | non_ideal | 58.78 | 80.59 | 74.16 | 9.47 | 0.626 | 0.606 | **PASS** | [spectrum](nyquist_10b_non_ideal/spectrum.svg), [inl_dnl](nyquist_10b_non_ideal/inl_dnl.svg) |
| `nyquist_12b_ideal` | Nyquist | 12-bit | ideal | 73.81 | 91.03 | 92.06 | 11.97 | 0.249 | 0.624 | **PASS** | [spectrum](nyquist_12b_ideal/spectrum.svg), [inl_dnl](nyquist_12b_ideal/inl_dnl.svg) |
| `nyquist_12b_non_ideal` | Nyquist | 12-bit | non_ideal | 62.30 | 84.87 | 74.86 | 10.06 | 0.874 | 1.375 | **PASS** | [spectrum](nyquist_12b_non_ideal/spectrum.svg), [inl_dnl](nyquist_12b_non_ideal/inl_dnl.svg) |
| `nyquist_14b_ideal` | Nyquist | 14-bit | ideal | 85.54 | 103.40 | 103.11 | 13.92 | — | — | **PASS** | [spectrum](nyquist_14b_ideal/spectrum.svg) |
| `nyquist_14b_non_ideal` | Nyquist | 14-bit | non_ideal | 62.63 | 83.90 | 75.02 | 10.11 | — | — | **PASS** | [spectrum](nyquist_14b_non_ideal/spectrum.svg) |
| `nyquist_16b_ideal` | Nyquist | 16-bit | ideal | 97.60 | 114.30 | 453.08 | 15.92 | — | — | **PASS** | [spectrum](nyquist_16b_ideal/spectrum.svg) |
| `nyquist_16b_non_ideal` | Nyquist | 16-bit | non_ideal | 62.62 | 84.20 | 74.98 | 10.11 | — | — | **PASS** | [spectrum](nyquist_16b_non_ideal/spectrum.svg) |
| `nyquist_18b_ideal` | Nyquist | 18-bit | ideal | 109.60 | 126.89 | 465.12 | 17.91 | — | — | **PASS** | [spectrum](nyquist_18b_ideal/spectrum.svg) |
| `nyquist_18b_non_ideal` | Nyquist | 18-bit | non_ideal | 62.63 | 84.24 | 75.01 | 10.11 | — | — | **PASS** | [spectrum](nyquist_18b_non_ideal/spectrum.svg) |
| `nyquist_20b_ideal` | Nyquist | 20-bit | ideal | 121.79 | 139.01 | 477.16 | 19.94 | — | — | **PASS** | [spectrum](nyquist_20b_ideal/spectrum.svg) |
| `nyquist_20b_non_ideal` | Nyquist | 20-bit | non_ideal | 62.63 | 84.23 | 75.00 | 10.11 | — | — | **PASS** | [spectrum](nyquist_20b_non_ideal/spectrum.svg) |
| `sar_6b_ideal` | SAR | 6-bit | ideal | 37.78 | 51.04 | 54.79 | 5.98 | 0.216 | 0.587 | **PASS** | [spectrum](sar_6b_ideal/spectrum.svg), [inl_dnl](sar_6b_ideal/inl_dnl.svg) |
| `sar_6b_non_ideal` | SAR | 6-bit | non_ideal | 37.77 | 52.04 | 54.04 | 5.98 | 0.211 | 0.230 | **PASS** | [spectrum](sar_6b_non_ideal/spectrum.svg), [inl_dnl](sar_6b_non_ideal/inl_dnl.svg) |
| `sar_8b_ideal` | SAR | 8-bit | ideal | 49.81 | 67.07 | 69.36 | 7.98 | 0.241 | 0.616 | **PASS** | [spectrum](sar_8b_ideal/spectrum.svg), [inl_dnl](sar_8b_ideal/inl_dnl.svg) |
| `sar_8b_non_ideal` | SAR | 8-bit | non_ideal | 49.43 | 67.77 | 63.10 | 7.92 | 0.488 | 0.700 | **PASS** | [spectrum](sar_8b_non_ideal/spectrum.svg), [inl_dnl](sar_8b_non_ideal/inl_dnl.svg) |
| `sar_10b_ideal` | SAR | 10-bit | ideal | 62.02 | 78.05 | 84.35 | 10.01 | 0.248 | 0.623 | **PASS** | [spectrum](sar_10b_ideal/spectrum.svg), [inl_dnl](sar_10b_ideal/inl_dnl.svg) |
| `sar_10b_non_ideal` | SAR | 10-bit | non_ideal | 59.14 | 78.77 | 68.43 | 9.53 | 0.751 | 1.581 | **PASS** | [spectrum](sar_10b_non_ideal/spectrum.svg), [inl_dnl](sar_10b_non_ideal/inl_dnl.svg) |
| `sar_12b_ideal` | SAR | 12-bit | ideal | 74.11 | 89.83 | 91.04 | 12.02 | 0.249 | 0.624 | **PASS** | [spectrum](sar_12b_ideal/spectrum.svg), [inl_dnl](sar_12b_ideal/inl_dnl.svg) |
| `sar_12b_non_ideal` | SAR | 12-bit | non_ideal | 62.39 | 78.26 | 72.34 | 10.07 | 1.717 | 3.079 | **PASS** | [spectrum](sar_12b_non_ideal/spectrum.svg), [inl_dnl](sar_12b_non_ideal/inl_dnl.svg) |
| `sar_14b_ideal` | SAR | 14-bit | ideal | 86.00 | 102.77 | 102.47 | 13.99 | — | — | **PASS** | [spectrum](sar_14b_ideal/spectrum.svg) |
| `sar_14b_non_ideal` | SAR | 14-bit | non_ideal | 62.74 | 80.02 | 74.76 | 10.13 | — | — | **PASS** | [spectrum](sar_14b_non_ideal/spectrum.svg) |
| `sar_16b_ideal` | SAR | 16-bit | ideal | 97.93 | 114.80 | 453.35 | 15.97 | — | — | **PASS** | [spectrum](sar_16b_ideal/spectrum.svg) |
| `sar_16b_non_ideal` | SAR | 16-bit | non_ideal | 62.91 | 84.47 | 74.12 | 10.16 | — | — | **PASS** | [spectrum](sar_16b_non_ideal/spectrum.svg) |
| `sar_18b_ideal` | SAR | 18-bit | ideal | 110.09 | 125.71 | 465.39 | 18.00 | — | — | **PASS** | [spectrum](sar_18b_ideal/spectrum.svg) |
| `sar_18b_non_ideal` | SAR | 18-bit | non_ideal | 62.87 | 84.50 | 75.86 | 10.15 | — | — | **PASS** | [spectrum](sar_18b_non_ideal/spectrum.svg) |
| `sar_20b_ideal` | SAR | 20-bit | ideal | 122.00 | 139.73 | 477.43 | 19.97 | — | — | **PASS** | [spectrum](sar_20b_ideal/spectrum.svg) |
| `sar_20b_non_ideal` | SAR | 20-bit | non_ideal | 62.90 | 84.50 | 74.36 | 10.16 | — | — | **PASS** | [spectrum](sar_20b_non_ideal/spectrum.svg) |
| `pipelined_6b_ideal` | Pipelined | 6-bit | ideal | 37.78 | 51.04 | 54.79 | 5.98 | 0.216 | 0.587 | **PASS** | [spectrum](pipelined_6b_ideal/spectrum.svg), [inl_dnl](pipelined_6b_ideal/inl_dnl.svg) |
| `pipelined_6b_non_ideal` | Pipelined | 6-bit | non_ideal | 37.42 | 53.24 | 57.50 | 5.92 | 0.271 | 0.215 | **PASS** | [spectrum](pipelined_6b_non_ideal/spectrum.svg), [inl_dnl](pipelined_6b_non_ideal/inl_dnl.svg) |
| `pipelined_8b_ideal` | Pipelined | 8-bit | ideal | 49.81 | 67.07 | 69.36 | 7.98 | 0.241 | 0.616 | **PASS** | [spectrum](pipelined_8b_ideal/spectrum.svg), [inl_dnl](pipelined_8b_ideal/inl_dnl.svg) |
| `pipelined_8b_non_ideal` | Pipelined | 8-bit | non_ideal | 48.10 | 58.71 | 56.78 | 7.70 | 0.741 | 0.615 | **PASS** | [spectrum](pipelined_8b_non_ideal/spectrum.svg), [inl_dnl](pipelined_8b_non_ideal/inl_dnl.svg) |
| `pipelined_10b_ideal` | Pipelined | 10-bit | ideal | 62.02 | 78.05 | 84.35 | 10.01 | 0.248 | 0.623 | **PASS** | [spectrum](pipelined_10b_ideal/spectrum.svg), [inl_dnl](pipelined_10b_ideal/inl_dnl.svg) |
| `pipelined_10b_non_ideal` | Pipelined | 10-bit | non_ideal | 52.40 | 58.62 | 56.60 | 8.41 | 3.506 | 2.777 | **PASS** | [spectrum](pipelined_10b_non_ideal/spectrum.svg), [inl_dnl](pipelined_10b_non_ideal/inl_dnl.svg) |
| `pipelined_12b_ideal` | Pipelined | 12-bit | ideal | 74.11 | 89.83 | 91.04 | 12.02 | 0.249 | 0.624 | **PASS** | [spectrum](pipelined_12b_ideal/spectrum.svg), [inl_dnl](pipelined_12b_ideal/inl_dnl.svg) |
| `pipelined_12b_non_ideal` | Pipelined | 12-bit | non_ideal | 52.79 | 58.34 | 56.72 | 8.48 | 13.084 | 10.506 | **PASS** | [spectrum](pipelined_12b_non_ideal/spectrum.svg), [inl_dnl](pipelined_12b_non_ideal/inl_dnl.svg) |
| `pipelined_14b_ideal` | Pipelined | 14-bit | ideal | 86.00 | 102.77 | 102.47 | 13.99 | — | — | **PASS** | [spectrum](pipelined_14b_ideal/spectrum.svg) |
| `pipelined_14b_non_ideal` | Pipelined | 14-bit | non_ideal | 52.83 | 58.34 | 56.70 | 8.48 | — | — | **PASS** | [spectrum](pipelined_14b_non_ideal/spectrum.svg) |
| `pipelined_16b_ideal` | Pipelined | 16-bit | ideal | 97.93 | 114.80 | 453.35 | 15.97 | — | — | **PASS** | [spectrum](pipelined_16b_ideal/spectrum.svg) |
| `pipelined_16b_non_ideal` | Pipelined | 16-bit | non_ideal | 52.83 | 58.33 | 56.69 | 8.48 | — | — | **PASS** | [spectrum](pipelined_16b_non_ideal/spectrum.svg) |
| `pipelined_18b_ideal` | Pipelined | 18-bit | ideal | 110.09 | 125.71 | 465.39 | 18.00 | — | — | **PASS** | [spectrum](pipelined_18b_ideal/spectrum.svg) |
| `pipelined_18b_non_ideal` | Pipelined | 18-bit | non_ideal | 52.83 | 58.34 | 56.69 | 8.48 | — | — | **PASS** | [spectrum](pipelined_18b_non_ideal/spectrum.svg) |
| `pipelined_20b_ideal` | Pipelined | 20-bit | ideal | 122.00 | 139.73 | 477.43 | 19.97 | — | — | **PASS** | [spectrum](pipelined_20b_ideal/spectrum.svg) |
| `pipelined_20b_non_ideal` | Pipelined | 20-bit | non_ideal | 52.83 | 58.34 | 56.69 | 8.48 | — | — | **PASS** | [spectrum](pipelined_20b_non_ideal/spectrum.svg) |
| `flash_6b_ideal` | Flash | 6-bit | ideal | 37.78 | 51.04 | 54.79 | 5.98 | 0.216 | 0.587 | **PASS** | [spectrum](flash_6b_ideal/spectrum.svg), [inl_dnl](flash_6b_ideal/inl_dnl.svg) |
| `flash_6b_non_ideal` | Flash | 6-bit | non_ideal | 35.57 | 49.89 | 45.93 | 5.62 | 1.000 | 0.780 | **PASS** | [spectrum](flash_6b_non_ideal/spectrum.svg), [inl_dnl](flash_6b_non_ideal/inl_dnl.svg) |
| `flash_8b_ideal` | Flash | 8-bit | ideal | 49.81 | 67.07 | 69.36 | 7.98 | 0.241 | 0.616 | **PASS** | [spectrum](flash_8b_ideal/spectrum.svg), [inl_dnl](flash_8b_ideal/inl_dnl.svg) |
| `flash_8b_non_ideal` | Flash | 8-bit | non_ideal | 47.68 | 66.74 | 67.36 | 7.63 | 1.219 | 0.880 | **PASS** | [spectrum](flash_8b_non_ideal/spectrum.svg), [inl_dnl](flash_8b_non_ideal/inl_dnl.svg) |
| `flash_10b_ideal` | Flash | 10-bit | ideal | 62.02 | 78.05 | 84.35 | 10.01 | 0.248 | 0.623 | **PASS** | [spectrum](flash_10b_ideal/spectrum.svg), [inl_dnl](flash_10b_ideal/inl_dnl.svg) |
| `flash_10b_non_ideal` | Flash | 10-bit | non_ideal | 58.06 | 78.25 | 69.63 | 9.35 | 1.180 | 1.076 | **PASS** | [spectrum](flash_10b_non_ideal/spectrum.svg), [inl_dnl](flash_10b_non_ideal/inl_dnl.svg) |
| `flash_12b_ideal` | Flash | 12-bit | ideal | 74.11 | 89.83 | 91.04 | 12.02 | 0.249 | 0.624 | **PASS** | [spectrum](flash_12b_ideal/spectrum.svg), [inl_dnl](flash_12b_ideal/inl_dnl.svg) |
| `flash_12b_non_ideal` | Flash | 12-bit | non_ideal | 62.40 | 84.01 | 76.35 | 10.07 | 2.141 | 1.716 | **PASS** | [spectrum](flash_12b_non_ideal/spectrum.svg), [inl_dnl](flash_12b_non_ideal/inl_dnl.svg) |
| `lc-adc_6b_ideal` | LC-ADC | 6-bit | ideal | 36.22 | 42.92 | 37.28 | 5.72 | 0.225 | 0.596 | **PASS** | [spectrum](lc-adc_6b_ideal/spectrum.svg), [inl_dnl](lc-adc_6b_ideal/inl_dnl.svg) |
| `lc-adc_6b_non_ideal` | LC-ADC | 6-bit | non_ideal | 31.86 | 46.72 | 41.79 | 5.00 | 0.470 | 0.358 | **PASS** | [spectrum](lc-adc_6b_non_ideal/spectrum.svg), [inl_dnl](lc-adc_6b_non_ideal/inl_dnl.svg) |
| `lc-adc_8b_ideal` | LC-ADC | 8-bit | ideal | 48.64 | 62.30 | 56.11 | 7.79 | 0.244 | 0.618 | **PASS** | [spectrum](lc-adc_8b_ideal/spectrum.svg), [inl_dnl](lc-adc_8b_ideal/inl_dnl.svg) |
| `lc-adc_8b_non_ideal` | LC-ADC | 8-bit | non_ideal | 42.93 | 62.07 | 54.91 | 6.84 | 0.502 | 0.501 | **PASS** | [spectrum](lc-adc_8b_non_ideal/spectrum.svg), [inl_dnl](lc-adc_8b_non_ideal/inl_dnl.svg) |
| `lc-adc_10b_ideal` | LC-ADC | 10-bit | ideal | 61.76 | 78.24 | 76.47 | 9.97 | 0.248 | 0.623 | **PASS** | [spectrum](lc-adc_10b_ideal/spectrum.svg), [inl_dnl](lc-adc_10b_ideal/inl_dnl.svg) |
| `lc-adc_10b_non_ideal` | LC-ADC | 10-bit | non_ideal | 55.84 | 77.04 | 67.29 | 8.98 | 1.242 | 1.331 | **PASS** | [spectrum](lc-adc_10b_non_ideal/spectrum.svg), [inl_dnl](lc-adc_10b_non_ideal/inl_dnl.svg) |
| `sd_o1_1b_osr32_ideal` | ΔΣ Order-1 (1b) | OSR=32 | ideal | 38.82 | 51.35 | 58.02 | 6.16 | — | — | **PASS** | [spectrum](sd_o1_1b_osr32_ideal/spectrum.svg) |
| `sd_o1_1b_osr32_non_ideal` | ΔΣ Order-1 (1b) | OSR=32 | non_ideal | 39.28 | 52.90 | 59.87 | 6.23 | — | — | **PASS** | [spectrum](sd_o1_1b_osr32_non_ideal/spectrum.svg) |
| `sd_o1_1b_osr64_ideal` | ΔΣ Order-1 (1b) | OSR=64 | ideal | 46.68 | 56.86 | 58.02 | 7.46 | — | — | **PASS** | [spectrum](sd_o1_1b_osr64_ideal/spectrum.svg) |
| `sd_o1_1b_osr64_non_ideal` | ΔΣ Order-1 (1b) | OSR=64 | non_ideal | 46.91 | 55.70 | 59.87 | 7.50 | — | — | **PASS** | [spectrum](sd_o1_1b_osr64_non_ideal/spectrum.svg) |
| `sd_o1_1b_osr128_ideal` | ΔΣ Order-1 (1b) | OSR=128 | ideal | 55.97 | 62.16 | 59.46 | 9.00 | — | — | **PASS** | [spectrum](sd_o1_1b_osr128_ideal/spectrum.svg) |
| `sd_o1_1b_osr128_non_ideal` | ΔΣ Order-1 (1b) | OSR=128 | non_ideal | 55.91 | 62.28 | 60.63 | 9.00 | — | — | **PASS** | [spectrum](sd_o1_1b_osr128_non_ideal/spectrum.svg) |
| `sd_o2_1b_osr32_ideal` | ΔΣ Order-2 (1b) | OSR=32 | ideal | 55.21 | 67.48 | 91.30 | 8.88 | — | — | **PASS** | [spectrum](sd_o2_1b_osr32_ideal/spectrum.svg) |
| `sd_o2_1b_osr32_non_ideal` | ΔΣ Order-2 (1b) | OSR=32 | non_ideal | 55.42 | 66.25 | 83.29 | 8.91 | — | — | **PASS** | [spectrum](sd_o2_1b_osr32_non_ideal/spectrum.svg) |
| `sd_o2_1b_osr64_ideal` | ΔΣ Order-2 (1b) | OSR=64 | ideal | 70.27 | 80.85 | 91.30 | 11.38 | — | — | **PASS** | [spectrum](sd_o2_1b_osr64_ideal/spectrum.svg) |
| `sd_o2_1b_osr64_non_ideal` | ΔΣ Order-2 (1b) | OSR=64 | non_ideal | 67.71 | 81.60 | 83.29 | 10.96 | — | — | **PASS** | [spectrum](sd_o2_1b_osr64_non_ideal/spectrum.svg) |
| `sd_o2_1b_osr128_ideal` | ΔΣ Order-2 (1b) | OSR=128 | ideal | 85.37 | 93.50 | 92.21 | 13.89 | — | — | **PASS** | [spectrum](sd_o2_1b_osr128_ideal/spectrum.svg) |
| `sd_o2_1b_osr128_non_ideal` | ΔΣ Order-2 (1b) | OSR=128 | non_ideal | 73.35 | 85.55 | 84.19 | 11.89 | — | — | **PASS** | [spectrum](sd_o2_1b_osr128_non_ideal/spectrum.svg) |
| `sd_o2_3b_osr32_ideal` | ΔΣ Order-2 (3b) | OSR=32 | ideal | 76.20 | 89.00 | 113.26 | 12.37 | — | — | **PASS** | [spectrum](sd_o2_3b_osr32_ideal/spectrum.svg) |
| `sd_o2_3b_osr64_ideal` | ΔΣ Order-2 (3b) | OSR=64 | ideal | 91.14 | 101.04 | 113.26 | 14.85 | — | — | **PASS** | [spectrum](sd_o2_3b_osr64_ideal/spectrum.svg) |
| `sd_o2_3b_osr128_ideal` | ΔΣ Order-2 (3b) | OSR=128 | ideal | 103.97 | 111.95 | 386.14 | 16.98 | — | — | **PASS** | [spectrum](sd_o2_3b_osr128_ideal/spectrum.svg) |
