"""Service layer for generating, persisting, and serializing AI predictions."""
from datetime import datetime, timezone
from typing import Dict, List, Optional

from sqlalchemy.orm import Session, joinedload

from app.core.config import settings
from app.ml.predictor import ml_predictor
from app.models.entities import (
    AcademicRecord,
    ModelVersion,
    Notification,
    Prediction,
    PredictionExplanation,
    Student,
    SystemSetting,
    User,
)


def get_active_thresholds(db: Session) -> tuple[float, float]:
    """Read configurable risk thresholds from SystemSetting or fallback to config."""
    rows = db.query(SystemSetting).filter(
        SystemSetting.setting_key.in_(["high_risk_threshold", "medium_risk_threshold"])
    ).all()
    mapping = {r.setting_key: float(r.setting_value) for r in rows}
    return (
        mapping.get("high_risk_threshold", settings.ML_HIGH_RISK_THRESHOLD),
        mapping.get("medium_risk_threshold", settings.ML_MEDIUM_RISK_THRESHOLD),
    )


def ensure_model_version_in_db(db: Session) -> ModelVersion:
    """Ensure the currently loaded ML bundle is registered in the model_versions table."""
    bundle = ml_predictor.ensure_loaded()
    vtag = bundle["version_tag"]
    mv = db.query(ModelVersion).filter(ModelVersion.version_tag == vtag).first()
    if mv:
        return mv

    db.query(ModelVersion).update({ModelVersion.is_active: False})
    tm = bundle["test_metrics"]
    mv = ModelVersion(
        version_tag=vtag,
        algorithm_name=bundle["algorithm_name"],
        is_active=True,
        is_synthetic_demo=bool(bundle.get("is_synthetic_demo", True)),
        dataset_label=bundle.get("dataset_label", "Synthetic Demonstration Dataset"),
        training_samples=int(bundle.get("training_samples", 1200)),
        accuracy=float(tm["accuracy"]),
        precision_macro=float(tm["precision_macro"]),
        recall_macro=float(tm["recall_macro"]),
        recall_high_risk=float(tm["recall_high_risk"]),
        f1_macro=float(tm["f1_macro"]),
        f1_high_risk=float(tm["f1_high_risk"]),
        roc_auc_ovr=float(tm["roc_auc_ovr"]),
        confusion_matrix_json=tm["confusion_matrix"],
        all_models_comparison_json=bundle.get("all_models_comparison", []),
        high_risk_threshold=float(bundle.get("high_risk_threshold", settings.ML_HIGH_RISK_THRESHOLD)),
        medium_risk_threshold=float(bundle.get("medium_risk_threshold", settings.ML_MEDIUM_RISK_THRESHOLD)),
        artifact_path=str(ml_predictor.bundle_path),
    )
    db.add(mv)
    db.flush()
    return mv


