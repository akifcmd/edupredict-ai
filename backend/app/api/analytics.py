"""Live database-driven Dashboard & Institutional Analytics endpoints."""
from collections import defaultdict
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session, joinedload

from app.core.security import get_current_user
from app.database.session import get_db
from app.models.entities import (
    AcademicRecord,
    Department,
    Intervention,
    ModelVersion,
    Prediction,
    Semester,
    Student,
    Teacher,
    User,
)

router = APIRouter(prefix="/api/analytics", tags=["Analytics"])


def _scoped_students_query(db: Session, current_user: User, academic_year: Optional[str], department_code: Optional[str]):
    q = (
        db.query(Student)
        .options(joinedload(Student.department))
        .filter(Student.is_active == True)
    )
    if current_user.role == "STUDENT":
        q = q.filter(Student.user_id == current_user.id)
    elif current_user.role == "TEACHER":
        t = db.query(Teacher).filter(Teacher.user_id == current_user.id).first()
        if t:
            q = q.filter((Student.advisor_teacher_id == t.id) | (Student.department_id == t.department_id))

    if academic_year:
        q = q.filter(Student.academic_year == academic_year)
    if department_code:
        q = q.join(Department).filter(Department.code == department_code)
    return q


@router.get("/overview")
def analytics_overview(
    academic_year: Optional[str] = Query(default=None),
    department_code: Optional[str] = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    students = _scoped_students_query(db, current_user, academic_year, department_code).all()
    sids = [s.id for s in students]

    if not sids:
        return {
            "total_students": 0,
            "average_performance": 0.0,
            "average_gpa": 0.0,
            "average_attendance": 0.0,
            "high_risk_count": 0,
            "medium_risk_count": 0,
            "low_risk_count": 0,
            "active_interventions": 0,
            "completed_interventions": 0,
            "ai_insight": "No active student records match the current filters.",
        }

    records = (
        db.query(AcademicRecord)
        .filter(AcademicRecord.student_id.in_(sids), AcademicRecord.is_current == True)
        .all()
    )
    preds = (
        db.query(Prediction)
        .filter(Prediction.student_id.in_(sids), Prediction.is_latest == True)
        .all()
    )
    intervs = db.query(Intervention).filter(Intervention.student_id.in_(sids)).all()

    perf_scores = [
        (r.quiz_average + r.assignment_average + r.midterm_marks) / 3.0 for r in records
    ]
    gpas = [r.current_semester_gpa for r in records]
    atts = [r.attendance_percentage for r in records]

    risk_counts = {"HIGH": 0, "MEDIUM": 0, "LOW": 0}
    for p in preds:
        risk_counts[p.risk_category] = risk_counts.get(p.risk_category, 0) + 1

    active_iv = sum(1 for iv in intervs if iv.status in ("PENDING", "IN_PROGRESS"))
    completed_iv = sum(1 for iv in intervs if iv.status == "COMPLETED")

    low_att_high_risk = sum(
        1
        for r in records
        if r.attendance_percentage < 70.0 and ((r.quiz_average + r.assignment_average + r.midterm_marks) / 3.0) < 62.0
    )

    if risk_counts["HIGH"] > 0:
        ai_insight = (
            f"AI has identified {risk_counts['HIGH']} high-risk students ({low_att_high_risk} showing both "
            f"attendance below 70% and declining assessment averages). Consider reviewing their SHAP indicators and initiating support plans."
        )
    else:
        ai_insight = "Cohort academic indicators remain stable across active semesters. Continue routine monitoring."

    return {
        "total_students": len(students),
        "average_performance": round(sum(perf_scores) / len(perf_scores), 1) if perf_scores else 0.0,
        "average_gpa": round(sum(gpas) / len(gpas), 2) if gpas else 0.0,
        "average_attendance": round(sum(atts) / len(atts), 1) if atts else 0.0,
        "high_risk_count": risk_counts["HIGH"],
        "medium_risk_count": risk_counts["MEDIUM"],
        "low_risk_count": risk_counts["LOW"],
        "active_interventions": active_iv,
        "completed_interventions": completed_iv,
        "ai_insight": ai_insight,
    }


@router.get("/performance")
def analytics_performance(
    academic_year: Optional[str] = Query(default=None),
    department_code: Optional[str] = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    students = _scoped_students_query(db, current_user, academic_year, department_code).all()
    sids = [s.id for s in students]
    if not sids:
        return {
            "semester_gpa_comparison": [],
            "department_performance": [],
            "attendance_vs_performance": [],
            "attendance_distribution": [],
            "performance_trend": [],
            "intervention_stats": [],
        }

    all_records = (
        db.query(AcademicRecord)
        .options(joinedload(AcademicRecord.semester))
        .filter(AcademicRecord.student_id.in_(sids))
        .order_by(AcademicRecord.semester_id.asc())
        .all()
    )
    preds = (
        db.query(Prediction)
        .filter(Prediction.student_id.in_(sids), Prediction.is_latest == True)
        .all()
    )
    pred_map = {p.student_id: p for p in preds}
    stu_map = {s.id: s for s in students}

    # 1. Semester-wise GPA & overall performance trend
    sem_buckets: Dict[str, Dict[str, Any]] = {}
    for r in all_records:
        sem_label = f"{r.semester.name}" if r.semester else f"Sem {r.semester_id}"
        b = sem_buckets.setdefault(
            sem_label,
            {"semester": sem_label, "order": r.semester_id, "gpa_sum": 0.0, "perf_sum": 0.0, "att_sum": 0.0, "count": 0, "high_risk": 0},
        )
        b["gpa_sum"] += r.current_semester_gpa
        b["perf_sum"] += (r.quiz_average + r.assignment_average + r.midterm_marks) / 3.0
        b["att_sum"] += r.attendance_percentage
        b["count"] += 1
        p = pred_map.get(r.student_id)
        if p and p.risk_category == "HIGH" and r.is_current:
            b["high_risk"] += 1
        elif not r.is_current and r.current_semester_gpa < 2.2:
            b["high_risk"] += 1

    semester_trend = [
        {
            "semester": v["semester"],
            "avg_gpa": round(v["gpa_sum"] / v["count"], 2),
            "avg_performance": round(v["perf_sum"] / v["count"], 1),
            "avg_attendance": round(v["att_sum"] / v["count"], 1),
            "high_risk_students": v["high_risk"],
        }
        for v in sorted(sem_buckets.values(), key=lambda x: x["order"])
    ]

    # 2. Department-wise performance + Attendance vs Performance scatter
    curr_records = [r for r in all_records if r.is_current]
    dept_buckets: Dict[str, Dict[str, Any]] = defaultdict(
        lambda: {"department": "", "students": 0, "perf_sum": 0.0, "gpa_sum": 0.0, "att_sum": 0.0, "high_risk": 0}
    )
    scatter_points: List[Dict[str, Any]] = []
    att_bins = {"<60%": 0, "60-74%": 0, "75-89%": 0, "90-100%": 0}

    for r in curr_records:
        stu = stu_map.get(r.student_id)
        if not stu:
            continue
        d_code = stu.department.code if stu.department else "GEN"
        d_name = stu.department.name if stu.department else "General"
        perf = round((r.quiz_average + r.assignment_average + r.midterm_marks) / 3.0, 1)
        pred = pred_map.get(stu.id)
        risk = pred.risk_category if pred else "LOW"

        dbk = dept_buckets[d_code]
        dbk["department"] = d_name
        dbk["code"] = d_code
        dbk["students"] += 1
        dbk["perf_sum"] += perf
        dbk["gpa_sum"] += r.current_semester_gpa
        dbk["att_sum"] += r.attendance_percentage
        if risk == "HIGH":
            dbk["high_risk"] += 1

        scatter_points.append(
            {
                "student_name": stu.full_name,
                "student_code": stu.student_code,
                "attendance": round(r.attendance_percentage, 1),
                "performance": perf,
                "gpa": round(r.current_semester_gpa, 2),
                "risk": risk,
            }
        )

        if r.attendance_percentage < 60:
            att_bins["<60%"] += 1
        elif r.attendance_percentage < 75:
            att_bins["60-74%"] += 1
        elif r.attendance_percentage < 90:
            att_bins["75-89%"] += 1
        else:
            att_bins["90-100%"] += 1

    department_perf = [
        {
            "code": v["code"],
            "department": v["department"],
            "students": v["students"],
            "avg_performance": round(v["perf_sum"] / v["students"], 1),
            "avg_gpa": round(v["gpa_sum"] / v["students"], 2),
            "avg_attendance": round(v["att_sum"] / v["students"], 1),
            "high_risk": v["high_risk"],
        }
        for v in dept_buckets.values()
    ]

    # 3. Intervention success breakdown
    intervs = db.query(Intervention).filter(Intervention.student_id.in_(sids)).all()
    iv_by_status = {"PENDING": 0, "IN_PROGRESS": 0, "COMPLETED": 0}
    for iv in intervs:
        iv_by_status[iv.status] = iv_by_status.get(iv.status, 0) + 1

    return {
        "semester_gpa_comparison": semester_trend,
        "performance_trend": semester_trend,
        "department_performance": department_perf,
        "attendance_vs_performance": scatter_points,
        "attendance_distribution": [{"bracket": k, "students": v} for k, v in att_bins.items()],
        "intervention_stats": [{"status": k, "count": v} for k, v in iv_by_status.items()],
    }


@router.get("/risk-distribution")
def analytics_risk_distribution(
    academic_year: Optional[str] = Query(default=None),
    department_code: Optional[str] = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    students = _scoped_students_query(db, current_user, academic_year, department_code).all()
    sids = [s.id for s in students]
    if not sids:
        return {"distribution": []}

    preds = (
        db.query(Prediction)
        .filter(Prediction.student_id.in_(sids), Prediction.is_latest == True)
        .all()
    )
    counts = {"LOW": 0, "MEDIUM": 0, "HIGH": 0}
    for p in preds:
        counts[p.risk_category] = counts.get(p.risk_category, 0) + 1

    return {
        "distribution": [
            {"name": "Low Risk", "key": "LOW", "value": counts["LOW"], "color": "#10B981"},
            {"name": "Medium Risk", "key": "MEDIUM", "value": counts["MEDIUM"], "color": "#F59E0B"},
            {"name": "High Risk", "key": "HIGH", "value": counts["HIGH"], "color": "#EF4444"},
        ]
    }


@router.get("/model-performance")
def analytics_model_performance(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    mv = db.query(ModelVersion).filter(ModelVersion.is_active == True).order_by(ModelVersion.id.desc()).first()
    if not mv:
        return {"active_model": None}

    return {
        "active_model": {
            "version_tag": mv.version_tag,
            "algorithm_name": mv.algorithm_name,
            "is_synthetic_demo": mv.is_synthetic_demo,
            "dataset_label": mv.dataset_label,
            "training_samples": mv.training_samples,
            "accuracy": mv.accuracy,
            "precision_macro": mv.precision_macro,
            "recall_macro": mv.recall_macro,
            "recall_high_risk": mv.recall_high_risk,
            "f1_macro": mv.f1_macro,
            "f1_high_risk": mv.f1_high_risk,
            "roc_auc_ovr": mv.roc_auc_ovr,
            "confusion_matrix": mv.confusion_matrix_json,
            "all_models_comparison": mv.all_models_comparison_json,
            "high_risk_threshold": mv.high_risk_threshold,
            "medium_risk_threshold": mv.medium_risk_threshold,
            "trained_at": mv.trained_at.isoformat(),
        }
    }
