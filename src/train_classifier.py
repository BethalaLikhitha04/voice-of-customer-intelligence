"""Train and compare leak-free text classifiers for issue-theme prediction."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
from joblib import dump
from sklearn.ensemble import RandomForestClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.svm import LinearSVC

try:
    from nlp_features import clean_text
except ModuleNotFoundError:
    from src.nlp_features import clean_text


PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_INPUT = PROJECT_ROOT / "data" / "product_reviews.csv"
OUTPUT_DIR = PROJECT_ROOT / "outputs"


def confidence_scores(model: Pipeline, texts: pd.Series) -> np.ndarray:
    """Get confidence scores for all classes, robust across classifier APIs."""
    if hasattr(model, "predict_proba"):
        probabilities = model.predict_proba(texts)
        return probabilities.max(axis=1)

    # LinearSVC has no probability API. Convert signed decision margins with
    # a numerically stable softmax-style normalization.
    decision = model.decision_function(texts)
    decision = np.atleast_2d(decision)
    if decision.shape[1] == 1:
        return (1.0 / (1.0 + np.exp(-decision[:, 0]))) 
    shifted = decision - decision.max(axis=1, keepdims=True)
    exp_scores = np.exp(shifted)
    probabilities = exp_scores / exp_scores.sum(axis=1, keepdims=True)
    return probabilities.max(axis=1)


def build_models(random_state: int = 42) -> dict[str, Pipeline]:
    """Create three independent TF-IDF pipelines."""
    common_vectorizer = dict(
        stop_words="english",
        ngram_range=(1, 2),
        sublinear_tf=True,
        max_features=10000,
    )
    return {
        "logistic_regression": Pipeline(
            [
                ("tfidf", TfidfVectorizer(**common_vectorizer)),
                (
                    "classifier",
                    LogisticRegression(max_iter=1000, class_weight="balanced", random_state=random_state),
                ),
            ]
        ),
        "linear_svc": Pipeline(
            [
                ("tfidf", TfidfVectorizer(**common_vectorizer)),
                (
                    "classifier",
                    LinearSVC(class_weight="balanced", random_state=random_state),
                ),
            ]
        ),
        "random_forest": Pipeline(
            [
                ("tfidf", TfidfVectorizer(**common_vectorizer)),
                (
                    "classifier",
                    RandomForestClassifier(
                        n_estimators=120,
                        class_weight="balanced",
                        random_state=random_state,
                        n_jobs=-1,
                    ),
                ),
            ]
        ),
    }


def train(input_path: Path = DEFAULT_INPUT, output_dir: Path = OUTPUT_DIR) -> dict:
    """Compare classifiers, select the highest macro-F1 model, and score every review."""
    df = pd.read_csv(input_path)
    required = {"review_text", "issue_theme"}
    missing = required.difference(df.columns)
    if missing:
        raise ValueError(f"Dataset is missing required columns: {sorted(missing)}")

    df["clean_text"] = df["review_text"].map(clean_text)
    labels = df["issue_theme"].astype(str)
    if labels.nunique() < 2:
        raise ValueError("At least two issue_theme classes are required.")

    train_text, test_text, train_labels, test_labels = train_test_split(
        df["clean_text"],
        labels,
        test_size=0.20,
        random_state=42,
        stratify=labels,
    )

    candidates: dict[str, Pipeline] = build_models()
    scores: dict[str, dict[str, object]] = {}
    best_name = ""
    best_score = -1.0
    best_model: Pipeline | None = None

    for name, model in candidates.items():
        model.fit(train_text, train_labels)
        predictions = model.predict(test_text)
        macro_f1 = float(f1_score(test_labels, predictions, average="macro"))
        accuracy = float(accuracy_score(test_labels, predictions))
        report = classification_report(test_labels, predictions, output_dict=True, zero_division=0)
        cm = confusion_matrix(test_labels, predictions, labels=sorted(labels.unique()))
        scores[name] = {
            "accuracy": round(accuracy, 4),
            "macro_f1": round(macro_f1, 4),
            "classification_report": report,
            "confusion_matrix": cm.tolist(),
            "confusion_matrix_labels": sorted(labels.unique()),
        }
        print(f"{name}: accuracy={accuracy:.4f}, macro_f1={macro_f1:.4f}")
        if macro_f1 > best_score:
            best_score = macro_f1
            best_name = name
            best_model = model

    assert best_model is not None
    df["predicted_theme"] = best_model.predict(df["clean_text"])
    df["confidence_score"] = confidence_scores(best_model, df["clean_text"]).round(4)

    output_dir.mkdir(parents=True, exist_ok=True)
    scored_path = output_dir / "scored_reviews.csv"
    df.to_csv(scored_path, index=False)
    dump(best_model, output_dir / "best_issue_theme_model.joblib")

    metrics = {
        "dataset_rows": int(len(df)),
        "test_size": 0.20,
        "random_state": 42,
        "candidates": scores,
        "best_model": best_name,
        "best_macro_f1": round(best_score, 4),
        "output_file": scored_path.name,
    }
    metrics_path = output_dir / "evaluation_metrics.json"
    metrics_path.write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    print(f"Best model: {best_name} (macro F1={best_score:.4f})")
    print(f"Scored reviews saved to: {scored_path}")
    print(f"Evaluation metrics saved to: {metrics_path}")
    return metrics


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--output-dir", type=Path, default=OUTPUT_DIR)
    args = parser.parse_args()
    train(args.input, args.output_dir)
