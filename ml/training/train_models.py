"""Model training, probability calibration, validation-based selection, and artifact export."""
from datetime import datetime, timezone
import json
from pathlib import Path
from typing import Any, Dict, Tuple

import joblib
import numpy as np
import pandas as pd
from sklearn.calibration import CalibratedClassifierCV
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.utils.class_weight import compute_sample_weight
from xgboost import XGBClassifier

from ml.datasets.generate_synthetic_data import generate_synthetic_dataset
from ml.preprocessing.pipeline import (
    AcademicFeaturePreprocessor,
    MODEL_FEATURE_COLUMNS,
    RISK_LABEL_TO_INT,
)


def _evaluate_model(
    model: Any,
    x_eval: np.ndarray,
    y_eval: np.ndarray,
) -> Dict[str, Any]:
    """Compute comprehensive multi-class and High-Risk-focused evaluation metrics."""
    y_pred = model.predict(x_eval)
    y_prob = model.predict_proba(x_eval)

    acc = float(accuracy_score(y_eval, y_pred))
    prec_macro = float(precision_score(y_eval, y_pred, average="macro", zero_division=0))
    rec_macro = float(recall_score(y_eval, y_pred, average="macro", zero_division=0))
    f1_macro = float(f1_score(y_eval, y_pred, average="macro", zero_division=0))

    rec_per_class = recall_score(y_eval, y_pred, labels=[0, 1, 2], average=None, zero_division=0)
    f1_per_class = f1_score(y_eval, y_pred, labels=[0, 1, 2], average=None, zero_division=0)

    recall_high_risk = float(rec_per_class[2])
    f1_high_risk = float(f1_per_class[2])

    try:
        roc_auc = float(roc_auc_score(y_eval, y_prob, multi_class="ovr", average="macro"))
    except ValueError:
        roc_auc = 0.0

    cm = confusion_matrix(y_eval, y_pred, labels=[0, 1, 2]).tolist()

    # Selection score prioritizes High-Risk Recall so at-risk students are not missed
    selection_score = 0.55 * recall_high_risk + 0.30 * f1_macro + 0.15 * roc_auc

    return {
        "accuracy": round(acc, 4),
        "precision_macro": round(prec_macro, 4),
        "recall_macro": round(rec_macro, 4),
        "recall_high_risk": round(recall_high_risk, 4),
        "f1_macro": round(f1_macro, 4),
        "f1_high_risk": round(f1_high_risk, 4),
        "roc_auc_ovr": round(roc_auc, 4),
        "selection_score": round(selection_score, 4),
        "confusion_matrix": cm,
    }


