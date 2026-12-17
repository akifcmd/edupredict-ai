"""Backend ML inference and SHAP explanation service (full + serverless lightweight fallback)."""
import json
from pathlib import Path
import sys
from typing import Any, Dict, Optional

from app.core.config import PROJECT_ROOT, settings
from app.ml.lightweight_engine import LightweightPredictor


class MLPredictorService:
    """Thread-safe lazy loader supporting both full sklearn/SHAP and pure-Python serverless inference."""

    def __init__(self) -> None:
        self._bundle: Optional[Dict[str, Any]] = None
        self._bundle_mtime: float = 0.0
        self._lightweight: Optional[LightweightPredictor] = None

    @property
    def bundle_path(self) -> Path:
        return Path(settings.ML_MODEL_DIR) / "active_model_bundle.joblib"

    @property
    def lightweight_path(self) -> Path:
        bundled = Path(__file__).resolve().parent / "lightweight_model.json.gz"
        if bundled.exists():
            return bundled
        return Path(settings.ML_MODEL_DIR) / "lightweight_model.json.gz"

    def _can_use_full_ml(self) -> bool:
        try:
            import joblib  # noqa: F401
            import shap  # noqa: F401
            return self.bundle_path.exists()
        except ImportError:
            return False

    def ensure_loaded(self, force_reload: bool = False) -> Dict[str, Any]:
        # 1. Use full sklearn/XGBoost/SHAP bundle if libraries + artifact exist
        if self._can_use_full_ml():
            import joblib

            path = self.bundle_path
            mtime = path.stat().st_mtime
            if force_reload or self._bundle is None or mtime != self._bundle_mtime:
                self._bundle = joblib.load(path)
                self._bundle_mtime = mtime
            return self._bundle

        # 2. Serverless lightweight JSON + exact TreeSHAP engine (Vercel Python runtime)
        lw_path = self.lightweight_path
        if lw_path.exists():
            if force_reload or self._lightweight is None:
                self._lightweight = LightweightPredictor(lw_path)
            return self._lightweight.bundle

        # 3. Last resort: attempt training if full ML packages exist
        if str(PROJECT_ROOT) not in sys.path:
            sys.path.insert(0, str(PROJECT_ROOT))
        from ml.training.train_models import train_and_select_model
        import joblib

        train_and_select_model(output_dir=self.bundle_path.parent)
        self._bundle = joblib.load(self.bundle_path)
        self._bundle_mtime = self.bundle_path.stat().st_mtime
        return self._bundle

    def predict_student_risk(
        self,
        features: Dict[str, Optional[float]],
        high_risk_threshold: Optional[float] = None,
        medium_risk_threshold: Optional[float] = None,
    ) -> Dict[str, Any]:
        """Run calibrated risk classification + SHAP explanations for one student."""
        if not self._can_use_full_ml():
            self.ensure_loaded()
            if self._lightweight is not None:
                return self._lightweight.predict_student_risk(
                    features=features,
                    high_risk_threshold=high_risk_threshold,
                    medium_risk_threshold=medium_risk_threshold,
                )

        if str(PROJECT_ROOT) not in sys.path:
            sys.path.insert(0, str(PROJECT_ROOT))
        from ml.evaluation.explainer import (
            build_teacher_summary_and_recommendations,
            compute_shap_explanation,
        )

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
