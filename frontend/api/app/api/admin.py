"""Administration, reference data, notifications, settings, and ML retraining endpoints."""
from pathlib import Path
from typing import List

from fastapi import APIRouter, Depends, File, HTTPException, Request, UploadFile, status
from sqlalchemy.orm import Session, joinedload

from app.core.config import PROJECT_ROOT, settings
from app.core.security import get_current_user, hash_password, log_audit, require_roles
from app.database.session import get_db
from app.ml.predictor import ml_predictor
from app.models.entities import (
    Department,
    ModelVersion,
    Notification,
    Semester,
    Student,
    SystemSetting,
    Teacher,
    User,
)
from app.schemas.schemas import (
    DepartmentOut,
    SemesterOut,
    SettingsUpdatePayload,
    TeacherCreate,
    TeacherOut,
)
from app.services.prediction_service import ensure_model_version_in_db

router = APIRouter(prefix="/api", tags=["Administration & Settings"])


@router.get("/departments", response_model=List[DepartmentOut])
def list_departments(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return db.query(Department).order_by(Department.code.asc()).all()


@router.get("/semesters", response_model=List[SemesterOut])
def list_semesters(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return db.query(Semester).order_by(Semester.academic_year.desc(), Semester.term_number.desc()).all()


@router.get("/teachers", response_model=List[TeacherOut])
def list_teachers(
    current_user: User = Depends(require_roles("ADMIN", "TEACHER")),
    db: Session = Depends(get_db),
):
    teachers = (
        db.query(Teacher)
        .options(joinedload(Teacher.user), joinedload(Teacher.department), joinedload(Teacher.assigned_students))
        .all()
    )
    return [
        TeacherOut(
            id=t.id,
            user_id=t.user_id,
            employee_code=t.employee_code,
            full_name=t.user.full_name if t.user else "",
            email=t.user.email if t.user else "",
            department_id=t.department_id,
            department_name=t.department.name if t.department else "",
            title=t.title,
            specialization=t.specialization,
            assigned_student_count=len([s for s in t.assigned_students if s.is_active]),
        )
        for t in teachers
    ]


@router.post("/teachers", response_model=TeacherOut, status_code=status.HTTP_201_CREATED)
def create_teacher(
    payload: TeacherCreate,
    request: Request,
    current_user: User = Depends(require_roles("ADMIN")),
    db: Session = Depends(get_db),
):
    if db.query(User).filter(User.email == payload.email.lower().strip()).first():
        raise HTTPException(status_code=400, detail="Email already registered.")
    if db.query(Teacher).filter(Teacher.employee_code == payload.employee_code.strip()).first():
        raise HTTPException(status_code=400, detail="Employee code already exists.")

    dept = db.query(Department).filter(Department.id == payload.department_id).first()
    if not dept:
        raise HTTPException(status_code=404, detail="Department not found.")

    u = User(
        email=payload.email.lower().strip(),
        full_name=payload.full_name.strip(),
        password_hash=hash_password(payload.password),
        role="TEACHER",
        is_active=True,
    )
    db.add(u)
    db.flush()

    t = Teacher(
        user_id=u.id,
        employee_code=payload.employee_code.strip(),
        department_id=dept.id,
        title=payload.title.strip(),
        specialization=payload.specialization,
    )
    db.add(t)
    log_audit(db, action="TEACHER_CREATE", resource_type="TEACHER", user_id=current_user.id, resource_id=u.id, request=request)
    db.commit()
    db.refresh(t)
    return TeacherOut(
        id=t.id,
        user_id=u.id,
        employee_code=t.employee_code,
        full_name=u.full_name,
        email=u.email,
        department_id=t.department_id,
        department_name=dept.name,
        title=t.title,
        specialization=t.specialization,
        assigned_student_count=0,
    )


@router.get("/notifications")
def list_notifications(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = (
        db.query(Notification)
        .filter(Notification.user_id == current_user.id)
        .order_by(Notification.created_at.desc())
        .limit(20)
        .all()
    )
    return [
        {
            "id": n.id,
            "title": n.title,
            "message": n.message,
            "category": n.category,
            "link_url": n.link_url,
            "is_read": n.is_read,
            "created_at": n.created_at.isoformat(),
        }
        for n in rows
    ]


@router.patch("/notifications/{notification_id}/read")
def mark_notification_read(
    notification_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    n = (
        db.query(Notification)
        .filter(Notification.id == notification_id, Notification.user_id == current_user.id)
        .first()
    )
    if not n:
        raise HTTPException(status_code=404, detail="Notification not found.")
    n.is_read = True
    db.commit()
    return {"id": n.id, "is_read": True}


@router.get("/settings")
def get_settings(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.query(SystemSetting).all()
    mapping = {r.setting_key: r.setting_value for r in rows}
    mv = db.query(ModelVersion).filter(ModelVersion.is_active == True).first()
    return {
        "university_name": mapping.get("university_name", settings.UNIVERSITY_NAME),
        "active_academic_year": mapping.get("active_academic_year", "2026-2027"),
        "high_risk_threshold": float(mapping.get("high_risk_threshold", settings.ML_HIGH_RISK_THRESHOLD)),
        "medium_risk_threshold": float(mapping.get("medium_risk_threshold", settings.ML_MEDIUM_RISK_THRESHOLD)),
        "active_model_version": mv.version_tag if mv else None,
        "active_model_algorithm": mv.algorithm_name if mv else None,
        "is_synthetic_demo": mv.is_synthetic_demo if mv else True,
    }


@router.put("/settings")
def update_settings(
    payload: SettingsUpdatePayload,
    request: Request,
    current_user: User = Depends(require_roles("ADMIN")),
    db: Session = Depends(get_db),
):
    updates = {}
    if payload.university_name is not None:
        updates["university_name"] = payload.university_name.strip()
    if payload.active_academic_year is not None:
        updates["active_academic_year"] = payload.active_academic_year.strip()
    if payload.high_risk_threshold is not None:
        updates["high_risk_threshold"] = str(payload.high_risk_threshold)
    if payload.medium_risk_threshold is not None:
        updates["medium_risk_threshold"] = str(payload.medium_risk_threshold)

    for key, val in updates.items():
        row = db.query(SystemSetting).filter(SystemSetting.setting_key == key).first()
        if row:
            row.setting_value = val
        else:
            db.add(SystemSetting(setting_key=key, setting_value=val))

    log_audit(db, action="SETTINGS_UPDATE", resource_type="SYSTEM_SETTING", user_id=current_user.id, details=updates, request=request)
    db.commit()
    return get_settings(current_user=current_user, db=db)


@router.post("/ml/retrain")
async def retrain_ml_pipeline(
    request: Request,
    dataset_file: UploadFile | None = File(default=None),
    dataset_label: str = "Authorized Institutional Dataset",
    current_user: User = Depends(require_roles("ADMIN")),
    db: Session = Depends(get_db),
):
    """Retrain Logistic Regression, Random Forest, and XGBoost on synthetic or uploaded labeled CSV."""
    try:
        from ml.training.train_models import train_and_select_model
    except ImportError:
        raise HTTPException(
            status_code=status.HTTP_501_NOT_IMPLEMENTED,
            detail=(
                "Full model retraining requires scikit-learn/xgboost/shap in a Docker/local ML worker. "
                "The serverless runtime serves the pre-trained calibrated model and exact TreeSHAP engine."
            ),
        )

    dataset_path = None
    is_synthetic = True
    label = "Synthetic Academic Early-Warning Dataset (Demo Only)"

    if dataset_file is not None:
        if not dataset_file.filename.lower().endswith(".csv"):
            raise HTTPException(status_code=400, detail="Training dataset must be a .csv file.")
        raw = await dataset_file.read()
        target_dir = PROJECT_ROOT / "ml" / "datasets" / "uploaded"
        target_dir.mkdir(parents=True, exist_ok=True)
        dataset_path = target_dir / "authorized_training_dataset.csv"
        dataset_path.write_bytes(raw)
        is_synthetic = False
        label = dataset_label

    result = train_and_select_model(
        dataset_path=dataset_path,
        output_dir=Path(settings.ML_MODEL_DIR),
        is_synthetic_demo=is_synthetic,
        dataset_label=label,
    )
    ml_predictor.ensure_loaded(force_reload=True)
    ensure_model_version_in_db(db)
    log_audit(
        db,
        action="ML_RETRAIN",
        resource_type="MODEL_VERSION",
        user_id=current_user.id,
        resource_id=result["version_tag"],
        details={"algorithm": result["algorithm_name"], "is_synthetic": is_synthetic},
        request=request,
    )
    db.commit()
    return {
        "message": f"Retrained pipeline and selected {result['algorithm_name']} ({result['version_tag']}).",
        "version_tag": result["version_tag"],
        "algorithm_name": result["algorithm_name"],
        "is_synthetic_demo": is_synthetic,
        "test_metrics": result["test_metrics"],
    }
