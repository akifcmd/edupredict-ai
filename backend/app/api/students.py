"""Student Management CRUD, search/filter/sort, and detailed profile endpoints."""
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy.orm import Session, joinedload

from app.core.security import get_current_user, hash_password, log_audit, require_roles
from app.database.session import get_db
from app.models.entities import (
    AcademicRecord,
    AssessmentRecord,
    AttendanceRecord,
    Department,
    Intervention,
    Prediction,
    Semester,
    Student,
    Teacher,
    User,
)
from app.schemas.schemas import StudentCreate, StudentSummaryOut, StudentUpdate
from app.services.prediction_service import generate_and_save_student_prediction, serialize_prediction

router = APIRouter(prefix="/api/students", tags=["Students"])


def _get_teacher_profile(db: Session, user: User) -> Optional[Teacher]:
    if user.role != "TEACHER":
        return None
    return db.query(Teacher).filter(Teacher.user_id == user.id).first()


def _serialize_student_summary(
    stu: Student,
    curr_rec: Optional[AcademicRecord],
    latest_pred: Optional[Prediction],
) -> StudentSummaryOut:
    return StudentSummaryOut(
        id=stu.id,
        student_code=stu.student_code,
        full_name=stu.full_name,
        email=stu.email,
        department_id=stu.department_id,
        department_code=stu.department.code if stu.department else "",
        department_name=stu.department.name if stu.department else "",
        advisor_teacher_id=stu.advisor_teacher_id,
        advisor_name=(
            stu.advisor_teacher.user.full_name
            if (stu.advisor_teacher and stu.advisor_teacher.user)
            else None
        ),
        degree_program=stu.degree_program,
        current_semester=stu.current_semester,
        academic_year=stu.academic_year,
        enrollment_date=stu.enrollment_date,
        is_active=stu.is_active,
        attendance_percentage=round(curr_rec.attendance_percentage, 2) if curr_rec else 0.0,
        quiz_average=round(curr_rec.quiz_average, 2) if curr_rec else 0.0,
        assignment_average=round(curr_rec.assignment_average, 2) if curr_rec else 0.0,
        midterm_marks=round(curr_rec.midterm_marks, 2) if curr_rec else 0.0,
        final_marks=round(curr_rec.final_marks, 2) if (curr_rec and curr_rec.final_marks is not None) else None,
        previous_semester_gpa=round(curr_rec.previous_semester_gpa, 2) if curr_rec else 0.0,
        current_semester_gpa=round(curr_rec.current_semester_gpa, 2) if curr_rec else 0.0,
        participation_score=round(curr_rec.participation_score, 2) if curr_rec else 75.0,
        performance_trend=round(curr_rec.performance_trend, 2) if curr_rec else 0.0,
        latest_risk_category=latest_pred.risk_category if latest_pred else None,
        latest_risk_probability=latest_pred.risk_probability if latest_pred else None,
        latest_prediction_id=latest_pred.id if latest_pred else None,
    )


