# ADC Architecture Benchmark Report

## Dynamic & Static Summary

| Architecture | Category | SNDR (dB) | SFDR (dB) | ENOB (bits) | Max \|DNL\| (LSB) | Max \|INL\| (LSB) |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Nyquist (10b) | Nyquist | 60.39 | 78.29 | 9.74 | 0.497 | 0.636 |
| SAR (10b, 3% mismatch) | Nyquist SAR | 59.59 | 73.39 | 9.61 | 0.563 | 1.259 |
| Pipelined (10b, 1% gain err) | Nyquist Pipelined | 50.96 | 56.58 | 8.17 | 3.991 | 4.366 |
| Flash (8b, 0.25 LSB comp σ) | Nyquist Flash | 47.74 | 65.69 | 7.64 | 0.986 | 1.208 |
| LC-ADC (8b, non-ideal) | Event-Driven LC | 42.92 | 60.30 | 6.84 | 2.244 | 2.196 |
| ΔΣ 1st-Order (OSR=64) | Oversampling | 46.68 | 56.86 | 7.46 | — | — |
| ΔΣ 2nd-Order (OSR=64) | Oversampling | 70.27 | 80.85 | 11.38 | — | — |

## Resolution Sweep (6–20 Bits) & Cross-Engine Parity

| Bits | Condition | Engine | SNDR (dB) | SFDR (dB) | THD (dB) | ENOB (bits) | ΔSNDR vs Python (dB) | ΔENOB vs Python |
| ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 6 | ideal | `python` | 37.48 | 51.79 | 52.06 | 5.93 | +0.000 | +0.000 |
| 6 | ideal | `ngspice` | 37.48 | 51.79 | 52.06 | 5.93 | +0.000 | +0.000 |
| 8 | ideal | `python` | 49.43 | 66.20 | 68.49 | 7.92 | +0.000 | +0.000 |
| 8 | ideal | `ngspice` | 49.43 | 66.20 | 68.49 | 7.92 | +0.000 | +0.000 |
| 10 | ideal | `python` | 61.39 | 78.59 | 77.29 | 9.91 | +0.000 | +0.000 |
| 10 | ideal | `ngspice` | 61.39 | 78.59 | 77.29 | 9.91 | +0.000 | +0.000 |
| 12 | ideal | `python` | 73.81 | 91.03 | 92.06 | 11.97 | +0.000 | +0.000 |
| 12 | ideal | `ngspice` | 73.81 | 91.03 | 92.06 | 11.97 | +0.000 | +0.000 |
| 14 | ideal | `python` | 85.54 | 103.40 | 103.11 | 13.92 | +0.000 | +0.000 |
| 14 | ideal | `ngspice` | 85.54 | 103.40 | 103.11 | 13.92 | +0.000 | +0.000 |
| 16 | ideal | `python` | 97.60 | 114.30 | 453.08 | 15.92 | +0.000 | +0.000 |
| 16 | ideal | `ngspice` | 97.60 | 114.15 | 453.08 | 15.92 | -0.003 | -0.000 |
| 18 | ideal | `python` | 109.60 | 126.89 | 465.12 | 17.91 | +0.000 | +0.000 |
| 18 | ideal | `ngspice` | 109.60 | 126.89 | 465.12 | 17.91 | +0.000 | +0.000 |
| 20 | ideal | `python` | 121.79 | 139.01 | 477.16 | 19.94 | +0.000 | +0.000 |
| 20 | ideal | `ngspice` | 121.79 | 139.01 | 477.16 | 19.94 | +0.000 | +0.000 |
| 6 | non_ideal | `python` | 37.47 | 51.01 | 52.34 | 5.93 | +0.000 | +0.000 |
| 6 | non_ideal | `ngspice` | 37.47 | 51.01 | 52.34 | 5.93 | +0.000 | +0.000 |
| 8 | non_ideal | `python` | 49.16 | 66.35 | 68.61 | 7.87 | +0.000 | +0.000 |
| 8 | non_ideal | `ngspice` | 49.16 | 66.35 | 68.61 | 7.87 | +0.000 | +0.000 |
| 10 | non_ideal | `python` | 58.98 | 77.75 | 76.70 | 9.51 | +0.000 | +0.000 |
| 10 | non_ideal | `ngspice` | 58.98 | 77.75 | 76.70 | 9.51 | +0.000 | +0.000 |
| 12 | non_ideal | `python` | 62.35 | 83.78 | 77.23 | 10.07 | +0.000 | +0.000 |
| 12 | non_ideal | `ngspice` | 62.35 | 83.84 | 77.26 | 10.07 | -0.000 | -0.000 |
| 14 | non_ideal | `python` | 62.62 | 84.13 | 77.01 | 10.11 | +0.000 | +0.000 |
| 14 | non_ideal | `ngspice` | 62.63 | 84.12 | 77.00 | 10.11 | +0.003 | +0.000 |
| 16 | non_ideal | `python` | 62.63 | 84.25 | 77.05 | 10.11 | +0.000 | +0.000 |
| 16 | non_ideal | `ngspice` | 62.63 | 84.24 | 77.04 | 10.11 | +0.001 | +0.000 |
| 18 | non_ideal | `python` | 62.63 | 84.22 | 77.06 | 10.11 | +0.000 | +0.000 |
| 18 | non_ideal | `ngspice` | 62.63 | 84.22 | 77.06 | 10.11 | +0.000 | +0.000 |
| 20 | non_ideal | `python` | 62.63 | 84.23 | 77.05 | 10.11 | +0.000 | +0.000 |
| 20 | non_ideal | `ngspice` | 62.63 | 84.22 | 77.06 | 10.11 | -0.000 | -0.000 |

## Figures

- [OSR Sweep](osr_sweep.svg)
- [Architecture Comparison](architecture_comparison.svg)
- [Static Linearity Comparison](linearity_comparison.svg)
- [6–20 Bit Resolution Sweep](bits_sweep.svg)
- [Cross-Engine Parity (Python / ngspice / Spectre)](engine_cross_benchmark.svg)
