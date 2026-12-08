"""Institutional CSV and PDF Reports generation and download endpoints."""
from typing import List

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.core.security import log_audit, require_roles
from app.database.session import get_db
from app.models.entities import GeneratedReport, User
from app.schemas.schemas import ReportGenerateRequest, ReportOut
from app.services.report_service import compute_report_summary, render_report_csv, render_report_pdf

router = APIRouter(prefix="/api/reports", tags=["Reports"])


@router.get("", response_model=List[ReportOut])
def list_reports(
    current_user: User = Depends(require_roles("ADMIN", "TEACHER")),
    db: Session = Depends(get_db),
):
    reports = db.query(GeneratedReport).order_by(GeneratedReport.created_at.desc()).limit(50).all()
    return [
        ReportOut(
            id=r.id,
            university_name=r.university_name,
            academic_year=r.academic_year,
            department_filter=r.department_filter,
            report_title=r.report_title,
            report_format=r.report_format,
            summary_json=r.summary_json,
            created_at=r.created_at,
        )
        for r in reports
    ]


@router.post("/generate", response_model=ReportOut)
def generate_report(
    payload: ReportGenerateRequest,
    request: Request,
    current_user: User = Depends(require_roles("ADMIN", "TEACHER")),
    db: Session = Depends(get_db),
):
    summary = compute_report_summary(
        db,
        academic_year=payload.academic_year.strip(),
        department_code=payload.department_code or None,
    )
    report = GeneratedReport(
        generated_by_user_id=current_user.id,
        university_name=payload.university_name.strip(),
        academic_year=payload.academic_year.strip(),
        department_filter=payload.department_code or None,
        report_title=payload.report_title.strip(),
        report_format=payload.report_format,
        summary_json=summary,
    )
    db.add(report)
    log_audit(
        db,
        action="REPORT_GENERATE",
        resource_type="REPORT",
        user_id=current_user.id,
        details={"title": payload.report_title, "format": payload.report_format},
        request=request,
    )
    db.commit()
    db.refresh(report)
    return ReportOut(
        id=report.id,
        university_name=report.university_name,
        academic_year=report.academic_year,
        department_filter=report.department_filter,
        report_title=report.report_title,
        report_format=report.report_format,
        summary_json=report.summary_json,
        created_at=report.created_at,
    )


@router.get("/{report_id}/download")
def download_report(
    report_id: int,
    format_override: str | None = None,
    current_user: User = Depends(require_roles("ADMIN", "TEACHER")),
    db: Session = Depends(get_db),
):
    report = db.query(GeneratedReport).filter(GeneratedReport.id == report_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Report not found.")

    fmt = (format_override or report.report_format).upper()
    safe_slug = "".join(c if c.isalnum() else "_" for c in report.report_title.lower()).strip("_")[:40]

    if fmt == "CSV":
        content = render_report_csv(
            university_name=report.university_name,
            academic_year=report.academic_year,
            report_title=report.report_title,
            summary=report.summary_json,
        )
        return Response(
            content=content,
            media_type="text/csv; charset=utf-8",
            headers={"Content-Disposition": f'attachment; filename="{safe_slug}_report.csv"'},
        )

    content = render_report_pdf(
        university_name=report.university_name,
        academic_year=report.academic_year,
        report_title=report.report_title,
        summary=report.summary_json,
    )
    return Response(
        content=content,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{safe_slug}_report.pdf"'},
    )
