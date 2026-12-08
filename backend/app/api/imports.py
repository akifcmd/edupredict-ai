"""Admin CSV Data Import System: preview, column mapping, validation, duplicate check, and import."""
import csv
from datetime import date
import io
import json
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import log_audit, require_roles
from app.database.session import get_db
from app.models.entities import AcademicRecord, Department, ImportBatch, Semester, Student, User
from app.services.prediction_service import generate_and_save_student_prediction

router = APIRouter(prefix="/api/imports", tags=["Data Imports"])

REQUIRED_FIELDS = [
    "student_code",
    "full_name",
    "email",
    "department_code",
    "semester",
    "attendance_percentage",
    "quiz_average",
    "assignment_average",
    "midterm_marks",
    "previous_semester_gpa",
    "current_semester_gpa",
]

OPTIONAL_FIELDS = ["degree_program", "academic_year", "participation_score", "final_marks"]


def _suggest_mapping(headers: List[str]) -> Dict[str, str]:
    normalized = {h.strip().lower().replace(" ", "_"): h for h in headers}
    aliases = {
        "student_code": ["student_code", "student_id", "id", "roll_no"],
        "full_name": ["full_name", "name", "student_name"],
        "email": ["email", "student_email"],
        "department_code": ["department_code", "department", "dept", "dept_code"],
        "semester": ["semester", "current_semester", "sem"],
        "attendance_percentage": ["attendance_percentage", "attendance", "attendance_pct"],
        "quiz_average": ["quiz_average", "quiz_avg", "quiz_marks", "quiz"],
        "assignment_average": ["assignment_average", "assignment_avg", "assignment_marks", "assignments"],
        "midterm_marks": ["midterm_marks", "midterm", "midterm_score"],
        "previous_semester_gpa": ["previous_semester_gpa", "previous_gpa", "prev_gpa"],
        "current_semester_gpa": ["current_semester_gpa", "current_gpa", "gpa"],
        "degree_program": ["degree_program", "program"],
        "academic_year": ["academic_year", "year"],
        "participation_score": ["participation_score", "participation"],
        "final_marks": ["final_marks", "final"],
    }
    mapping: Dict[str, str] = {}
    for target, candidates in aliases.items():
        for c in candidates:
            if c in normalized:
                mapping[target] = normalized[c]
                break
    return mapping


