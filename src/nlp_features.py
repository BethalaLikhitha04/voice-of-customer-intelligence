"""Text normalization and TF-IDF feature analysis."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer


PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_INPUT = PROJECT_ROOT / "data" / "product_reviews.csv"
DEFAULT_OUTPUT = PROJECT_ROOT / "outputs" / "nlp_analysis.json"

NON_ALNUM = re.compile(r"[^a-z0-9\s]")
MULTISPACE = re.compile(r"\s+")


def clean_text(text: object) -> str:
    """Lowercase text and remove punctuation, digits, and extra whitespace."""
    value = "" if pd.isna(text) else str(text)
    value = value.lower()
    value = NON_ALNUM.sub(" ", value)
    value = re.sub(r"\d+", " ", value)
    return MULTISPACE.sub(" ", value).strip()


def top_terms_by_group(
    df: pd.DataFrame,
    group_column: str,
    text_column: str = "clean_text",
    top_n: int = 12,
) -> dict[str, list[dict[str, float | str]]]:
    """Extract the highest-weight TF-IDF 1-grams and 2-grams for each group."""
    result: dict[str, list[dict[str, float | str]]] = {}
    for group_name, group in df.groupby(group_column):
        if not str(group_name) or str(group_name).lower() == "nan":
            continue
        vectorizer = TfidfVectorizer(
            stop_words="english",
            ngram_range=(1, 2),
            min_df=1,
            max_features=1000,
        )
        matrix = vectorizer.fit_transform(group[text_column].fillna(""))
        if matrix.shape[1] == 0:
            continue
        mean_tfidf = matrix.mean(axis=0).A1
        indices = mean_tfidf.argsort()[::-1][:top_n]
        names = vectorizer.get_feature_names_out()
        result[str(group_name)] = [
            {"term": str(names[index]), "score": round(float(mean_tfidf[index]), 4)}
            for index in indices
        ]
    return result


def analyze(input_path: Path = DEFAULT_INPUT, output_path: Path = DEFAULT_OUTPUT) -> dict:
    """Load reviews, normalize text, and write TF-IDF summaries."""
    df = pd.read_csv(input_path)
    if "review_text" not in df.columns:
        raise ValueError("Dataset must contain a 'review_text' column.")
    df["clean_text"] = df["review_text"].map(clean_text)

    analysis = {
        "top_terms_by_product": top_terms_by_group(df, "product") if "product" in df else {},
        "top_terms_by_issue_theme": (
            top_terms_by_group(df, "issue_theme") if "issue_theme" in df else {}
        ),
    }
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(analysis, indent=2), encoding="utf-8")
    print(f"NLP analysis saved to: {output_path}")
    return analysis


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    analyze(args.input, args.output)
