# Product Review & Voice-of-Customer Intelligence System

An end-to-end, local-first portfolio project that turns thousands of product reviews into reproducible issue classifications and executive recommendations.

## Business problem

Product teams receive large volumes of unstructured feedback, but spreadsheets and manual reading make it difficult to identify recurring themes, prioritize fixes, and explain findings consistently.

This system separates the work:

- **NLP + Classical ML** rapidly clean and classify reviews at scale.
- **GenAI synthesis** turns grouped evidence into a concise executive narrative.
- **Offline fallback** keeps the full pipeline free and usable when no API key is available.

## Architecture

```text
Synthetic or external CSV
        |
        v
Regex normalization -> TF-IDF
        |
        v
Stratified 80/20 split
        |
        v
3 sklearn Pipelines
Logistic Regression | Linear SVC | Random Forest
        |
        v
Select best macro-F1 model -> scored_reviews.csv
        |
        v
Aggregate negative reviews by product/theme
        |
        v
Gemini API (optional) or deterministic offline brief
        |
        v
Executive Markdown report
```

The TF-IDF vectorizer and classifier are stored together in a `Pipeline`, so fitted preprocessing is never accidentally reused outside the training data. There is no text preprocessing or vocabulary fitted on the test set.

## Project structure

```text
voice-of-customer-intelligence/
├── data/
│   └── generate_reviews_data.py
├── src/
│   ├── nlp_features.py
│   ├── train_classifier.py
│   ├── genai_insights.py
│   └── run_pipeline.py
├── outputs/
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

## Windows setup and run (Command Prompt)

Open **Command Prompt** and run:

```cmd
cd voice-of-customer-intelligence
py -m venv .venv
.venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
python src\run_pipeline.py
```

The pipeline generates approximately 2,500 synthetic reviews when `data\product_reviews.csv` is absent. If a CSV already exists, the generator preserves it. It must contain `review_text`, `issue_theme`, `product`, and `rating` columns.

No API key is required. The default run uses the deterministic offline mode.

## Optional Gemini setup

Copy `.env.example` to `.env`, then set an API key if you choose:

```env
GEMINI_API_KEY=your_key_here
```

The live layer uses `google-genai` and Gemini Flash. API usage can incur provider charges, so the offline fallback remains the $0-cost default.

## Generated outputs

- `data\product_reviews.csv` - Synthetic source data
- `outputs\nlp_analysis.json` - TF-IDF terms by product and issue theme
- `outputs\scored_reviews.csv` - Every review with `predicted_theme` and `confidence_score`
- `outputs\evaluation_metrics.json` - Accuracy, macro F1, reports, and confusion matrices
- `outputs\best_issue_theme_model.joblib` - Selected fitted pipeline
- `outputs\executive_insight_report.md` - Grounded executive briefs and action items

## Grounding and privacy

The LLM receives only:

1. A product name.
2. A theme name.
3. The aggregated review count.
4. Up to five representative negative-review texts.

The prompt explicitly prohibits inventing facts or numbers. If no key is configured, the offline generator creates the same structured report from deterministic theme-to-action mappings and exact provided counts.

## Interview explanation

**Why hybrid?** TF-IDF and classical ML provide fast, explainable, reproducible classification, especially on thousands of reviews. A generative model is better suited to synthesizing patterns into language than acting as the only classifier. Aggregation and prompts keep synthesis grounded and auditable.

**What is the model target?** `issue_theme`, with `none` for positive/no-complaint reviews.

**How is the best model selected?** All three candidates are evaluated on the same stratified test set. The model with the highest macro F1 is selected, which avoids giving majority themes disproportionate credit.

**How confident are the predictions?** Logistic Regression and Random Forest expose probability estimates. LinearSVC is converted from decision margins to normalized confidence values. Confidence is not calibrated uncertainty.

## Limitations

- Synthetic data is not a substitute for real, representative customer feedback.
- Predicted themes inherit label noise and domain gaps.
- Offline recommendations are template-driven and need product-owner validation.
- Gemini summaries can still make mistakes even with grounding constraints.
- The dataset should be expanded and retrained if new products or themes are introduced.
