"""Reproduce the grouped logistic-regression experiment described in the report.

Run from the project root with:
    python tools/evaluate_phiusiil_logistic_regression.py
Requires:
    pip install -e ".[analysis]"
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import pandas as pd
import sklearn
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import GroupShuffleSplit
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler


ROOT = Path(__file__).resolve().parents[1]
DATA_PATH = ROOT / "data" / "uci_phiusiil_phishing_url.csv"
OUTPUT_PATH = ROOT / "reports" / "model-evaluation" / "phiusiil_logistic_regression.json"
FEATURES = (
    "URLLength",
    "DomainLength",
    "NoOfSubDomain",
    "IsDomainIP",
    "HasObfuscation",
    "IsHTTPS",
)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def evaluate(data_path: Path) -> dict[str, object]:
    frame = pd.read_csv(data_path, low_memory=False)
    required_columns = {*FEATURES, "Domain", "label"}
    missing_columns = required_columns.difference(frame.columns)
    if missing_columns:
        raise ValueError(f"Dataset is missing required columns: {sorted(missing_columns)}")
    if frame.empty:
        raise ValueError("Dataset is empty.")
    if frame["Domain"].isna().any():
        raise ValueError("Domain groups must not contain missing values.")
    if frame[list(FEATURES)].isna().any().any():
        raise ValueError("Model features must not contain missing values.")
    if set(frame["label"].unique()) != {0, 1}:
        raise ValueError("Expected the PhiUSIIL label values 0 and 1.")

    # In PhiUSIIL, label 0 means phishing and label 1 means legitimate.
    target = (frame["label"] == 0).astype("int8")
    splitter = GroupShuffleSplit(n_splits=1, test_size=0.25, random_state=42)
    train_indices, test_indices = next(
        splitter.split(frame[list(FEATURES)], target, groups=frame["Domain"])
    )
    train_groups = set(frame.iloc[train_indices]["Domain"])
    test_groups = set(frame.iloc[test_indices]["Domain"])
    overlap_count = len(train_groups.intersection(test_groups))
    if overlap_count:
        raise RuntimeError(f"Grouped split leaked {overlap_count} domains across partitions.")

    model = make_pipeline(
        StandardScaler(),
        LogisticRegression(
            C=1.0,
            class_weight=None,
            fit_intercept=True,
            max_iter=1000,
            random_state=42,
            solver="lbfgs",
            tol=1e-4,
        ),
    )
    X_train = frame.iloc[train_indices][list(FEATURES)]
    X_test = frame.iloc[test_indices][list(FEATURES)]
    y_train = target.iloc[train_indices]
    y_test = target.iloc[test_indices]
    model.fit(X_train, y_train)

    predictions = model.predict(X_test)
    phishing_probabilities = model.predict_proba(X_test)[:, 1]
    # Explicit order: phishing (positive), then legitimate.
    matrix = confusion_matrix(y_test, predictions, labels=[1, 0])
    true_positive, false_negative = (int(value) for value in matrix[0])
    false_positive, true_negative = (int(value) for value in matrix[1])

    return {
        "dataset": data_path.name,
        "dataset_sha256": sha256_file(data_path),
        "rows": int(len(frame)),
        "feature_columns": list(FEATURES),
        "label_mapping": {"dataset_label_0": "phishing (1)", "dataset_label_1": "legitimate (0)"},
        "split": {
            "method": "GroupShuffleSplit",
            "test_size": 0.25,
            "random_state": 42,
            "group_column": "Domain",
            "train_rows": int(len(train_indices)),
            "test_rows": int(len(test_indices)),
            "train_domains": len(train_groups),
            "test_domains": len(test_groups),
            "domain_overlap": overlap_count,
            "test_support": {
                "phishing": int((y_test == 1).sum()),
                "legitimate": int((y_test == 0).sum()),
            },
        },
        "model": {
            "pipeline": ["StandardScaler", "LogisticRegression"],
            "C": 1.0,
            "class_weight": None,
            "fit_intercept": True,
            "max_iter": 1000,
            "penalty": "l2",
            "random_state": 42,
            "solver": "lbfgs",
            "tol": 1e-4,
        },
        "confusion_matrix": {
            "labels": ["phishing", "legitimate"],
            "rows_actual_columns_predicted": [
                [true_positive, false_negative],
                [false_positive, true_negative],
            ],
            "TP": true_positive,
            "FN": false_negative,
            "FP": false_positive,
            "TN": true_negative,
        },
        "metrics": {
            "phishing_precision": float(precision_score(y_test, predictions, pos_label=1)),
            "phishing_recall": float(recall_score(y_test, predictions, pos_label=1)),
            "phishing_f1": float(f1_score(y_test, predictions, pos_label=1)),
            "accuracy": float(accuracy_score(y_test, predictions)),
            "roc_auc": float(roc_auc_score(y_test, phishing_probabilities)),
        },
        "versions": {"pandas": pd.__version__, "scikit_learn": sklearn.__version__},
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Reproduce the grouped logistic-regression experiment on PhiUSIIL."
    )
    parser.add_argument(
        "--data",
        type=Path,
        default=DATA_PATH,
        help="Path to uci_phiusiil_phishing_url.csv (default: %(default)s)",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=OUTPUT_PATH,
        help="Path for the JSON result (default: %(default)s)",
    )
    args = parser.parse_args()
    if not args.data.is_file():
        raise FileNotFoundError(f"Dataset not found: {args.data}")

    result = evaluate(args.data)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))
    print(f"\nResult saved to: {args.output.resolve()}")


if __name__ == "__main__":
    main()
