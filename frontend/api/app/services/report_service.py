"""Institutional CSV and ReportLab PDF report generator backed by live DB data."""
import csv
from datetime import datetime, timezone
import io
from typing import Any, Dict, List, Optional

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from sqlalchemy.orm import Session, joinedload

from app.models.entities import AcademicRecord, Department, Intervention, Prediction, Student


def compute_report_summary(
    db: Session,
    academic_year: str,
    department_code: Optional[str] = None,
) -> Dict[str, Any]:
    """Aggregate live database statistics for a formal academic risk report."""
    query = (
        db.query(Student)
        .options(joinedload(Student.department))
        .filter(Student.is_active == True, Student.academic_year == academic_year)
    )
    if department_code:
        query = query.join(Department).filter(Department.code == department_code)

    students = query.all()
    student_ids = [s.id for s in students]

    if not student_ids:
        return {
            "total_students": 0,
            "average_attendance": 0.0,
            "average_gpa": 0.0,
            "average_marks": 0.0,
            "risk_counts": {"LOW": 0, "MEDIUM": 0, "HIGH": 0},
            "interventions": {"PENDING": 0, "IN_PROGRESS": 0, "COMPLETED": 0},
            "department_breakdown": [],
            "high_risk_students": [],
            "findings": ["No active student records matched the selected academic year and department filters."],
        }

    records = (
        db.query(AcademicRecord)
        .filter(AcademicRecord.student_id.in_(student_ids), AcademicRecord.is_current == True)
        .all()
    )
    rec_by_sid = {r.student_id: r for r in records}

    preds = (
        db.query(Prediction)
        .filter(Prediction.student_id.in_(student_ids), Prediction.is_latest == True)
        .all()
    )
    pred_by_sid = {p.student_id: p for p in preds}

    intervs = db.query(Intervention).filter(Intervention.student_id.in_(student_ids)).all()

    risk_counts = {"LOW": 0, "MEDIUM": 0, "HIGH": 0}
    dept_stats: Dict[str, Dict[str, Any]] = {}
    high_risk_list: List[Dict[str, Any]] = []

    att_vals, gpa_vals, mark_vals = [], [], []
    for stu in students:
        rec = rec_by_sid.get(stu.id)
        pred = pred_by_sid.get(stu.id)
        dept_name = stu.department.name if stu.department else "Unknown"
        d_entry = dept_stats.setdefault(
            dept_name,
            {"department": dept_name, "students": 0, "high_risk": 0, "gpa_sum": 0.0, "att_sum": 0.0},
        )
        d_entry["students"] += 1

        if rec:
            att_vals.append(rec.attendance_percentage)
            gpa_vals.append(rec.current_semester_gpa)
            avg_m = (rec.quiz_average + rec.assignment_average + rec.midterm_marks) / 3.0
            mark_vals.append(avg_m)
            d_entry["gpa_sum"] += rec.current_semester_gpa
            d_entry["att_sum"] += rec.attendance_percentage

        if pred:
            risk_counts[pred.risk_category] = risk_counts.get(pred.risk_category, 0) + 1
            if pred.risk_category == "HIGH":
                d_entry["high_risk"] += 1
                high_risk_list.append(
                    {
                        "student_code": stu.student_code,
                        "full_name": stu.full_name,
                        "department": dept_name,
                        "semester": stu.current_semester,
                        "attendance": round(rec.attendance_percentage, 1) if rec else 0.0,
                        "gpa": round(rec.current_semester_gpa, 2) if rec else 0.0,
                        "confidence": round(pred.calibrated_confidence * 100, 1),
                    }
                )

    interv_counts = {"PENDING": 0, "IN_PROGRESS": 0, "COMPLETED": 0}
    for iv in intervs:
        interv_counts[iv.status] = interv_counts.get(iv.status, 0) + 1

    dept_breakdown = [
        {
            "department": d["department"],
            "students": d["students"],
            "high_risk": d["high_risk"],
            "avg_gpa": round(d["gpa_sum"] / d["students"], 2) if d["students"] else 0.0,
            "avg_attendance": round(d["att_sum"] / d["students"], 1) if d["students"] else 0.0,
        }
        for d in dept_stats.values()
    ]

    avg_att = round(sum(att_vals) / len(att_vals), 1) if att_vals else 0.0
    avg_gpa = round(sum(gpa_vals) / len(gpa_vals), 2) if gpa_vals else 0.0
    avg_marks = round(sum(mark_vals) / len(mark_vals), 1) if mark_vals else 0.0

    findings = [
        f"Evaluated {len(students)} active students for Academic Year {academic_year}: "
        f"{risk_counts['HIGH']} High Risk, {risk_counts['MEDIUM']} Medium Risk, and {risk_counts['LOW']} Low Risk.",
        f"Cohort average attendance is {avg_att}%, average assessment score is {avg_marks}%, and mean current GPA is {avg_gpa}.",
        f"Active support pipeline tracks {interv_counts['PENDING']} pending, {interv_counts['IN_PROGRESS']} in-progress, "
        f"and {interv_counts['COMPLETED']} completed academic interventions.",
        "Note: AI risk indicators serve strictly as faculty decision-support signals and are not automated academic penalties.",
    ]

    return {
        "total_students": len(students),
        "average_attendance": avg_att,
        "average_gpa": avg_gpa,
        "average_marks": avg_marks,
        "risk_counts": risk_counts,
        "interventions": interv_counts,
        "department_breakdown": dept_breakdown,
        "high_risk_students": sorted(high_risk_list, key=lambda x: x["confidence"], reverse=True)[:15],
        "findings": findings,
    }


