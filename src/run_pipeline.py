"""Single entry point for the complete voice-of-customer pipeline."""

from __future__ import annotations

import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = PROJECT_ROOT / "src"
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from data.generate_reviews_data import generate_reviews
from nlp_features import analyze
from train_classifier import train
from genai_insights import generate_report


def main() -> None:
    print("=" * 72)
    print("Product Review & Voice-of-Customer Intelligence System")
    print("=" * 72)

    dataset_path = generate_reviews()
    analyze(dataset_path)
    train(dataset_path)
    generate_report()

    print("=" * 72)
    print("Pipeline complete. Generated files:")
    for path in sorted((PROJECT_ROOT / "outputs").glob("*")):
        print(f"- {path}")


if __name__ == "__main__":
    main()
