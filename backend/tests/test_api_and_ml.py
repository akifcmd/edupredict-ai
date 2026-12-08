"""End-to-end automated test suite for EduPredict AI backend & ML engine."""
import io
from fastapi.testclient import TestClient
from tests.conftest import get_auth_headers


def test_health_check(client: TestClient):
    res = client.get("/api/health")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ok"
    assert body["database_connected"] is True


def test_authentication_and_password_reset_flow(client: TestClient):
    # Invalid password fails
    bad = client.post("/api/auth/login", json={"email": "admin@edupredict.edu", "password": "wrong"})
    assert bad.status_code == 401

    # Unauthenticated request without cookies or token fails
    client.cookies.clear()
    unauth = client.get("/api/students")
    assert unauth.status_code == 401

    # Valid login sets cookie + returns token
    headers = get_auth_headers(client, "admin@edupredict.edu", "Admin@12345")
    me = client.get("/api/auth/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["role"] == "ADMIN"

    # Logout clears cookie
    out = client.post("/api/auth/logout", headers=headers)
    assert out.status_code == 200
    assert client.get("/api/students").status_code == 401

    # Password reset flow on a student account
    req = client.post("/api/auth/forgot-password", json={"email": "ayesha.siddiqui@edupredict.edu"})
    assert req.status_code == 200
    token = req.json().get("dev_reset_token")
    assert token

    rst = client.post(
        "/api/auth/reset-password",
        json={"token": token, "new_password": "NewStudentPassword@99"},
    )
    assert rst.status_code == 200
    new_login = client.post(
        "/api/auth/login",
        json={"email": "ayesha.siddiqui@edupredict.edu", "password": "NewStudentPassword@99"},
    )
    assert new_login.status_code == 200


def test_role_permissions_and_student_privacy(client: TestClient):
    student_headers = get_auth_headers(client, "ali.raza@edupredict.edu", "Student@12345")
    me = client.get("/api/auth/me", headers=student_headers).json()
    assert me["role"] == "STUDENT"
    own_id = me["student_id"]

    # Student can list only their own record
    stu_list = client.get("/api/students", headers=student_headers)
    assert stu_list.status_code == 200
    assert len(stu_list.json()) == 1
    assert stu_list.json()[0]["id"] == own_id

    # Student can view their own detail
    own_detail = client.get(f"/api/students/{own_id}", headers=student_headers)
    assert own_detail.status_code == 200

    # Student CANNOT view another student's private record
    other_id = own_id + 1
    forbidden_detail = client.get(f"/api/students/{other_id}", headers=student_headers)
    assert forbidden_detail.status_code == 403

    # Student CANNOT create students, run predictions, or generate reports
    assert client.post("/api/predictions/batch", headers=student_headers).status_code == 403
    assert (
        client.post(
            "/api/reports/generate",
            headers=student_headers,
            json={"university_name": "X", "academic_year": "2026-2027", "report_title": "Test"},
        ).status_code
        == 403
    )


def test_student_crud_and_auto_prediction(client: TestClient):
    admin_headers = get_auth_headers(client, "admin@edupredict.edu", "Admin@12345")

    create_payload = {
        "student_code": "STU-TEST-777",
        "full_name": "Test Student Alpha",
        "email": "test.alpha@edupredict.edu",
        "department_id": 1,
        "degree_program": "B.S. Computer Science",
        "current_semester": 4,
        "academic_year": "2026-2027",
        "enrollment_date": "2025-09-01",
        "attendance_percentage": 52.0,
        "quiz_average": 45.0,
        "assignment_average": 48.0,
        "midterm_marks": 40.0,
        "previous_semester_gpa": 1.9,
        "current_semester_gpa": 1.8,
        "participation_score": 50.0,
    }
    created = client.post("/api/students", json=create_payload, headers=admin_headers)
    assert created.status_code == 201, created.text
    stu = created.json()
    assert stu["latest_risk_category"] == "HIGH"
    sid = stu["id"]

    # Update to strong performance -> risk should drop
    updated = client.put(
        f"/api/students/{sid}",
        json={
            "attendance_percentage": 96.0,
            "quiz_average": 92.0,
            "assignment_average": 94.0,
            "midterm_marks": 91.0,
            "previous_semester_gpa": 3.8,
            "current_semester_gpa": 3.85,
        },
        headers=admin_headers,
    )
    assert updated.status_code == 200
    assert updated.json()["latest_risk_category"] == "LOW"

    # Soft deactivate
    deact = client.delete(f"/api/students/{sid}", headers=admin_headers)
    assert deact.status_code == 200


def test_ml_prediction_and_shap_explanations(client: TestClient):
    teacher_headers = get_auth_headers(client, "sarah.khan@edupredict.edu", "Teacher@12345")

    # Ad-hoc prediction
    res = client.post(
        "/api/predictions/generate",
        headers=teacher_headers,
        json={
            "attendance_percentage": 55.0,
            "quiz_average": 50.0,
            "assignment_average": 52.0,
            "midterm_marks": 44.0,
            "previous_semester_gpa": 2.0,
            "participation_score": 50.0,
            "save_to_db": False,
        },
    )
    assert res.status_code == 200
    pred = res.json()
    assert pred["risk_category"] == "HIGH"
    assert 0.0 <= pred["calibrated_confidence"] <= 1.0
    assert len(pred["explanations"]) == 8
    assert sum(e["relative_importance_pct"] for e in pred["explanations"]) > 98.0

    # List & inspect stored prediction + review
    preds = client.get("/api/predictions", headers=teacher_headers).json()
    assert len(preds) > 0
    pid = preds[0]["id"]

    exp = client.get(f"/api/predictions/{pid}/explanation", headers=teacher_headers)
    assert exp.status_code == 200
    assert len(exp.json()) == 8

    rev = client.post(
        f"/api/predictions/{pid}/review",
        headers=teacher_headers,
        json={"review_notes": "Reviewed during faculty advising."},
    )
    assert rev.status_code == 200
    assert rev.json()["reviewed_at"] is not None


def test_csv_import_validation_and_duplicate_protection(client: TestClient):
    admin_headers = get_auth_headers(client, "admin@edupredict.edu", "Admin@12345")

    csv_content = "\n".join(
        [
            "student_code,full_name,email,department_code,semester,attendance_percentage,quiz_average,assignment_average,midterm_marks,previous_semester_gpa,current_semester_gpa",
            "STU-2026-001,Duplicate Student,dup@edupredict.edu,CS,4,80,75,78,72,3.0,3.1",
            "STU-CSV-101,Valid CSV Student,csv101@edupredict.edu,SE,3,85,80,82,78,3.2,3.3",
            "STU-CSV-BAD,Bad Row,bad@edupredict.edu,CS,3,150,80,82,78,3.2,3.3",
        ]
    )

    preview = client.post(
        "/api/imports/preview",
        headers=admin_headers,
        files={"file": ("cohort.csv", io.BytesIO(csv_content.encode("utf-8")), "text/csv")},
    )
    assert preview.status_code == 200
    pdata = preview.json()
    assert pdata["total_rows"] == 3
    assert pdata["valid_count"] == 1
    assert pdata["duplicate_count"] == 1
    assert pdata["error_count"] == 1

    confirm = client.post(
        "/api/imports/confirm",
        headers=admin_headers,
        files={"file": ("cohort.csv", io.BytesIO(csv_content.encode("utf-8")), "text/csv")},
    )
    assert confirm.status_code == 200
    cdata = confirm.json()
    assert cdata["imported_rows"] == 1
    assert cdata["skipped_rows"] == 2


def test_interventions_analytics_and_reports(client: TestClient):
    teacher_headers = get_auth_headers(client, "sarah.khan@edupredict.edu", "Teacher@12345")
    admin_headers = get_auth_headers(client, "admin@edupredict.edu", "Admin@12345")

    students = client.get("/api/students", headers=teacher_headers).json()
    target_sid = students[0]["id"]

    iv = client.post(
        "/api/interventions",
        headers=teacher_headers,
        json={
            "student_id": target_sid,
            "category": "Extra tutoring",
            "title": "Midterm Quantitative Support",
            "description": "Two weekly tutoring sessions.",
            "due_date": "2027-02-15",
        },
    )
    assert iv.status_code == 201
    iv_id = iv.json()["id"]

    upd = client.put(
        f"/api/interventions/{iv_id}",
        headers=teacher_headers,
        json={"status": "IN_PROGRESS", "progress_notes": "Student attended first session."},
    )
    assert upd.status_code == 200
    assert upd.json()["status"] == "IN_PROGRESS"
    assert len(upd.json()["updates"]) >= 2

    # Analytics endpoints
    assert client.get("/api/analytics/overview", headers=admin_headers).status_code == 200
    assert client.get("/api/analytics/performance", headers=admin_headers).status_code == 200
    assert client.get("/api/analytics/risk-distribution", headers=admin_headers).status_code == 200
    model_perf = client.get("/api/analytics/model-performance", headers=admin_headers)
    assert model_perf.status_code == 200
    assert model_perf.json()["active_model"]["recall_high_risk"] > 0.7

    # Report generation + PDF/CSV download
    rep = client.post(
        "/api/reports/generate",
        headers=admin_headers,
        json={
            "university_name": "Apex Institute of Technology",
            "academic_year": "2026-2027",
            "report_title": "Test Semester Risk Audit",
            "report_format": "PDF",
        },
    )
    assert rep.status_code == 200
    rep_id = rep.json()["id"]

    pdf_res = client.get(f"/api/reports/{rep_id}/download?format_override=PDF", headers=admin_headers)
    assert pdf_res.status_code == 200
    assert pdf_res.content.startswith(b"%PDF")

    csv_res = client.get(f"/api/reports/{rep_id}/download?format_override=CSV", headers=admin_headers)
    assert csv_res.status_code == 200
    assert b"Apex Institute of Technology" in csv_res.content
