"""Generate a realistic synthetic product review dataset.

When product_reviews.csv already exists, this script leaves it untouched.
"""

from __future__ import annotations

import csv
import random
from datetime import date, timedelta
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent.parent
OUTPUT_PATH = PROJECT_ROOT / "data" / "product_reviews.csv"

PRODUCTS = [
    "NovaFit Smartwatch",
    "AeroBlend Coffee Maker",
    "EchoBook Wireless Earbuds",
    "BrightView Desk Lamp",
    "CleanSweep Robot Vacuum",
]

THEMES = [
    "battery_life",
    "connectivity",
    "durability",
    "ease_of_use",
    "performance",
    "customer_service",
]

RATING_TEMPLATES = {
    "positive": [
        "I am very happy with {product}. {positive} It exceeded my expectations.",
        "Great purchase. {positive} The overall experience has been smooth.",
        "This {short_name} works reliably. {positive}",
    ],
    "negative": {
        "battery_life": [
            "The battery dies much faster than advertised. {details}",
            "Battery life is disappointing and needs frequent charging. {details}",
        ],
        "connectivity": [
            "The device drops its connection too often. {details}",
            "Bluetooth pairing is unreliable around my home. {details}",
        ],
        "durability": [
            "The build feels fragile and developed wear quickly. {details}",
            "It stopped holding up after normal use. {details}",
        ],
        "ease_of_use": [
            "Setup and daily controls are confusing. {details}",
            "The instructions are unclear and common settings are hard to find. {details}",
        ],
        "performance": [
            "Performance is inconsistent and tasks take too long. {details}",
            "It does not deliver the speed or quality I expected. {details}",
        ],
        "customer_service": [
            "Support took too long to respond and did not resolve my issue. {details}",
            "Customer service was unhelpful and I am waiting for an answer. {details}",
        ],
    },
}

POSITIVE_TEXT = [
    "Setup was straightforward",
    "It feels polished and dependable",
    "It has been useful every day",
    "The controls are easy to understand",
    "The quality is impressive",
]

NEGATIVE_DETAILS = {
    "battery_life": ["The charger worked, but runtime is only a few hours.", "It drains overnight even when unused."],
    "connectivity": ["It disconnects when I move between rooms.", "Pairing fails repeatedly after a restart."],
    "durability": ["The hinge or enclosure already shows damage.", "It feels less sturdy than the description suggested."],
    "ease_of_use": ["I had to search online to change basic settings.", "The screen labels and app menu are not intuitive."],
    "performance": ["It freezes intermittently during normal use.", "Results are uneven and the delay is frustrating."],
    "customer_service": ["My replacement request has received no clear update.", "The agent closed the ticket without fixing the problem."],
}


def generate_reviews(output_path: Path = OUTPUT_PATH, count: int = 2500, seed: int = 42) -> Path:
    """Create the CSV once, preserving any externally supplied review data."""
    if output_path.exists():
        print(f"Using existing dataset: {output_path}")
        return output_path

    output_path.parent.mkdir(parents=True, exist_ok=True)
    rng = random.Random(seed)
    end_date = date(2026, 11, 30)

    with output_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=["review_id", "product", "rating", "review_text", "review_date", "issue_theme"],
        )
        writer.writeheader()
        for index in range(1, count + 1):
            product = rng.choice(PRODUCTS)
            if rng.random() < 0.68:
                theme = rng.choice(THEMES)
                rating = rng.choices([1, 2, 3], weights=[0.34, 0.38, 0.28], k=1)[0]
                template = rng.choice(RATING_TEMPLATES["negative"][theme])
                details = rng.choice(NEGATIVE_DETAILS[theme])
                text = template.format(product=product, details=details)
                short_name = product.split()[0]
            else:
                theme = "none"
                rating = rng.choices([4, 5], weights=[0.38, 0.62], k=1)[0]
                template = rng.choice(RATING_TEMPLATES["positive"])
                text = template.format(
                    product=product,
                    short_name=product.split()[0].lower(),
                    positive=rng.choice(POSITIVE_TEXT),
                )

            review_date = end_date - timedelta(days=rng.randint(0, 730))
            writer.writerow(
                {
                    "review_id": f"REV-{index:05d}",
                    "product": product,
                    "rating": rating,
                    "review_text": text,
                    "review_date": review_date.isoformat(),
                    "issue_theme": theme,
                }
            )

    print(f"Generated {count} synthetic reviews at: {output_path}")
    return output_path


if __name__ == "__main__":
    generate_reviews()
