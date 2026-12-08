"""AI Risk Prediction and SHAP Explanation endpoints."""
from datetime import datetime, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy.orm import Session, joinedload

from app.core.security import get_current_user, log_audit, rate_limit, require_roles
from app.database.session import get_db
from app.ml.predictor import ml_predictor
from app.models.entities import Department, Prediction, Student, Teacher, User
from app.schemas.schemas import ExplanationItemOut, PredictionGenerateRequest, PredictionOut, PredictionReviewRequest
from app.services.prediction_service import (
    generate_and_save_student_prediction,
    get_active_thresholds,
    serialize_prediction,
)

router = APIRouter(prefix="/api/predictions", tags=["AI Predictions"])


@router.get("", response_model=List[PredictionOut])
def list_predictions(
    risk_category: Optional[str] = Query(default=None),
    department_code: Optional[str] = Query(default=None),
    semester: Optional[int] = Query(default=None),
    reviewed: Optional[bool] = Query(default=None),
    latest_only: bool = Query(default=True),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    query = (
        db.query(Prediction)
        .join(Student)
        .options(
            joinedload(Prediction.student).joinedload(Student.department),
            joinedload(Prediction.academic_record),
            joinedload(Prediction.model_version),
            joinedload(Prediction.explanations),
            joinedload(Prediction.reviewed_by_teacher).joinedload(Teacher.user),
        )
        .filter(Student.is_active == True)
    )

    if current_user.role == "STUDENT":
        query = query.filter(Student.user_id == current_user.id)
    elif current_user.role == "TEACHER":
        teacher = db.query(Teacher).filter(Teacher.user_id == current_user.id).first()
        if teacher:
            query = query.filter(
                (Student.advisor_teacher_id == teacher.id) | (Student.department_id == teacher.department_id)
            )

    if latest_only:
        query = query.filter(Prediction.is_latest == True)
    if risk_category:
        query = query.filter(Prediction.risk_category == risk_category.upper())
    if department_code:
        query = query.join(Department, Student.department_id == Department.id).filter(Department.code == department_code)
    if semester is not None:
        query = query.filter(Student.current_semester == semester)
    if reviewed is True:
        query = query.filter(Prediction.reviewed_at.isnot(None))
    elif reviewed is False:
        query = query.filter(Prediction.reviewed_at.is_(None))

    preds = query.order_by(Prediction.risk_probability.desc(), Prediction.predicted_at.desc()).all()
    return [serialize_prediction(p) for p in preds]


@router.post(
    "/generate",
    response_model=PredictionOut,
    dependencies=[Depends(rate_limit("pred_generate", max_requests=40, window_seconds=60))],
)
def generate_prediction(
    payload: PredictionGenerateRequest,
    request: Request,
    current_user: User = Depends(require_roles("ADMIN", "TEACHER")),
    db: Session = Depends(get_db),
):
    """Generate a live calibrated prediction + SHAP explanation for a student or ad-hoc metrics."""
    if payload.student_id is not None:
        stu = (
            db.query(Student)
            .options(joinedload(Student.department), joinedload(Student.advisor_teacher))
            .filter(Student.id == payload.student_id)
            .first()
        )
        if not stu:
            raise HTTPException(status_code=404, detail="Student not found.")

        if current_user.role == "TEACHER":
            teacher = db.query(Teacher).filter(Teacher.user_id == current_user.id).first()
            if teacher and stu.advisor_teacher_id != teacher.id and stu.department_id != teacher.department_id:
                raise HTTPException(status_code=403, detail="Not authorized for this student.")

        pred = generate_and_save_student_prediction(db, student=stu)
        log_audit(
            db,
            action="PREDICTION_GENERATE",
            resource_type="PREDICTION",
            user_id=current_user.id,
            resource_id=pred.id,
            details={"student_id": stu.id, "risk_category": pred.risk_category},
            request=request,
        )
        db.commit()
        pred_full = (
            db.query(Prediction)
            .options(
                joinedload(Prediction.student).joinedload(Student.department),
                joinedload(Prediction.academic_record),
                joinedload(Prediction.model_version),
                joinedload(Prediction.explanations),
                joinedload(Prediction.reviewed_by_teacher).joinedload(Teacher.user),
            )
            .filter(Prediction.id == pred.id)
            .first()
        )
        return serialize_prediction(pred_full)

    # Ad-hoc what-if prediction without saving to a student record
    required = [
        payload.attendance_percentage,
        payload.quiz_average,
        payload.assignment_average,
        payload.midterm_marks,
        payload.previous_semester_gpa,
    ]
    if any(v is None for v in required):
        raise HTTPException(
            status_code=400,
            detail="Provide either student_id or all required academic feature fields.",
        )

    hi_thresh, med_thresh = get_active_thresholds(db)
    res = ml_predictor.predict_student_risk(
        features={
            "attendance_percentage": payload.attendance_percentage,
            "quiz_average": payload.quiz_average,
            "assignment_average": payload.assignment_average,
            "midterm_marks": payload.midterm_marks,
            "previous_semester_gpa": payload.previous_semester_gpa,
            "participation_score": payload.participation_score or 75.0,
        },
        high_risk_threshold=hi_thresh,
        medium_risk_threshold=med_thresh,
    )
    return PredictionOut(
        risk_category=res["risk_category"],
        risk_probability=res["risk_probability"],
        calibrated_confidence=res["calibrated_confidence"],
        probabilities=res["probabilities"],
        summary_explanation=res["summary_explanation"],
        recommended_actions=res["recommended_actions"],
        model_version=res["version_tag"],
        algorithm_name=res["algorithm_name"],
        is_synthetic_demo=res["is_synthetic_demo"],
        predicted_at=datetime.now(timezone.utc),
        explanations=[ExplanationItemOut(**e) for e in res["explanations"]],
    )


@router.post(
    "/batch",
    dependencies=[Depends(rate_limit("pred_batch", max_requests=10, window_seconds=60))],
)
def batch_generate_predictions(
    request: Request,
    current_user: User = Depends(require_roles("ADMIN", "TEACHER")),
    db: Session = Depends(get_db),
):
    """Run fresh calibrated predictions across all active authorized students."""
    query = db.query(Student).filter(Student.is_active == True)
    if current_user.role == "TEACHER":
        teacher = db.query(Teacher).filter(Teacher.user_id == current_user.id).first()
        if teacher:
            query = query.filter(
                (Student.advisor_teacher_id == teacher.id) | (Student.department_id == teacher.department_id)
            )
    students = query.all()
    counts = {"LOW": 0, "MEDIUM": 0, "HIGH": 0}
    for stu in students:
        pred = generate_and_save_student_prediction(db, student=stu, notify_on_high_risk=False)
        counts[pred.risk_category] = counts.get(pred.risk_category, 0) + 1

    log_audit(
        db,
        action="PREDICTION_BATCH",
        resource_type="PREDICTION",
        user_id=current_user.id,
        details={"total": len(students), "counts": counts},
        request=request,
    )
    db.commit()
    return {"processed": len(students), "distribution": counts}


@router.get("/{prediction_id}", response_model=PredictionOut)
def get_prediction(
    prediction_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    pred = (
        db.query(Prediction)
        .options(
            joinedload(Prediction.student).joinedload(Student.department),
            joinedload(Prediction.academic_record),
            joinedload(Prediction.model_version),
            joinedload(Prediction.explanations),
            joinedload(Prediction.reviewed_by_teacher).joinedload(Teacher.user),
        )
        .filter(Prediction.id == prediction_id)
        .first()
    )
    if not pred:
        raise HTTPException(status_code=404, detail="Prediction not found.")
    if current_user.role == "STUDENT" and pred.student and pred.student.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized to view another student's prediction.")
    return serialize_prediction(pred)


@router.get("/{prediction_id}/explanation", response_model=List[ExplanationItemOut])
def get_prediction_explanation(
    prediction_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    pred = (
        db.query(Prediction)
        .options(joinedload(Prediction.student), joinedload(Prediction.explanations))
        .filter(Prediction.id == prediction_id)
        .first()
    )
    if not pred:
        raise HTTPException(status_code=404, detail="Prediction not found.")
    if current_user.role == "STUDENT" and pred.student and pred.student.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Forbidden.")
    return [
        ExplanationItemOut(
            feature_name=e.feature_name,
            feature_label=e.feature_label,
            feature_value=e.feature_value,
            shap_value=e.shap_value,
            direction=e.direction,
            relative_importance_pct=e.relative_importance_pct,
            human_explanation=e.human_explanation,
        )
        for e in sorted(pred.explanations, key=lambda x: abs(x.shap_value), reverse=True)
    ]


@router.post("/{prediction_id}/review", response_model=PredictionOut)
def mark_prediction_reviewed(
    prediction_id: int,
    payload: PredictionReviewRequest,
    request: Request,
    current_user: User = Depends(require_roles("ADMIN", "TEACHER")),
    db: Session = Depends(get_db),
):
    pred = (
        db.query(Prediction)
        .options(
            joinedload(Prediction.student).joinedload(Student.department),
            joinedload(Prediction.academic_record),
            joinedload(Prediction.model_version),
            joinedload(Prediction.explanations),
        )
        .filter(Prediction.id == prediction_id)
        .first()
    )
    if not pred:
        raise HTTPException(status_code=404, detail="Prediction not found.")

    teacher = db.query(Teacher).filter(Teacher.user_id == current_user.id).first()
    if teacher:
        pred.reviewed_by_teacher_id = teacher.id
    pred.reviewed_at = datetime.now(timezone.utc)
    pred.review_notes = payload.review_notes

    log_audit(
        db,
        action="PREDICTION_REVIEW",
        resource_type="PREDICTION",
        user_id=current_user.id,
        resource_id=pred.id,
        details={"review_notes": payload.review_notes},
        request=request,
    )
    db.commit()
    db.refresh(pred)
    return serialize_prediction(pred)
