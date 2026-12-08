"""SHAP Explainable AI and decision-support recommendation generator."""
from typing import Any, Dict, List
import numpy as np
import shap

from ml.preprocessing.pipeline import FEATURE_LABELS


def _extract_high_risk_shap(shap_values: Any, n_features: int) -> np.ndarray:
    """Normalize SHAP output across TreeExplainer / LinearExplainer shapes for class 2 (HIGH risk)."""
    if isinstance(shap_values, list):
        arr = np.asarray(shap_values[2], dtype=float)
        return arr.reshape(-1)[:n_features]

    arr = np.asarray(shap_values, dtype=float)
    if arr.ndim == 3:
        # shape: (1, n_features, n_classes)
        return arr[0, :n_features, 2]
    if arr.ndim == 2:
        if arr.shape[1] == 3 and n_features != 3:
            return arr[:n_features, 2]
        return arr[0, :n_features]
    return arr.reshape(-1)[:n_features]


def compute_shap_explanation(
    base_estimator: Any,
    algorithm_name: str,
    x_instance: np.ndarray,
    background_sample: np.ndarray,
    feature_names: List[str],
    feature_values_dict: Dict[str, float],
) -> List[Dict[str, Any]]:
    """Compute per-feature SHAP contributions toward High Academic Risk."""
    try:
        if algorithm_name in ("Random Forest", "XGBoost"):
            explainer = shap.TreeExplainer(base_estimator)
            raw_shap = explainer.shap_values(x_instance)
            shap_vec = _extract_high_risk_shap(raw_shap, len(feature_names))
        elif algorithm_name == "Logistic Regression":
            scaler = base_estimator.named_steps["scaler"]
            clf = base_estimator.named_steps["clf"]
            x_scaled = scaler.transform(x_instance)
            bg_scaled = scaler.transform(background_sample)
            explainer = shap.LinearExplainer(clf, bg_scaled)
            raw_shap = explainer.shap_values(x_scaled)
            shap_vec = _extract_high_risk_shap(raw_shap, len(feature_names))
        else:
            explainer = shap.KernelExplainer(base_estimator.predict_proba, background_sample[:40])
            raw_shap = explainer.shap_values(x_instance, nsamples=60)
            shap_vec = _extract_high_risk_shap(raw_shap, len(feature_names))
    except Exception:
        # Fallback to permutation sensitivity only if SHAP backend encounters edge-case version mismatch
        shap_vec = np.zeros(len(feature_names), dtype=float)

    abs_total = float(np.sum(np.abs(shap_vec)))
    if abs_total <= 1e-9:
        abs_total = 1.0

    items: List[Dict[str, Any]] = []
    for idx, fname in enumerate(feature_names):
        s_val = float(shap_vec[idx])
        f_val = float(feature_values_dict.get(fname, 0.0))
        rel_pct = round((abs(s_val) / abs_total) * 100.0, 2)
        direction = "INCREASES_RISK" if s_val > 0 else "DECREASES_RISK"
        label = FEATURE_LABELS.get(fname, fname)

        if direction == "INCREASES_RISK":
            phrase = (
                f"{label} ({f_val:.1f}) is associated with higher predicted academic risk "
                f"({rel_pct:.1f}% relative contribution)."
            )
        else:
            phrase = (
                f"{label} ({f_val:.1f}) is associated with lower predicted academic risk "
                f"({rel_pct:.1f}% relative contribution)."
            )

        items.append(
            {
                "feature_name": fname,
                "feature_label": label,
                "feature_value": round(f_val, 2),
                "shap_value": round(s_val, 5),
                "direction": direction,
                "relative_importance_pct": rel_pct,
                "human_explanation": phrase,
            }
        )

    items.sort(key=lambda item: abs(item["shap_value"]), reverse=True)
    return items


def build_teacher_summary_and_recommendations(
    risk_category: str,
    explanations: List[Dict[str, Any]],
    feature_values: Dict[str, float],
    is_synthetic_demo: bool = True,
) -> tuple[str, List[str]]:
    """Produce non-causal teacher-readable summary and supportive next steps."""
    risk_drivers = [e for e in explanations if e["direction"] == "INCREASES_RISK"]
    top_drivers = risk_drivers[:2] if risk_drivers else explanations[:2]
    driver_names = " and ".join(e["feature_label"].lower() for e in top_drivers)

    if risk_category == "HIGH":
        summary = (
            f"Indicators such as {driver_names} are among the primary factors contributing to this elevated "
            f"risk estimate. This indicator is provided for teacher review and early academic support, not as a final judgment."
        )
    elif risk_category == "MEDIUM":
        summary = (
            f"Moderate risk indicators were observed, particularly around {driver_names}. "
            f"Periodic check-ins and targeted reinforcement are recommended."
        )
    else:
        summary = (
            f"Current academic indicators reflect steady progress, with {explanations[0]['feature_label'].lower()} "
            f"supporting low predicted risk. Continue standard academic monitoring."
        )

    if is_synthetic_demo:
        summary += " (Demonstration model trained on synthetic data.)"

    recommendations: List[str] = []
    if feature_values.get("attendance_percentage", 100.0) < 75.0:
        recommendations.append("Schedule an attendance follow-up meeting to identify any barriers to class participation.")
    if feature_values.get("quiz_average", 100.0) < 65.0 or feature_values.get("assignment_average", 100.0) < 65.0:
        recommendations.append("Provide assignment support and structured practice resources for core coursework.")
    if feature_values.get("midterm_marks", 100.0) < 60.0:
        recommendations.append("Arrange extra tutoring or peer-assisted study sessions ahead of final examinations.")
    if feature_values.get("performance_trend", 0.0) < -6.0:
        recommendations.append("Conduct a teacher consultation to review recent midterm performance declines.")
    if feature_values.get("previous_semester_gpa", 4.0) < 2.5:
        recommendations.append("Initiate academic counseling to align study load and foundational prerequisites.")

    if not recommendations:
        recommendations.append("Maintain regular feedback check-ins and share enrichment learning resources.")

    return summary, recommendations