def render_report_csv(
    university_name: str,
    academic_year: str,
    report_title: str,
    summary: Dict[str, Any],
) -> bytes:
    """Export report summary and high-risk student roster as UTF-8 CSV."""
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["University", university_name])
    writer.writerow(["Report Title", report_title])
    writer.writerow(["Academic Year", academic_year])
    writer.writerow(["Generated At (UTC)", datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")])
    writer.writerow([])
    writer.writerow(["Metric", "Value"])
    writer.writerow(["Total Active Students", summary["total_students"]])
    writer.writerow(["Average Attendance (%)", summary["average_attendance"]])
    writer.writerow(["Average Assessment Marks (%)", summary["average_marks"]])
    writer.writerow(["Average Current GPA", summary["average_gpa"]])
    writer.writerow(["High Risk Count", summary["risk_counts"]["HIGH"]])
    writer.writerow(["Medium Risk Count", summary["risk_counts"]["MEDIUM"]])
    writer.writerow(["Low Risk Count", summary["risk_counts"]["LOW"]])
    writer.writerow([])
    writer.writerow(["Department Breakdown"])
    writer.writerow(["Department", "Students", "High Risk", "Avg GPA", "Avg Attendance (%)"])
    for d in summary.get("department_breakdown", []):
        writer.writerow([d["department"], d["students"], d["high_risk"], d["avg_gpa"], d["avg_attendance"]])
    writer.writerow([])
    writer.writerow(["Priority Students Flagged for Teacher Review"])
    writer.writerow(["Student ID", "Full Name", "Department", "Semester", "Attendance (%)", "GPA", "Confidence (%)"])
    for s in summary.get("high_risk_students", []):
        writer.writerow([s["student_code"], s["full_name"], s["department"], s["semester"], s["attendance"], s["gpa"], s["confidence"]])
    return output.getvalue().encode("utf-8")


def render_report_pdf(
    university_name: str,
    academic_year: str,
    report_title: str,
    summary: Dict[str, Any],
) -> bytes:
    """Render an institutional multi-section PDF report using ReportLab."""
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        rightMargin=0.65 * inch,
        leftMargin=0.65 * inch,
        topMargin=0.65 * inch,
        bottomMargin=0.65 * inch,
    )
    styles = getSampleStyleSheet()
    navy = colors.HexColor("#0F2547")
    slate = colors.HexColor("#334155")
    light_bg = colors.HexColor("#F1F5F9")

    title_style = ParagraphStyle("EduTitle", parent=styles["Heading1"], textColor=navy, fontSize=18, spaceAfter=4)
    subtitle_style = ParagraphStyle("EduSub", parent=styles["Normal"], textColor=slate, fontSize=10, spaceAfter=12)
    section_style = ParagraphStyle("EduSec", parent=styles["Heading2"], textColor=navy, fontSize=13, spaceBefore=12, spaceAfter=6)
    body_style = ParagraphStyle("EduBody", parent=styles["Normal"], textColor=slate, fontSize=9.5, leading=13)

    story = [
        Paragraph(university_name, subtitle_style),
        Paragraph(report_title, title_style),
        Paragraph(
            f"Academic Year: {academic_year} &nbsp;|&nbsp; Generated: "
            f"{datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')} &nbsp;|&nbsp; EduPredict AI",
            subtitle_style,
        ),
        Paragraph("Executive Statistical Summary", section_style),
    ]

    kpi_data = [
        ["Metric", "Value", "Metric", "Value"],
        ["Total Students", str(summary["total_students"]), "High Risk Students", str(summary["risk_counts"]["HIGH"])],
        ["Average Attendance", f"{summary['average_attendance']}%", "Medium Risk Students", str(summary["risk_counts"]["MEDIUM"])],
        ["Average GPA", str(summary["average_gpa"]), "Low Risk Students", str(summary["risk_counts"]["LOW"])],
        ["Average Assessment", f"{summary['average_marks']}%", "Completed Interventions", str(summary["interventions"]["COMPLETED"])],
    ]
    kpi_table = Table(kpi_data, colWidths=[1.8 * inch, 1.5 * inch, 1.8 * inch, 1.5 * inch])
    kpi_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), navy),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("BACKGROUND", (0, 1), (-1, -1), light_bg),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                ("PADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    story.append(kpi_table)
    story.append(Spacer(1, 10))

    story.append(Paragraph("Key Analytical Findings", section_style))
    for finding in summary.get("findings", []):
        story.append(Paragraph(f"&bull; {finding}", body_style))
        story.append(Spacer(1, 4))

    dept_rows = summary.get("department_breakdown", [])
    if dept_rows:
        story.append(Paragraph("Department Performance Breakdown", section_style))
        d_table_data = [["Department", "Students", "High Risk", "Avg GPA", "Avg Attendance"]]
        for d in dept_rows:
            d_table_data.append(
                [d["department"], str(d["students"]), str(d["high_risk"]), str(d["avg_gpa"]), f"{d['avg_attendance']}%"]
            )
        d_table = Table(d_table_data, colWidths=[2.3 * inch, 1.0 * inch, 1.0 * inch, 1.1 * inch, 1.2 * inch])
        d_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), navy),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, light_bg]),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                    ("PADDING", (0, 0), (-1, -1), 5),
                ]
            )
        )
        story.append(d_table)

    hr_rows = summary.get("high_risk_students", [])
    if hr_rows:
        story.append(Paragraph("Students Flagged for Priority Academic Support", section_style))
        h_table_data = [["Student ID", "Name", "Department", "Sem", "Attendance", "GPA", "Confidence"]]
        for s in hr_rows:
            h_table_data.append(
                [
                    s["student_code"],
                    s["full_name"],
                    s["department"],
                    str(s["semester"]),
                    f"{s['attendance']}%",
                    str(s["gpa"]),
                    f"{s['confidence']}%",
                ]
            )
        h_table = Table(
            h_table_data,
            colWidths=[1.05 * inch, 1.45 * inch, 1.45 * inch, 0.45 * inch, 0.8 * inch, 0.6 * inch, 0.8 * inch],
        )
        h_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), navy),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, -1), 8),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, light_bg]),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                    ("PADDING", (0, 0), (-1, -1), 4),
                ]
            )
        )
        story.append(h_table)

    doc.build(story)
    return buffer.getvalue()
