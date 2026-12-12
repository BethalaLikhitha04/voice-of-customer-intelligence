"""Generate grounded executive briefs with Gemini or a deterministic offline fallback."""

from __future__ import annotations

import argparse
import os
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv


PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_INPUT = PROJECT_ROOT / "outputs" / "scored_reviews.csv"
DEFAULT_OUTPUT = PROJECT_ROOT / "outputs" / "executive_insight_report.md"


THEME_ACTIONS = {
    "battery_life": (
        "Audit battery capacity, charge-management software, and runtime testing.",
        "Prioritize a battery regression test and publish realistic runtime guidance.",
    ),
    "connectivity": (
        "Reproduce pairing drops across supported devices and network environments.",
        "Improve reconnection behavior and add diagnostic logging to firmware.",
    ),
    "durability": (
        "Inspect failed components and compare warranty-return patterns.",
        "Strengthen the affected enclosure or component and add accelerated wear testing.",
    ),
    "ease_of_use": (
        "Review setup and settings flows with customer-observation sessions.",
        "Simplify labels, documentation, and in-product guidance.",
    ),
    "performance": (
        "Create a trace for inconsistent or slow behavior under normal workloads.",
        "Set measurable performance targets and add regression tests before release.",
    ),
    "customer_service": (
        "Measure response, resolution, and ticket-reopen times.",
        "Improve ownership, escalation, and status updates for unresolved cases.",
    ),
}


def offline_brief(product: str, theme: str, count: int, samples: list[str]) -> str:
    """Create a deterministic, evidence-grounded brief without an API."""
    root_cause, action = THEME_ACTIONS.get(
        theme,
        (
            "Review the supplied reviews for a recurring root-cause pattern.",
            "Route the issue to the responsible product owner for validation.",
        ),
    )
    evidence = " ".join(f'"{sample}"' for sample in samples[:3])
    return (
        f"### {theme.replace('_', ' ').title()}\n\n"
        f"- **Review count:** {count}\n"
        f"- **Likely root-cause hypothesis:** {root_cause}\n"
        f"- **Representative negative feedback:** {evidence}\n"
        f"- **Recommended action:** {action}\n"
    )


def grounded_prompt(product: str, theme: str, count: int, samples: list[str]) -> str:
    """Build a prompt that allows only provided, aggregated evidence."""
    evidence = "\n".join(f"- {sample}" for sample in samples[:5])
    return f"""You are an executive customer-insights analyst.

Create a concise grounded brief for product "{product}" and issue theme "{theme}".

Provided data only:
- Negative review count for this product/theme: {count}
- Representative review text:
{evidence}

Rules:
- Do not invent facts, numbers, severity claims, or causes not directly supported by the provided reviews.
- Use the exact count {count}; do not estimate or add percentages.
- Clearly label uncertain hypotheses.
- Return: root-cause hypothesis, representative evidence, and 2 prioritized action items.
- Keep it concise and suitable for a director-level report.
"""


def live_brief(product: str, theme: str, count: int, samples: list[str]) -> str | None:
    """Call Gemini only when GEMINI_API_KEY is configured."""
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        return None
    try:
        from google import genai

        client = genai.Client(api_key=api_key)
        response = client.models.generate_content(
            model="gemini-2.0-flash",
            contents=grounded_prompt(product, theme, count, samples),
        )
        return response.text.strip() if getattr(response, "text", None) else None
    except Exception as exc:
        print(f"Gemini unavailable ({exc.__class__.__name__}); using offline fallback.")
        return None


def generate_report(
    input_path: Path = DEFAULT_INPUT,
    output_path: Path = DEFAULT_OUTPUT,
) -> Path:
    """Aggregate negative reviews and synthesize one section per product/theme."""
    load_dotenv(PROJECT_ROOT / ".env")
    df = pd.read_csv(input_path)
    required = {"product", "rating", "review_text", "predicted_theme"}
    missing = required.difference(df.columns)
    if missing:
        raise ValueError(f"Scored dataset is missing required columns: {sorted(missing)}")

    negative = df[
        (df["rating"].astype(float) <= 3)
        & df["predicted_theme"].astype(str).ne("none")
    ].copy()

    mode = "Gemini API" if os.getenv("GEMINI_API_KEY") else "deterministic offline fallback"
    report = [
        "# Executive Voice-of-Customer Insight Report",
        "",
        f"**Synthesis mode:** {mode}",
        "",
        "## Scope",
        "",
        f"- Negative reviews analyzed: **{len(negative)}**",
        "- Negative is defined as a rating of 1 to 3.",
        "- Themes are model predictions; findings should be validated with product teams.",
        "- LLM prompts include only grouped counts and representative review text.",
        "",
    ]

    if negative.empty:
        report.extend(["## Executive Summary", "", "No negative reviews were found."])
    else:
        total = len(negative)
        top_products = negative["product"].value_counts()
        report.extend(["## Executive Summary", "", "Top products in the negative-review set:"])
        for product, count in top_products.head(5).items():
            report.append(f"- **{product}:** {count} negative reviews")
        report.extend(["", "## Product and Theme Briefs", ""])

        for product in sorted(negative["product"].dropna().unique()):
            product_frame = negative[negative["product"] == product]
            report.append(f"# {product}")
            report.append("")
            for theme in sorted(product_frame["predicted_theme"].dropna().unique()):
                theme_frame = product_frame[product_frame["predicted_theme"] == theme]
                samples = (
                    theme_frame["review_text"]
                    .dropna()
                    .astype(str)
                    .drop_duplicates()
                    .head(5)
                    .tolist()
                )
                count = int(len(theme_frame))
                brief = live_brief(str(product), str(theme), count, samples)
                if brief is None:
                    brief = offline_brief(str(product), str(theme), count, samples)
                report.append(brief)
                report.append("")

        report.append("## Cross-Product Caveat")
        report.append("")
        report.append(
            f"This report summarizes {total} negative reviews. Counts and themes are based on "
            "the generated/scored dataset and the selected model; they are directional, not causal."
        )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text("\n".join(report), encoding="utf-8")
    print(f"Executive report saved to: {output_path}")
    return output_path


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    generate_report(args.input, args.output)