def _parse_and_validate_rows(
    csv_text: str,
    mapping: Dict[str, str],
    db: Session,
) -> Dict[str, Any]:
    reader = csv.DictReader(io.StringIO(csv_text))
    headers = reader.fieldnames or []
    rows = list(reader)

    existing_codes = {c for (c,) in db.query(Student.student_code).all()}
    existing_emails = {e.lower() for (e,) in db.query(Student.email).all()}
    valid_depts = {d.code.upper(): d for d in db.query(Department).all()}

    seen_codes_in_csv = set()
    missing_value_counts: Dict[str, int] = {f: 0 for f in REQUIRED_FIELDS}
    preview_rows: List[Dict[str, Any]] = []
    errors: List[Dict[str, Any]] = []
    duplicates: List[Dict[str, Any]] = []
    valid_records: List[Dict[str, Any]] = []

    for idx, raw in enumerate(rows, start=2):
        row_errors: List[str] = []
        mapped: Dict[str, Any] = {}

        for field in REQUIRED_FIELDS + OPTIONAL_FIELDS:
            src_col = mapping.get(field)
            val = raw.get(src_col, "").strip() if (src_col and raw.get(src_col) is not None) else ""
            if field in REQUIRED_FIELDS and val == "":
                missing_value_counts[field] += 1
                row_errors.append(f"Missing required field '{field}'")
            mapped[field] = val

        code = mapped.get("student_code", "")
        email = mapped.get("email", "").lower()
        dept_code = mapped.get("department_code", "").upper()

        is_duplicate = False
        if code and (code in existing_codes or code in seen_codes_in_csv):
            is_duplicate = True
            duplicates.append({"row": idx, "student_code": code, "reason": "Duplicate student_code"})
        elif email and email in existing_emails:
            is_duplicate = True
            duplicates.append({"row": idx, "student_code": code, "reason": "Email already exists in database"})

        if code:
            seen_codes_in_csv.add(code)

        if dept_code and dept_code not in valid_depts:
            row_errors.append(f"Unknown department code '{dept_code}' (available: {', '.join(valid_depts.keys())})")

        # Numeric range validation
        numeric_specs = [
            ("semester", 1, 12, int),
            ("attendance_percentage", 0, 100, float),
            ("quiz_average", 0, 100, float),
            ("assignment_average", 0, 100, float),
            ("midterm_marks", 0, 100, float),
            ("previous_semester_gpa", 0, 4.0, float),
            ("current_semester_gpa", 0, 4.0, float),
        ]
        parsed_nums: Dict[str, Any] = {}
        for nf, lo, hi, caster in numeric_specs:
            val_str = mapped.get(nf, "")
            if val_str != "":
                try:
                    num = caster(val_str)
                    if num < lo or num > hi:
                        row_errors.append(f"'{nf}' value {num} out of range [{lo}, {hi}]")
                    parsed_nums[nf] = num
                except ValueError:
                    row_errors.append(f"'{nf}' must be numeric (got '{val_str}')")

        part_val = 75.0
        if mapped.get("participation_score"):
            try:
                part_val = max(0.0, min(100.0, float(mapped["participation_score"])))
            except ValueError:
                row_errors.append("'participation_score' must be numeric")

        status_flag = "VALID"
        if row_errors:
            status_flag = "ERROR"
            errors.append({"row": idx, "student_code": code or f"Row {idx}", "errors": row_errors})
        elif is_duplicate:
            status_flag = "DUPLICATE"

        row_obj = {
            "row_number": idx,
            "student_code": code,
            "full_name": mapped.get("full_name", ""),
            "email": email,
            "department_code": dept_code,
            "semester": parsed_nums.get("semester"),
            "attendance_percentage": parsed_nums.get("attendance_percentage"),
            "quiz_average": parsed_nums.get("quiz_average"),
            "assignment_average": parsed_nums.get("assignment_average"),
            "midterm_marks": parsed_nums.get("midterm_marks"),
            "previous_semester_gpa": parsed_nums.get("previous_semester_gpa"),
            "current_semester_gpa": parsed_nums.get("current_semester_gpa"),
            "degree_program": mapped.get("degree_program") or f"B.S. {dept_code}",
            "academic_year": mapped.get("academic_year") or "2026-2027",
            "participation_score": part_val,
            "status": status_flag,
            "errors": row_errors,
        }
        if len(preview_rows) < 50:
            preview_rows.append(row_obj)
        if status_flag == "VALID":
            valid_records.append(row_obj)

    return {
        "headers": headers,
        "suggested_mapping": mapping,
        "total_rows": len(rows),
        "valid_count": len(valid_records),
        "duplicate_count": len(duplicates),
        "error_count": len(errors),
        "missing_value_report": {k: v for k, v in missing_value_counts.items() if v > 0},
        "duplicates": duplicates[:30],
        "errors": errors[:30],
        "preview_rows": preview_rows,
        "valid_records": valid_records,
    }


@router.post("/preview")
async def preview_csv_import(
    file: UploadFile = File(...),
    column_mapping_json: Optional[str] = Form(default=None),
    current_user: User = Depends(require_roles("ADMIN")),
    db: Session = Depends(get_db),
):
    if not file.filename or not file.filename.lower().endswith(".csv"):
        raise HTTPException(status_code=400, detail="Only .csv files are accepted.")

    raw_bytes = await file.read()
    if len(raw_bytes) > settings.MAX_CSV_UPLOAD_MB * 1024 * 1024:
        raise HTTPException(status_code=400, detail=f"CSV exceeds {settings.MAX_CSV_UPLOAD_MB} MB limit.")

    try:
        csv_text = raw_bytes.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise HTTPException(status_code=400, detail="CSV file must be UTF-8 encoded.")

    reader = csv.DictReader(io.StringIO(csv_text))
    headers = reader.fieldnames or []
    if not headers:
        raise HTTPException(status_code=400, detail="CSV file has no header row.")

    if column_mapping_json:
        try:
            mapping = json.loads(column_mapping_json)
        except json.JSONDecodeError:
            raise HTTPException(status_code=400, detail="Invalid column_mapping_json payload.")
    else:
        mapping = _suggest_mapping(headers)

    result = _parse_and_validate_rows(csv_text, mapping, db)
    result.pop("valid_records", None)
    return result