@router.get("", response_model=List[StudentSummaryOut])
def list_students(
    search: Optional[str] = Query(default=None),
    department_code: Optional[str] = Query(default=None),
    semester: Optional[int] = Query(default=None),
    risk_category: Optional[str] = Query(default=None),
    academic_year: Optional[str] = Query(default=None),
    include_inactive: bool = Query(default=False),
    sort_by: str = Query(default="name"),
    sort_dir: str = Query(default="asc"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    query = db.query(Student).options(
        joinedload(Student.department),
        joinedload(Student.advisor_teacher).joinedload(Teacher.user),
    )

    # Role-based scoping
    if current_user.role == "STUDENT":
        query = query.filter(Student.user_id == current_user.id)
    elif current_user.role == "TEACHER":
        teacher = _get_teacher_profile(db, current_user)
        if teacher:
            query = query.filter(
                (Student.advisor_teacher_id == teacher.id) | (Student.department_id == teacher.department_id)
            )

    if not include_inactive:
        query = query.filter(Student.is_active == True)
    if department_code:
        query = query.join(Department).filter(Department.code == department_code)
    if semester is not None:
        query = query.filter(Student.current_semester == semester)
    if academic_year:
        query = query.filter(Student.academic_year == academic_year)
    if search:
        pattern = f"%{search.strip()}%"
        query = query.filter(
            (Student.full_name.ilike(pattern))
            | (Student.student_code.ilike(pattern))
            | (Student.email.ilike(pattern))
        )

    students = query.all()
    if not students:
        return []

    sids = [s.id for s in students]
    recs = (
        db.query(AcademicRecord)
        .filter(AcademicRecord.student_id.in_(sids), AcademicRecord.is_current == True)
        .all()
    )
    rec_map = {r.student_id: r for r in recs}

    preds = (
        db.query(Prediction)
        .filter(Prediction.student_id.in_(sids), Prediction.is_latest == True)
        .all()
    )
    pred_map = {p.student_id: p for p in preds}

    items = []
    for stu in students:
        pred = pred_map.get(stu.id)
        if risk_category and (not pred or pred.risk_category != risk_category.upper()):
            continue
        items.append(_serialize_student_summary(stu, rec_map.get(stu.id), pred))

    reverse = sort_dir.lower() == "desc"
    sort_keys = {
        "name": lambda x: x.full_name.lower(),
        "student_code": lambda x: x.student_code.lower(),
        "attendance": lambda x: x.attendance_percentage,
        "gpa": lambda x: x.current_semester_gpa,
        "semester": lambda x: x.current_semester,
        "risk": lambda x: {"HIGH": 3, "MEDIUM": 2, "LOW": 1}.get(x.latest_risk_category or "", 0),
    }
    key_fn = sort_keys.get(sort_by, sort_keys["name"])
    items.sort(key=key_fn, reverse=reverse)
    return items


@router.post("", response_model=StudentSummaryOut, status_code=status.HTTP_201_CREATED)
def create_student(
    payload: StudentCreate,
    request: Request,
    current_user: User = Depends(require_roles("ADMIN")),
    db: Session = Depends(get_db),
):
    if db.query(Student).filter(Student.student_code == payload.student_code.strip()).first():
        raise HTTPException(status_code=400, detail="A student with this Student ID already exists.")
    if db.query(Student).filter(Student.email == payload.email.lower().strip()).first():
        raise HTTPException(status_code=400, detail="A student with this email already exists.")

    dept = db.query(Department).filter(Department.id == payload.department_id).first()
    if not dept:
        raise HTTPException(status_code=404, detail="Department not found.")

    active_sem = db.query(Semester).filter(Semester.is_active == True).first()
    if not active_sem:
        active_sem = db.query(Semester).order_by(Semester.id.desc()).first()
    if not active_sem:
        raise HTTPException(status_code=400, detail="No active semester configured in database.")

    linked_user_id = None
    if payload.create_portal_account:
        if db.query(User).filter(User.email == payload.email.lower().strip()).first():
            raise HTTPException(status_code=400, detail="A user account with this email already exists.")
        pw = payload.portal_password or "Student@12345"
        portal_user = User(
            email=payload.email.lower().strip(),
            full_name=payload.full_name.strip(),
            password_hash=hash_password(pw),
            role="STUDENT",
            is_active=True,
        )
        db.add(portal_user)
        db.flush()
        linked_user_id = portal_user.id

    stu = Student(
        user_id=linked_user_id,
        student_code=payload.student_code.strip(),
        full_name=payload.full_name.strip(),
        email=payload.email.lower().strip(),
        department_id=payload.department_id,
        advisor_teacher_id=payload.advisor_teacher_id,
        degree_program=payload.degree_program.strip(),
        current_semester=payload.current_semester,
        academic_year=payload.academic_year.strip(),
        enrollment_date=payload.enrollment_date,
        is_active=True,
    )
    db.add(stu)
    db.flush()

    trend = round(payload.midterm_marks - ((payload.quiz_average + payload.assignment_average) / 2.0), 2)
    rec = AcademicRecord(
        student_id=stu.id,
        semester_id=active_sem.id,
        attendance_percentage=payload.attendance_percentage,
        quiz_average=payload.quiz_average,
        assignment_average=payload.assignment_average,
        midterm_marks=payload.midterm_marks,
        final_marks=payload.final_marks,
        previous_semester_gpa=payload.previous_semester_gpa,
        current_semester_gpa=payload.current_semester_gpa,
        participation_score=payload.participation_score,
        performance_trend=trend,
        is_current=True,
    )
    db.add(rec)
    db.flush()

    pred = generate_and_save_student_prediction(db, student=stu, academic_record=rec)
    log_audit(
        db,
        action="STUDENT_CREATE",
        resource_type="STUDENT",
        user_id=current_user.id,
        resource_id=stu.id,
        details={"student_code": stu.student_code},
        request=request,
    )
    db.commit()
    db.refresh(stu)
    return _serialize_student_summary(stu, rec, pred)


@router.get("/{student_id}")
def get_student_detail(
    student_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    stu = (
        db.query(Student)
        .options(
            joinedload(Student.department),
            joinedload(Student.advisor_teacher).joinedload(Teacher.user),
        )
        .filter(Student.id == student_id)
        .first()
    )
    if not stu:
        raise HTTPException(status_code=404, detail="Student not found.")

    # Strict STUDENT privacy enforcement
    if current_user.role == "STUDENT" and stu.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="You are only permitted to view your own academic profile.")
    if current_user.role == "TEACHER":
        teacher = _get_teacher_profile(db, current_user)
        if teacher and stu.advisor_teacher_id != teacher.id and stu.department_id != teacher.department_id:
            raise HTTPException(status_code=403, detail="Not authorized to access students outside your assigned scope.")

    academic_history = (
        db.query(AcademicRecord)
        .options(joinedload(AcademicRecord.semester))
        .filter(AcademicRecord.student_id == stu.id)
        .order_by(AcademicRecord.id.asc())
        .all()
    )
    curr_rec = next((r for r in reversed(academic_history) if r.is_current), academic_history[-1] if academic_history else None)

    attendance_history = (
        db.query(AttendanceRecord)
        .filter(AttendanceRecord.student_id == stu.id)
        .order_by(AttendanceRecord.record_date.asc())
        .all()
    )
    assessment_history = (
        db.query(AssessmentRecord)
        .filter(AssessmentRecord.student_id == stu.id)
        .order_by(AssessmentRecord.assessed_at.asc())
        .all()
    )
    predictions = (
        db.query(Prediction)
        .options(
            joinedload(Prediction.explanations),
            joinedload(Prediction.model_version),
            joinedload(Prediction.academic_record),
            joinedload(Prediction.reviewed_by_teacher).joinedload(Teacher.user),
        )
        .filter(Prediction.student_id == stu.id)
        .order_by(Prediction.predicted_at.desc())
        .all()
    )
    interventions = (
        db.query(Intervention)
        .options(joinedload(Intervention.teacher).joinedload(Teacher.user))
        .filter(Intervention.student_id == stu.id)
        .order_by(Intervention.created_at.desc())
        .all()
    )

    latest_pred = predictions[0] if predictions else None
    profile = _serialize_student_summary(stu, curr_rec, latest_pred)

    return {
        "profile": profile,
        "gpa_history": [
            {
                "semester": r.semester.name if r.semester else f"Term {i + 1}",
                "academic_year": r.semester.academic_year if r.semester else stu.academic_year,
                "previous_gpa": round(r.previous_semester_gpa, 2),
                "current_gpa": round(r.current_semester_gpa, 2),
                "attendance_percentage": round(r.attendance_percentage, 1),
                "midterm_marks": round(r.midterm_marks, 1),
            }
            for i, r in enumerate(academic_history)
        ],
        "attendance_history": [
            {
                "id": a.id,
                "record_date": a.record_date.isoformat(),
                "course_code": a.course_code,
                "status": a.status,
                "percentage_snapshot": a.percentage_snapshot,
            }
            for a in attendance_history
        ],
        "assessment_history": [
            {
                "id": a.id,
                "assessment_type": a.assessment_type,
                "title": a.title,
                "course_code": a.course_code,
                "score": a.score,
                "max_score": a.max_score,
                "assessed_at": a.assessed_at.isoformat(),
            }
            for a in assessment_history
        ],
        "predictions": [serialize_prediction(p) for p in predictions],
        "interventions": [
            {
                "id": iv.id,
                "category": iv.category,
                "title": iv.title,
                "description": iv.description,
                "status": iv.status,
                "due_date": iv.due_date.isoformat(),
                "teacher_name": iv.teacher.user.full_name if (iv.teacher and iv.teacher.user) else "Assigned Advisor",
                "created_at": iv.created_at.isoformat(),
            }
            for iv in interventions
        ],
    }


@router.put("/{student_id}", response_model=StudentSummaryOut)
def update_student(
    student_id: int,
    payload: StudentUpdate,
    request: Request,
    current_user: User = Depends(require_roles("ADMIN", "TEACHER")),
    db: Session = Depends(get_db),
):
    stu = db.query(Student).options(joinedload(Student.department)).filter(Student.id == student_id).first()
    if not stu:
        raise HTTPException(status_code=404, detail="Student not found.")

    if current_user.role == "TEACHER":
        teacher = _get_teacher_profile(db, current_user)
        if teacher and stu.advisor_teacher_id != teacher.id and stu.department_id != teacher.department_id:
            raise HTTPException(status_code=403, detail="Not authorized to edit this student.")

    for field in ["full_name", "email", "department_id", "advisor_teacher_id", "degree_program", "current_semester", "academic_year", "is_active"]:
        val = getattr(payload, field)
        if val is not None:
            setattr(stu, field, val.lower().strip() if field == "email" else val)

    curr_rec = (
        db.query(AcademicRecord)
        .filter(AcademicRecord.student_id == stu.id, AcademicRecord.is_current == True)
        .order_by(AcademicRecord.id.desc())
        .first()
    )
    academic_changed = False
    if curr_rec:
        for field in [
            "attendance_percentage",
            "quiz_average",
            "assignment_average",
            "midterm_marks",
            "final_marks",
            "previous_semester_gpa",
            "current_semester_gpa",
            "participation_score",
        ]:
            val = getattr(payload, field)
            if val is not None:
                setattr(curr_rec, field, val)
                academic_changed = True

        if academic_changed:
            curr_rec.performance_trend = round(
                curr_rec.midterm_marks - ((curr_rec.quiz_average + curr_rec.assignment_average) / 2.0),
                2,
            )

    db.flush()
    if academic_changed and curr_rec:
        latest_pred = generate_and_save_student_prediction(db, student=stu, academic_record=curr_rec)
    else:
        latest_pred = (
            db.query(Prediction)
            .filter(Prediction.student_id == stu.id, Prediction.is_latest == True)
            .first()
        )

    log_audit(db, action="STUDENT_UPDATE", resource_type="STUDENT", user_id=current_user.id, resource_id=stu.id, request=request)
    db.commit()
    db.refresh(stu)
    return _serialize_student_summary(stu, curr_rec, latest_pred)


@router.delete("/{student_id}")
def deactivate_or_delete_student(
    student_id: int,
    hard_delete: bool = Query(default=False),
    request: Request = None,
    current_user: User = Depends(require_roles("ADMIN")),
    db: Session = Depends(get_db),
):
    stu = db.query(Student).filter(Student.id == student_id).first()
    if not stu:
        raise HTTPException(status_code=404, detail="Student not found.")

    if hard_delete:
        db.delete(stu)
        action = "STUDENT_DELETE"
        msg = "Student record permanently removed."
    else:
        stu.is_active = False
        action = "STUDENT_DEACTIVATE"
        msg = "Student record deactivated."

    log_audit(db, action=action, resource_type="STUDENT", user_id=current_user.id, resource_id=student_id, request=request)
    db.commit()
    return {"message": msg, "student_id": student_id}