def train_and_select_model(
    dataset_path: Path | None = None,
    output_dir: Path | None = None,
    is_synthetic_demo: bool = True,
    dataset_label: str = "Synthetic Academic Early-Warning Dataset (Demo Only)",
    high_risk_threshold: float = 0.55,
    medium_risk_threshold: float = 0.30,
    random_state: int = 42,
) -> Dict[str, Any]:
    """Train Logistic Regression, Random Forest, and XGBoost; calibrate and select best model."""
    root_ml = Path(__file__).resolve().parents[1]
    if dataset_path is None:
        dataset_path = root_ml / "datasets" / "synthetic_student_performance.csv"
    if output_dir is None:
        output_dir = root_ml / "saved_models"
    output_dir.mkdir(parents=True, exist_ok=True)

    if not dataset_path.exists():
        generate_synthetic_dataset(output_path=dataset_path)

    df = pd.read_csv(dataset_path)
    df = df.dropna(subset=["risk_label"]).copy()
    df["risk_label"] = df["risk_label"].astype(str).str.upper().str.strip()
    df = df[df["risk_label"].isin(RISK_LABEL_TO_INT.keys())].copy()

    y = df["risk_label"].map(RISK_LABEL_TO_INT).to_numpy(dtype=int)

    # Stratified split: 64% train, 16% validation, 20% holdout test
    df_train_val, df_test, y_train_val, y_test = train_test_split(
        df, y, test_size=0.20, stratify=y, random_state=random_state
    )
    df_train, df_val, y_train, y_val = train_test_split(
        df_train_val, y_train_val, test_size=0.20, stratify=y_train_val, random_state=random_state
    )

    preprocessor = AcademicFeaturePreprocessor()
    x_train = preprocessor.fit_transform(df_train)
    x_val = preprocessor.transform(df_val)
    x_test = preprocessor.transform(df_test)

    sample_weights_train = compute_sample_weight(class_weight="balanced", y=y_train)

    candidates: Dict[str, Tuple[Any, bool]] = {
        "Logistic Regression": (
            Pipeline(
                [
                    ("scaler", StandardScaler()),
                    (
                        "clf",
                        LogisticRegression(
                            max_iter=1000,
                            class_weight="balanced",
                            random_state=random_state,
                        ),
                    ),
                ]
            ),
            False,
        ),
        "Random Forest": (
            RandomForestClassifier(
                n_estimators=220,
                max_depth=9,
                min_samples_leaf=4,
                class_weight="balanced_subsample",
                random_state=random_state,
                n_jobs=-1,
            ),
            False,
        ),
        "XGBoost": (
            XGBClassifier(
                n_estimators=200,
                max_depth=4,
                learning_rate=0.06,
                subsample=0.85,
                colsample_bytree=0.85,
                objective="multi:softprob",
                num_class=3,
                eval_metric="mlogloss",
                random_state=random_state,
                n_jobs=1,
            ),
            True,
        ),
    }

    trained_artifacts: Dict[str, Dict[str, Any]] = {}
    comparison_list = []

    for name, (base_est, uses_sample_weight) in candidates.items():
        if uses_sample_weight:
            base_est.fit(x_train, y_train, sample_weight=sample_weights_train)
        else:
            base_est.fit(x_train, y_train)

        # Calibrate predicted probabilities using isotonic/sigmoid CV on training data
        calibrated = CalibratedClassifierCV(base_est, method="sigmoid", cv=3)
        if uses_sample_weight:
            calibrated.fit(x_train, y_train, sample_weight=sample_weights_train)
        else:
            calibrated.fit(x_train, y_train)

        val_metrics = _evaluate_model(calibrated, x_val, y_val)
        test_metrics = _evaluate_model(calibrated, x_test, y_test)

        trained_artifacts[name] = {
            "base_estimator": base_est,
            "calibrated_model": calibrated,
            "val_metrics": val_metrics,
            "test_metrics": test_metrics,
        }
        comparison_list.append(
            {
                "algorithm_name": name,
                "validation": val_metrics,
                "test": test_metrics,
            }
        )

    # Select winning model strictly using validation selection_score (High-Risk Recall prioritized)
    best_name = max(
        trained_artifacts.keys(),
        key=lambda m: trained_artifacts[m]["val_metrics"]["selection_score"],
    )
    best = trained_artifacts[best_name]
    version_tag = f"v{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S')}"

    bundle = {
        "version_tag": version_tag,
        "algorithm_name": best_name,
        "is_synthetic_demo": is_synthetic_demo,
        "dataset_label": dataset_label,
        "training_samples": int(len(df_train_val)),
        "feature_names": MODEL_FEATURE_COLUMNS,
        "preprocessor": preprocessor,
        "base_estimator": best["base_estimator"],
        "calibrated_model": best["calibrated_model"],
        "background_sample": x_train[:120],
        "high_risk_threshold": high_risk_threshold,
        "medium_risk_threshold": medium_risk_threshold,
        "test_metrics": best["test_metrics"],
        "val_metrics": best["val_metrics"],
        "all_models_comparison": comparison_list,
        "trained_at": datetime.now(timezone.utc).isoformat(),
    }

    bundle_path = output_dir / "active_model_bundle.joblib"
    joblib.dump(bundle, bundle_path)

    metrics_summary = {
        "version_tag": version_tag,
        "algorithm_name": best_name,
        "is_synthetic_demo": is_synthetic_demo,
        "dataset_label": dataset_label,
        "training_samples": int(len(df_train_val)),
        "high_risk_threshold": high_risk_threshold,
        "medium_risk_threshold": medium_risk_threshold,
        "validation_metrics": best["val_metrics"],
        "test_metrics": best["test_metrics"],
        "all_models_comparison": comparison_list,
        "trained_at": bundle["trained_at"],
    }
    with open(output_dir / "model_metrics.json", "w", encoding="utf-8") as f:
        json.dump(metrics_summary, f, indent=2)

    if best_name == "Random Forest":
        from ml.training.export_lightweight_bundle import export_bundle_to_lightweight_json

        export_bundle_to_lightweight_json(bundle_path, output_dir / "lightweight_model.json.gz")

    return {
        "bundle_path": str(bundle_path),
        **metrics_summary,
    }


if __name__ == "__main__":
    result = train_and_select_model()
    print(f"Selected best model: {result['algorithm_name']} ({result['version_tag']})")
    print("Test metrics:", json.dumps(result["test_metrics"], indent=2))