def generate_and_save_student_prediction(
    db: Session,
    student: Student,
    academic_record: Optional[AcademicRecord] = None,
    notify_on_high_risk: bool = True,
) -> Prediction:
    """Execute ML inference + SHAP explanation for a student and persist to DB."""
    if academic_record is None:
        academic_record = (
            db.query(AcademicRecord)
            .filter(AcademicRecord.student_id == student.id, AcademicRecord.is_current == True)
            .order_by(AcademicRecord.id.desc())
            .first()
        )
    if academic_record is None:
        raise ValueError(f"No current academic record found for student {student.student_code}")

    hi_thresh, med_thresh = get_active_thresholds(db)
    mv = ensure_model_version_in_db(db)

    result = ml_predictor.predict_student_risk(
        features={
            "attendance_percentage": academic_record.attendance_percentage,
            "quiz_average": academic_record.quiz_average,
            "assignment_average": academic_record.assignment_average,
            "midterm_marks": academic_record.midterm_marks,
            "previous_semester_gpa": academic_record.previous_semester_gpa,
            "participation_score": academic_record.participation_score,
        },
        high_risk_threshold=hi_thresh,
        medium_risk_threshold=med_thresh,
    )

    # Mark previous predictions for this student as historical
    db.query(Prediction).filter(
        Prediction.student_id == student.id,
        Prediction.is_latest == True,
    ).update({Prediction.is_latest: False})

    pred = Prediction(
        student_id=student.id,
        academic_record_id=academic_record.id,
        model_version_id=mv.id,
        risk_category=result["risk_category"],
        risk_probability=result["risk_probability"],
        calibrated_confidence=result["calibrated_confidence"],
        probabilities_json=result["probabilities"],
        summary_explanation=result["summary_explanation"],
        recommended_actions_json=result["recommended_actions"],
        is_latest=True,
        predicted_at=datetime.now(timezone.utc),
    )
    db.add(pred)
    db.flush()

    for exp in result["explanations"]:
        db.add(
            PredictionExplanation(
                prediction_id=pred.id,
                feature_name=exp["feature_name"],
                feature_label=exp["feature_label"],
                feature_value=exp["feature_value"],
                shap_value=exp["shap_value"],
                direction=exp["direction"],
                relative_importance_pct=exp["relative_importance_pct"],
                human_explanation=exp["human_explanation"],
            )
        )

    if notify_on_high_risk and pred.risk_category == "HIGH":
        target_user_ids: List[int] = []
        if student.advisor_teacher and student.advisor_teacher.user_id:
            target_user_ids.append(student.advisor_teacher.user_id)
        admin_users = db.query(User.id).filter(User.role == "ADMIN", User.is_active == True).all()
        for (uid,) in admin_users:
            if uid not in target_user_ids:
                target_user_ids.append(uid)

        for uid in target_user_ids:
            db.add(
                Notification(
                    user_id=uid,
                    title=f"High Risk Alert: {student.full_name}",
                    message=(
                        f"{student.full_name} ({student.student_code}) was flagged as HIGH academic risk "
                        f"({pred.calibrated_confidence * 100:.0f}% confidence) for teacher review."
                    ),
                    category="RISK_ALERT",
                    link_url=f"/predictions/{pred.id}",
                )
            )

    db.flush()
    return pred


def serialize_prediction(pred: Prediction) -> Dict:
    """Convert Prediction ORM object (with eager relations) to API dictionary."""
    student = pred.student
    rec = pred.academic_record
    mv = pred.model_version
    avg_marks = None
    if rec:
        avg_marks = round((rec.quiz_average + rec.assignment_average + rec.midterm_marks) / 3.0, 2)

    return {
        "id": pred.id,
        "student_id": pred.student_id,
        "student_code": student.student_code if student else None,
        "student_name": student.full_name if student else None,
        "department_name": student.department.name if (student and student.department) else None,
        "semester": student.current_semester if student else None,
        "attendance_percentage": round(rec.attendance_percentage, 2) if rec else None,
        "average_marks": avg_marks,
        "previous_semester_gpa": round(rec.previous_semester_gpa, 2) if rec else None,
        "risk_category": pred.risk_category,
        "risk_probability": pred.risk_probability,
        "calibrated_confidence": pred.calibrated_confidence,
        "probabilities": pred.probabilities_json,
        "summary_explanation": pred.summary_explanation,
        "recommended_actions": pred.recommended_actions_json or [],
        "model_version": mv.version_tag if mv else "unknown",
        "algorithm_name": mv.algorithm_name if mv else "unknown",
        "is_synthetic_demo": mv.is_synthetic_demo if mv else True,
        "reviewed_by_name": (
            pred.reviewed_by_teacher.user.full_name
            if (pred.reviewed_by_teacher and pred.reviewed_by_teacher.user)
            else None
        ),
        "reviewed_at": pred.reviewed_at,
        "review_notes": pred.review_notes,
        "predicted_at": pred.predicted_at,
        "explanations": [
            {
                "feature_name": e.feature_name,
                "feature_label": e.feature_label,
                "feature_value": e.feature_value,
                "shap_value": e.shap_value,
                "direction": e.direction,
                "relative_importance_pct": e.relative_importance_pct,
                "human_explanation": e.human_explanation,
            }
            for e in sorted(pred.explanations, key=lambda x: abs(x.shap_value), reverse=True)
        ],
    }
