from __future__ import annotations

import argparse
from pathlib import Path

from .engine import run_pipeline


def main() -> None:
    parser = argparse.ArgumentParser(description="Time-phased construction site layout optimizer")
    parser.add_argument("--data_dir", type=Path, required=True)
    parser.add_argument("--out_dir", type=Path, required=True)
    args = parser.parse_args()

    result = run_pipeline(args.data_dir, args.out_dir)
    print("Optimization finished")
    print(f"Baseline objective: {result['baseline'].objective:.2f}")
    print(f"Improved objective: {result['improved'].objective:.2f}")
    print(f"Outputs in: {result['output_dir']}")


if __name__ == "__main__":
    main()
