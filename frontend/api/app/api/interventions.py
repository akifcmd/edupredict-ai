"""Intervention management CRUD and progress update timeline endpoints."""
from datetime import datetime, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy.orm import Session, joinedload

from app.core.security import get_current_user, log_audit, require_roles
from app.database.session import get_db
from app.models.entities import Intervention, InterventionUpdate, Notification, Student, Teacher, User
from app.schemas.schemas import InterventionCreate, InterventionOut, InterventionTimelineItem, InterventionUpdatePayload

router = APIRouter(prefix="/api/interventions", tags=["Interventions"])


def _serialize_intervention(iv: Intervention) -> InterventionOut:
    return InterventionOut(
        id=iv.id,
        student_id=iv.student_id,
        student_code=iv.student.student_code if iv.student else "",
        student_name=iv.student.full_name if iv.student else "",
        department_name=iv.student.department.name if (iv.student and iv.student.department) else "",
        teacher_id=iv.teacher_id,
        teacher_name=iv.teacher.user.full_name if (iv.teacher and iv.teacher.user) else "Faculty Advisor",
        prediction_id=iv.prediction_id,
        category=iv.category,
        title=iv.title,
        description=iv.description,
        due_date=iv.due_date,
        status=iv.status,
        completed_at=iv.completed_at,
        created_at=iv.created_at,
        updated_at=iv.updated_at,
        updates=[
            InterventionTimelineItem(
                id=u.id,
                previous_status=u.previous_status,
                new_status=u.new_status,
                progress_notes=u.progress_notes,
                author_name=u.author.full_name if u.author else "System",
                created_at=u.created_at,
            )
            for u in sorted(iv.updates, key=lambda x: x.created_at, reverse=True)
        ],
    )


@router.get("", response_model=List[InterventionOut])
def list_interventions(
    status_filter: Optional[str] = Query(default=None, alias="status"),
    category: Optional[str] = Query(default=None),
    student_id: Optional[int] = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    query = db.query(Intervention).options(
        joinedload(Intervention.student).joinedload(Student.department),
        joinedload(Intervention.teacher).joinedload(Teacher.user),
        joinedload(Intervention.updates).joinedload(InterventionUpdate.author),
    )

    if current_user.role == "STUDENT":
        stu = db.query(Student).filter(Student.user_id == current_user.id).first()
        if not stu:
            return []
        query = query.filter(Intervention.student_id == stu.id)
    elif current_user.role == "TEACHER":
        teacher = db.query(Teacher).filter(Teacher.user_id == current_user.id).first()
        if teacher:
            query = query.join(Student).filter(
                (Intervention.teacher_id == teacher.id)
                | (Student.advisor_teacher_id == teacher.id)
                | (Student.department_id == teacher.department_id)
            )

    if status_filter:
        query = query.filter(Intervention.status == status_filter.upper())
    if category:
        query = query.filter(Intervention.category == category)
    if student_id is not None:
        query = query.filter(Intervention.student_id == student_id)

    items = query.order_by(Intervention.created_at.desc()).all()
    return [_serialize_intervention(iv) for iv in items]


@router.post("", response_model=InterventionOut, status_code=status.HTTP_201_CREATED)
def create_intervention(
    payload: InterventionCreate,
    request: Request,
    current_user: User = Depends(require_roles("ADMIN", "TEACHER")),
    db: Session = Depends(get_db),
):
    stu = db.query(Student).filter(Student.id == payload.student_id).first()
    if not stu:
        raise HTTPException(status_code=404, detail="Student not found.")

    teacher = db.query(Teacher).filter(Teacher.user_id == current_user.id).first()
    if not teacher:
        # Admin creating an intervention: assign student's advisor or first available teacher
        teacher_id = stu.advisor_teacher_id
        if not teacher_id:
            fallback = db.query(Teacher).first()
            if not fallback:
                raise HTTPException(status_code=400, detail="No faculty teacher record available to assign intervention.")
            teacher_id = fallback.id
    else:
        teacher_id = teacher.id

    iv = Intervention(
        student_id=stu.id,
        teacher_id=teacher_id,
        prediction_id=payload.prediction_id,
        category=payload.category,
        title=payload.title.strip(),
        description=payload.description.strip(),
        due_date=payload.due_date,
        status="PENDING",
    )
    db.add(iv)
    db.flush()

    db.add(
        InterventionUpdate(
            intervention_id=iv.id,
            author_user_id=current_user.id,
            previous_status=None,
            new_status="PENDING",
            progress_notes="Intervention plan initialized.",
        )
    )

    if stu.user_id:
        db.add(
            Notification(
                user_id=stu.user_id,
                title=f"New Academic Support Plan: {iv.category}",
                message=f"Your advisor created a supportive plan ({iv.title}) due {iv.due_date.isoformat()}.",
                category="INTERVENTION",
                link_url="/dashboard",
            )
        )

    log_audit(db, action="INTERVENTION_CREATE", resource_type="INTERVENTION", user_id=current_user.id, resource_id=iv.id, request=request)
    db.commit()

    iv_full = (
        db.query(Intervention)
        .options(
            joinedload(Intervention.student).joinedload(Student.department),
            joinedload(Intervention.teacher).joinedload(Teacher.user),
            joinedload(Intervention.updates).joinedload(InterventionUpdate.author),
        )
        .filter(Intervention.id == iv.id)
        .first()
    )
    return _serialize_intervention(iv_full)


@router.put("/{intervention_id}", response_model=InterventionOut)
def update_intervention(
    intervention_id: int,
    payload: InterventionUpdatePayload,
    request: Request,
    current_user: User = Depends(require_roles("ADMIN", "TEACHER")),
    db: Session = Depends(get_db),
):
    iv = (
        db.query(Intervention)
        .options(
            joinedload(Intervention.student).joinedload(Student.department),
            joinedload(Intervention.teacher).joinedload(Teacher.user),
            joinedload(Intervention.updates).joinedload(InterventionUpdate.author),
        )
        .filter(Intervention.id == intervention_id)
        .first()
    )
    if not iv:
        raise HTTPException(status_code=404, detail="Intervention not found.")

    prev = iv.status
    iv.status = payload.status
    if payload.status == "COMPLETED":
        iv.completed_at = datetime.now(timezone.utc)
    else:
        iv.completed_at = None

    db.add(
        InterventionUpdate(
            intervention_id=iv.id,
            author_user_id=current_user.id,
            previous_status=prev,
            new_status=payload.status,
            progress_notes=payload.progress_notes.strip(),
        )
    )
    log_audit(
        db,
        action="INTERVENTION_UPDATE",
        resource_type="INTERVENTION",
        user_id=current_user.id,
        resource_id=iv.id,
        details={"from": prev, "to": payload.status},
        request=request,
    )
    db.commit()
    db.refresh(iv)
    return _serialize_intervention(iv)


@router.delete("/{intervention_id}")
def delete_intervention(
    intervention_id: int,
    request: Request,
    current_user: User = Depends(require_roles("ADMIN", "TEACHER")),
    db: Session = Depends(get_db),
):
    iv = db.query(Intervention).filter(Intervention.id == intervention_id).first()
    if not iv:
        raise HTTPException(status_code=404, detail="Intervention not found.")
    db.delete(iv)
    log_audit(db, action="INTERVENTION_DELETE", resource_type="INTERVENTION", user_id=current_user.id, resource_id=intervention_id, request=request)
    db.commit()
    return {"message": "Intervention deleted."}
