"""Backend ML inference and SHAP explanation service."""
from pathlib import Path
import sys
from typing import Any, Dict, Optional

import joblib
import numpy as np

from app.core.config import PROJECT_ROOT, settings

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from ml.evaluation.explainer import (
    build_teacher_summary_and_recommendations,
    compute_shap_explanation,
)
from ml.training.train_models import train_and_select_model


class MLPredictorService:
    """Thread-safe lazy loader for the active calibrated ML bundle."""

    def __init__(self) -> None:
        self._bundle: Optional[Dict[str, Any]] = None
        self._bundle_mtime: float = 0.0

    @property
    def bundle_path(self) -> Path:
        return Path(settings.ML_MODEL_DIR) / "active_model_bundle.joblib"

    def ensure_loaded(self, force_reload: bool = False) -> Dict[str, Any]:
        path = self.bundle_path
        if not path.exists():
            train_and_select_model(output_dir=path.parent)

        mtime = path.stat().st_mtime
        if force_reload or self._bundle is None or mtime != self._bundle_mtime:
            self._bundle = joblib.load(path)
            self._bundle_mtime = mtime
        return self._bundle

    def predict_student_risk(
        self,
        features: Dict[str, Optional[float]],
        high_risk_threshold: Optional[float] = None,
        medium_risk_threshold: Optional[float] = None,
    ) -> Dict[str, Any]:
        """Run calibrated risk classification + SHAP explanations for one student."""
        bundle = self.ensure_loaded()
        preprocessor = bundle["preprocessor"]
        calibrated_model = bundle["calibrated_model"]
        base_estimator = bundle["base_estimator"]
        algorithm_name = bundle["algorithm_name"]
        feature_names = bundle["feature_names"]
        background = bundle["background_sample"]
        is_synthetic = bool(bundle.get("is_synthetic_demo", True))

        hi_thresh = (
            high_risk_threshold
            if high_risk_threshold is not None
            else float(bundle.get("high_risk_threshold", settings.ML_HIGH_RISK_THRESHOLD))
        )
        med_thresh = (
            medium_risk_threshold
            if medium_risk_threshold is not None
            else float(bundle.get("medium_risk_threshold", settings.ML_MEDIUM_RISK_THRESHOLD))
        )

        x_arr, feat_values = preprocessor.transform_single(features)
        probs = calibrated_model.predict_proba(x_arr)[0]
        p_low, p_med, p_high = float(probs[0]), float(probs[1]), float(probs[2])

        # Elevated academic risk probability combines High Risk + 0.5 * Medium Risk for continuous thresholding,
        # while direct p_high triggers HIGH when crossing high_risk_threshold.
        elevated_risk_score = round(p_high + 0.45 * p_med, 4)

        if p_high >= hi_thresh or elevated_risk_score >= (hi_thresh + 0.12):
            risk_category = "HIGH"
            confidence = p_high
        elif (p_high + p_med) >= med_thresh:
            risk_category = "MEDIUM"
            confidence = max(p_med, p_high + p_med * 0.5)
        else:
            risk_category = "LOW"
            confidence = p_low

        explanations = compute_shap_explanation(
            base_estimator=base_estimator,
            algorithm_name=algorithm_name,
            x_instance=x_arr,
            background_sample=background,
            feature_names=feature_names,
            feature_values_dict=feat_values,
        )

        summary, recommendations = build_teacher_summary_and_recommendations(
            risk_category=risk_category,
            explanations=explanations,
            feature_values=feat_values,
            is_synthetic_demo=is_synthetic,
        )

        return {
            "version_tag": bundle["version_tag"],
            "algorithm_name": algorithm_name,
            "is_synthetic_demo": is_synthetic,
            "risk_category": risk_category,
            "risk_probability": round(p_high, 4),
            "calibrated_confidence": round(min(max(confidence, 0.0), 1.0), 4),
            "probabilities": {
                "LOW": round(p_low, 4),
                "MEDIUM": round(p_med, 4),
                "HIGH": round(p_high, 4),
            },
            "engineered_features": feat_values,
            "explanations": explanations,
            "summary_explanation": summary,
            "recommended_actions": recommendations,
        }


ml_predictor = MLPredictorService()
