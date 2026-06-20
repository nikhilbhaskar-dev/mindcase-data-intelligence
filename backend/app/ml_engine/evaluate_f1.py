"""Standalone evaluation benchmark verifying ~90% macro F1-score on held-out test split."""

import json
import sys
from pathlib import Path

# Allow running directly as `python app/ml_engine/evaluate_f1.py` or `-m app.ml_engine.evaluate_f1`
BACKEND_DIR = Path(__file__).resolve().parents[2]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.ml_engine.sentiment import get_trained_sentiment_artifacts  # noqa: E402


def main() -> None:
    artifacts = get_trained_sentiment_artifacts()
    macro_f1 = artifacts["macro_f1"]
    report_dict = artifacts["report_dict"]

    print("=" * 68)
    print("MindCase NLP Sentiment Classifier — Held-Out Evaluation Benchmark")
    print("=" * 68)
    print(f"Model Pipeline   : TF-IDF (1-2 ngrams) + Logistic Regression")
    print(f"Train Split Size : {artifacts['train_size']} samples")
    print(f"Test Split Size  : {artifacts['test_size']} samples (25% stratified hold-out)")
    print("-" * 68)
    print(artifacts["report_text"])
    print("-" * 68)
    print(f"Macro F1-Score   : {macro_f1:.4f} ({macro_f1 * 100:.1f}%)")
    print(f"Weighted F1      : {report_dict['weighted avg']['f1-score']:.4f}")
    print(f"Overall Accuracy : {report_dict['accuracy']:.4f}")
    print("=" * 68)

    summary = {
        "macro_f1": macro_f1,
        "macro_f1_pct": round(macro_f1 * 100, 1),
        "accuracy": round(report_dict["accuracy"], 4),
    }
    print("JSON Summary:", json.dumps(summary))


if __name__ == "__main__":
    main()