@router.post("/confirm")
async def confirm_csv_import(
    request: Request,
    file: UploadFile = File(...),
    column_mapping_json: Optional[str] = Form(default=None),
    current_user: User = Depends(require_roles("ADMIN")),
    db: Session = Depends(get_db),
):
    """Persist validated non-duplicate rows inside a transaction; never overwrite existing records silently."""
    if not file.filename or not file.filename.lower().endswith(".csv"):
        raise HTTPException(status_code=400, detail="Only .csv files are accepted.")

    raw_bytes = await file.read()
    if len(raw_bytes) > settings.MAX_CSV_UPLOAD_MB * 1024 * 1024:
        raise HTTPException(status_code=400, detail=f"CSV exceeds {settings.MAX_CSV_UPLOAD_MB} MB limit.")

    csv_text = raw_bytes.decode("utf-8-sig")
    reader = csv.DictReader(io.StringIO(csv_text))
    headers = reader.fieldnames or []
    mapping = json.loads(column_mapping_json) if column_mapping_json else _suggest_mapping(headers)

    parsed = _parse_and_validate_rows(csv_text, mapping, db)
    valid_records = parsed["valid_records"]

    dept_map = {d.code.upper(): d for d in db.query(Department).all()}
    active_sem = db.query(Semester).filter(Semester.is_active == True).first() or db.query(Semester).first()
    if not active_sem:
        raise HTTPException(status_code=400, detail="No semester configured.")

    imported_count = 0
    for rec in valid_records:
        dept = dept_map[rec["department_code"]]
        stu = Student(
            student_code=rec["student_code"],
            full_name=rec["full_name"],
            email=rec["email"],
            department_id=dept.id,
            degree_program=rec["degree_program"],
            current_semester=rec["semester"],
            academic_year=rec["academic_year"],
            enrollment_date=date.today(),
            is_active=True,
        )
        db.add(stu)
        db.flush()

        trend = round(rec["midterm_marks"] - ((rec["quiz_average"] + rec["assignment_average"]) / 2.0), 2)
        acad = AcademicRecord(
            student_id=stu.id,
            semester_id=active_sem.id,
            attendance_percentage=rec["attendance_percentage"],
            quiz_average=rec["quiz_average"],
            assignment_average=rec["assignment_average"],
            midterm_marks=rec["midterm_marks"],
            previous_semester_gpa=rec["previous_semester_gpa"],
            current_semester_gpa=rec["current_semester_gpa"],
            participation_score=rec["participation_score"],
            performance_trend=trend,
            is_current=True,
        )
        db.add(acad)
        db.flush()
        generate_and_save_student_prediction(db, student=stu, academic_record=acad, notify_on_high_risk=False)
        imported_count += 1

    skipped = parsed["total_rows"] - imported_count
    status_str = "COMPLETED" if parsed["error_count"] == 0 and skipped == 0 else ("PARTIAL" if imported_count > 0 else "FAILED")

    batch = ImportBatch(
        uploaded_by_user_id=current_user.id,
        filename=file.filename,
        total_rows=parsed["total_rows"],
        imported_rows=imported_count,
        skipped_rows=skipped,
        error_count=parsed["error_count"],
        status=status_str,
        summary_json={
            "duplicates": parsed["duplicate_count"],
            "errors": parsed["errors"][:15],
        },
    )
    db.add(batch)
    log_audit(
        db,
        action="CSV_IMPORT",
        resource_type="IMPORT_BATCH",
        user_id=current_user.id,
        details={"filename": file.filename, "imported": imported_count, "skipped": skipped},
        request=request,
    )
    db.commit()

    return {
        "batch_id": batch.id,
        "status": status_str,
        "total_rows": parsed["total_rows"],
        "imported_rows": imported_count,
        "skipped_rows": skipped,
        "duplicate_count": parsed["duplicate_count"],
        "error_count": parsed["error_count"],
        "errors": parsed["errors"],
    }


@router.get("/history")
def list_import_history(
    current_user: User = Depends(require_roles("ADMIN")),
    db: Session = Depends(get_db),
):
    batches = db.query(ImportBatch).order_by(ImportBatch.created_at.desc()).limit(30).all()
    return [
        {
            "id": b.id,
            "filename": b.filename,
            "uploaded_by": b.uploaded_by.full_name if b.uploaded_by else "Admin",
            "total_rows": b.total_rows,
            "imported_rows": b.imported_rows,
            "skipped_rows": b.skipped_rows,
            "error_count": b.error_count,
            "status": b.status,
            "summary_json": b.summary_json,
            "created_at": b.created_at.isoformat(),
        }
        for b in batches
    ]
