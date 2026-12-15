#!/usr/bin/env python3
"""Run multi-architecture ADC benchmarks and generate SVG plots + BENCHMARK.md."""

from __future__ import annotations

import argparse
from pathlib import Path

from adc_model.benchmarks import run_all_benchmarks


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("outputs/benchmarks"),
        help="Directory for benchmark SVG plots and BENCHMARK.md",
    )
    parser.add_argument(
        "--quick",
        action="store_true",
        help="Use shorter record lengths for fast smoke runs",
    )
    parser.add_argument(
        "--engines",
        nargs="+",
        choices=["python", "ngspice", "spectre"],
        default=None,
        help="Engines for 6-20 bit cross-engine benchmark (default: auto-detect)",
    )
    args = parser.parse_args()
    engines = tuple(args.engines) if args.engines is not None else None
    result = run_all_benchmarks(args.output_dir, quick=args.quick, engines=engines)
    print(f"Benchmark report written to {result['report_path']}")


if __name__ == "__main__":
    main()
