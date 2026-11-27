"""Demo: build the lighthouse film and print the summary.

Run:  python demo.py [--out outputs]
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from filmpipeline.cli import DEMO_IDEA, _print_summary
from filmpipeline.pipeline import run_pipeline


def main():
    parser = argparse.ArgumentParser(description="Demo the AI Film Pipeline.")
    parser.add_argument("--out", default=None, help="Write artefacts to this directory.")
    args = parser.parse_args()
    result = run_pipeline(DEMO_IDEA, out_dir=args.out)
    _print_summary(result)
    print()
    print("Idea:", DEMO_IDEA)
    print("Critic issues:", result["review"].issues or "none")
    if args.out:
        print(f"Artefacts written to {args.out}/")


if __name__ == "__main__":
    main()
