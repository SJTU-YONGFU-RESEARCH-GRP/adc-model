#!/usr/bin/env python3
"""Run multi-architecture, multi-resolution, ideal vs non-ideal verification matrix."""

from __future__ import annotations

import argparse
from pathlib import Path

from adc_model.verification_matrix import run_verification_matrix


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("outputs/matrix"),
        help="Directory for verification matrix report, plots, and per-case artifacts",
    )
    parser.add_argument(
        "--quick",
        action="store_true",
        help="Use shorter record lengths for fast smoke runs",
    )
    args = parser.parse_args()
    summary = run_verification_matrix(args.output_dir, quick=args.quick)
    print(
        f"Verification matrix: {summary['passed_count']}/{summary['total_count']} passed -> "
        f"{summary['report_path']}"
    )


if __name__ == "__main__":
    main()
