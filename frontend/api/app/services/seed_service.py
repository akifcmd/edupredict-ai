"""Development database seed service (synthetic demo data only)."""
from datetime import date, datetime, timedelta, timezone
import random
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.models.entities import (
    AcademicRecord,
    AssessmentRecord,
    AttendanceRecord,
    Department,
    Intervention,
    InterventionUpdate,
    Semester,
    Student,
    SystemSetting,
    Teacher,
    User,
)
from app.services.prediction_service import ensure_model_version_in_db, generate_and_save_student_prediction


DEMO_STUDENTS = [
    ("STU-2026-001", "Ali Raza", "ali.raza@edupredict.edu", "CS", 5, 58.0, 52.0, 55.0, 48.0, 2.15, 2.02, 54.0),
    ("STU-2026-002", "Ayesha Siddiqui", "ayesha.siddiqui@edupredict.edu", "CS", 5, 92.0, 88.0, 91.0, 86.0, 3.65, 3.74, 90.0),
    ("STU-2026-003", "Bilal Ahmed", "bilal.ahmed@edupredict.edu", "SE", 4, 72.0, 66.0, 69.0, 61.0, 2.75, 2.64, 68.0),
    ("STU-2026-004", "Fatima Noor", "fatima.noor@edupredict.edu", "DS", 6, 95.0, 91.0, 94.0, 89.0, 3.82, 3.88, 93.0),
    ("STU-2026-005", "Hamza Tariq", "hamza.tariq@edupredict.edu", "EE", 3, 52.0, 46.0, 49.0, 42.0, 1.95, 1.78, 45.0),
    ("STU-2026-006", "Zainab Malik", "zainab.malik@edupredict.edu", "BBA", 4, 83.0, 77.0, 80.0, 74.0, 3.18, 3.22, 82.0),
    ("STU-2026-007", "Usman Ghani", "usman.ghani@edupredict.edu", "CS", 7, 64.0, 58.0, 60.0, 51.0, 2.38, 2.20, 60.0),
    ("STU-2026-008", "Hira Shah", "hira.shah@edupredict.edu", "SE", 6, 89.0, 84.0, 87.0, 83.0, 3.50, 3.58, 88.0),
    ("STU-2026-009", "Saad Mahmood", "saad.mahmood@edupredict.edu", "DS", 2, 61.0, 59.0, 63.0, 54.0, 2.40, 2.25, 58.0),
    ("STU-2026-010", "Mariam Javed", "mariam.javed@edupredict.edu", "EE", 5, 76.0, 71.0, 73.0, 65.0, 2.92, 2.86, 74.0),
    ("STU-2026-011", "Danish Iqbal", "danish.iqbal@edupredict.edu", "BBA", 3, 55.0, 50.0, 54.0, 46.0, 2.05, 1.92, 52.0),
    ("STU-2026-012", "Sanaullah Khan", "sanaullah.khan@edupredict.edu", "CS", 4, 86.0, 81.0, 84.0, 79.0, 3.35, 3.42, 85.0),
    ("STU-2026-013", "Nadia Qureshi", "nadia.qureshi@edupredict.edu", "SE", 2, 74.0, 68.0, 71.0, 64.0, 2.80, 2.75, 70.0),
    ("STU-2026-014", "Taha Zubair", "taha.zubair@edupredict.edu", "DS", 5, 49.0, 44.0, 47.0, 39.0, 1.88, 1.65, 42.0),
    ("STU-2026-015", "Laiba Aslam", "laiba.aslam@edupredict.edu", "CS", 6, 91.0, 86.0, 89.0, 85.0, 3.60, 3.68, 91.0),
    ("STU-2026-016", "Hassan Raza", "hassan.raza@edupredict.edu", "EE", 7, 68.0, 63.0, 66.0, 58.0, 2.60, 2.48, 65.0),
    ("STU-2026-017", "Amina Farooq", "amina.farooq@edupredict.edu", "BBA", 5, 88.0, 83.0, 85.0, 80.0, 3.42, 3.49, 86.0),
    ("STU-2026-018", "Fawad Hussain", "fawad.hussain@edupredict.edu", "SE", 3, 59.0, 54.0, 57.0, 49.0, 2.22, 2.08, 55.0),
    ("STU-2026-019", "Iqra Nawaz", "iqra.nawaz@edupredict.edu", "DS", 4, 80.0, 75.0, 78.0, 72.0, 3.12, 3.16, 79.0),
    ("STU-2026-020", "Kamran Akmal", "kamran.akmal@edupredict.edu", "CS", 2, 66.0, 61.0, 64.0, 57.0, 2.55, 2.44, 62.0),
    ("STU-2026-021", "Mehwish Hayat", "mehwish.hayat@edupredict.edu", "BBA", 6, 93.0, 89.0, 92.0, 88.0, 3.75, 3.81, 92.0),
    ("STU-2026-022", "Waqas Younis", "waqas.younis@edupredict.edu", "EE", 4, 54.0, 48.0, 52.0, 44.0, 2.00, 1.85, 48.0),
    ("STU-2026-023", "Nimra Aziz", "nimra.aziz@edupredict.edu", "SE", 5, 84.0, 79.0, 82.0, 76.0, 3.28, 3.34, 83.0),
    ("STU-2026-024", "Shoaib Akhtar", "shoaib.akhtar@edupredict.edu", "CS", 8, 70.0, 65.0, 68.0, 60.0, 2.72, 2.66, 67.0),
    ("STU-2026-025", "Komal Rizwan", "komal.rizwan@edupredict.edu", "DS", 3, 87.0, 82.0, 85.0, 81.0, 3.45, 3.52, 86.0),
    ("STU-2026-026", "Imran Abbas", "imran.abbas@edupredict.edu", "EE", 6, 62.0, 57.0, 60.0, 52.0, 2.34, 2.21, 59.0),
    ("STU-2026-027", "Rida Batool", "rida.batool@edupredict.edu", "BBA", 2, 77.0, 72.0, 75.0, 69.0, 2.98, 2.95, 75.0),
    ("STU-2026-028", "Zeeshan Haider", "zeeshan.haider@edupredict.edu", "CS", 6, 56.0, 51.0, 53.0, 45.0, 2.10, 1.96, 50.0),
    ("STU-2026-029", "Mahnoor Baloch", "mahnoor.baloch@edupredict.edu", "SE", 7, 90.0, 85.0, 88.0, 84.0, 3.55, 3.62, 89.0),
    ("STU-2026-030", "Adnan Sami", "adnan.sami@edupredict.edu", "DS", 6, 73.0, 69.0, 70.0, 62.0, 2.78, 2.70, 71.0),
]

PROGRAM_MAP = {
    "CS": "B.S. Computer Science",
    "SE": "B.S. Software Engineering",
    "EE": "B.S. Electrical Engineering",
    "BBA": "B.B.A. Business Analytics",
    "DS": "B.S. Data Science",
}


def seed_development_data(db: Session) -> dict:
    """Populate development database with synthetic university records and real ML predictions."""
    if db.query(User).first() is not None:
        return {"seeded": False, "message": "Database already contains users; skipping seed."}

    rng = random.Random(42)

    # 1. System Settings
    defaults = {
        "university_name": "Apex Institute of Technology",
        "active_academic_year": "2026-2027",
        "high_risk_threshold": "0.55",
        "medium_risk_threshold": "0.30",
    }
    for k, v in defaults.items():
        db.add(SystemSetting(setting_key=k, setting_value=v))

    # 2. Departments
    dept_specs = [
        ("CS", "Computer Science", "Dr. Tariq Mehmood"),
        ("SE", "Software Engineering", "Dr. Nadia Hussain"),
        ("EE", "Electrical Engineering", "Dr. Kamran Siddiqui"),
        ("BBA", "Business Administration", "Dr. Farah Anwar"),
        ("DS", "Data Science & AI", "Dr. Salman Qadir"),
    ]
    dept_by_code = {}
    for code, name, head in dept_specs:
        d = Department(code=code, name=name, head_name=head)
        db.add(d)
        dept_by_code[code] = d
    db.flush()

    # 3. Semesters
    sem_prev_2 = Semester(
        name="Spring 2025",
        academic_year="2024-2025",
        term_number=2,
        is_active=False,
        start_date=date(2025, 1, 15),
        end_date=date(2025, 5, 30),
    )
    sem_prev_1 = Semester(
        name="Fall 2025",
        academic_year="2025-2026",
        term_number=1,
        is_active=False,
        start_date=date(2025, 9, 1),
        end_date=date(2026, 1, 15),
    )
    sem_curr = Semester(
        name="Fall 2026",
        academic_year="2026-2027",
        term_number=1,
        is_active=True,
        start_date=date(2026, 9, 1),
        end_date=date(2027, 1, 15),
    )
    db.add_all([sem_prev_2, sem_prev_1, sem_curr])
    db.flush()

    # 4. Users & Teachers
    admin_user = User(
        email="admin@edupredict.edu",
        full_name="Dr. Arshad Mahmood (Dean)",
        password_hash=hash_password("Admin@12345"),
        role="ADMIN",
        is_active=True,
    )
    db.add(admin_user)

    teacher_specs = [
        ("Dr. Sarah Khan", "sarah.khan@edupredict.edu", "FAC-101", "CS", "Associate Professor", "Machine Learning & Data Mining"),
        ("Prof. Omar Farooq", "omar.farooq@edupredict.edu", "FAC-102", "SE", "Assistant Professor", "Software Architecture"),
        ("Dr. Elena Rostova", "elena.rostova@edupredict.edu", "FAC-103", "DS", "Senior Lecturer", "Applied Statistics & AI"),
    ]
    teachers_by_dept = {}
    all_teachers = []
    for full_name, email, emp_code, dept_code, title, spec in teacher_specs:
        u = User(
            email=email,
            full_name=full_name,
            password_hash=hash_password("Teacher@12345"),
            role="TEACHER",
            is_active=True,
        )
        db.add(u)
        db.flush()
        t = Teacher(
            user_id=u.id,
            employee_code=emp_code,
            department_id=dept_by_code[dept_code].id,
            title=title,
            specialization=spec,
        )
        db.add(t)
        db.flush()
        teachers_by_dept[dept_code] = t
        all_teachers.append(t)

    # Ensure ML model version exists in DB
    ensure_model_version_in_db(db)

    # 5. Students + Historical & Current Records + Real ML Predictions
    created_students = []
    high_risk_preds = []
    for idx, row in enumerate(DEMO_STUDENTS):
        (
            code,
            name,
            email,
            dept_code,
            sem_num,
            att,
            quiz,
            assign,
            mid,
            prev_gpa,
            curr_gpa,
            part,
        ) = row

        # Give first 3 students portal logins (with Ali Raza as primary demo student)
        stu_user = None
        if idx < 3:
            stu_user = User(
                email=email,
                full_name=name,
                password_hash=hash_password("Student@12345"),
                role="STUDENT",
                is_active=True,
            )
            db.add(stu_user)
            db.flush()

        advisor = teachers_by_dept.get(dept_code) or all_teachers[idx % len(all_teachers)]
        stu = Student(
            user_id=stu_user.id if stu_user else None,
            student_code=code,
            full_name=name,
            email=email,
            department_id=dept_by_code[dept_code].id,
            advisor_teacher_id=advisor.id,
            degree_program=PROGRAM_MAP[dept_code],
            current_semester=sem_num,
            academic_year="2026-2027",
            enrollment_date=date(2024, 9, 1) if sem_num >= 4 else date(2025, 9, 1),
            is_active=True,
        )
        db.add(stu)
        db.flush()
        created_students.append(stu)

        # Historical semesters for trend charts
        hist_gpa_1 = round(min(4.0, max(1.2, prev_gpa + rng.uniform(-0.18, 0.22))), 2)
        db.add(
            AcademicRecord(
                student_id=stu.id,
                semester_id=sem_prev_2.id,
                attendance_percentage=round(min(100.0, max(45.0, att + rng.uniform(-4, 8))), 1),
                quiz_average=round(min(100.0, max(35.0, quiz + rng.uniform(-3, 7))), 1),
                assignment_average=round(min(100.0, max(35.0, assign + rng.uniform(-3, 7))), 1),
                midterm_marks=round(min(100.0, max(30.0, mid + rng.uniform(-4, 8))), 1),
                final_marks=round(min(100.0, max(35.0, mid + rng.uniform(-2, 10))), 1),
                previous_semester_gpa=round(min(4.0, max(1.3, hist_gpa_1 + 0.1)), 2),
                current_semester_gpa=hist_gpa_1,
                participation_score=round(min(100.0, max(40.0, part + 4)), 1),
                performance_trend=round(mid - ((quiz + assign) / 2.0), 2),
                is_current=False,
            )
        )
        db.add(
            AcademicRecord(
                student_id=stu.id,
                semester_id=sem_prev_1.id,
                attendance_percentage=round(min(100.0, max(45.0, att + rng.uniform(-2, 6))), 1),
                quiz_average=round(min(100.0, max(35.0, quiz + rng.uniform(-2, 6))), 1),
                assignment_average=round(min(100.0, max(35.0, assign + rng.uniform(-2, 6))), 1),
                midterm_marks=round(min(100.0, max(30.0, mid + rng.uniform(-2, 6))), 1),
                final_marks=round(min(100.0, max(35.0, mid + rng.uniform(0, 8))), 1),
                previous_semester_gpa=hist_gpa_1,
                current_semester_gpa=prev_gpa,
                participation_score=round(min(100.0, max(40.0, part + 2)), 1),
                performance_trend=round(mid - ((quiz + assign) / 2.0), 2),
                is_current=False,
            )
        )

        # Current semester record
        curr_rec = AcademicRecord(
            student_id=stu.id,
            semester_id=sem_curr.id,
            attendance_percentage=att,
            quiz_average=quiz,
            assignment_average=assign,
            midterm_marks=mid,
            final_marks=None,
            previous_semester_gpa=prev_gpa,
            current_semester_gpa=curr_gpa,
            participation_score=part,
            performance_trend=round(mid - ((quiz + assign) / 2.0), 2),
            is_current=True,
        )
        db.add(curr_rec)
        db.flush()

        # Attendance timeline snapshots (6 recent weeks)
        for w in range(6):
            rec_dt = date(2026, 10, 15) + timedelta(days=w * 7)
            status_val = "PRESENT" if rng.random() * 100 < att else ("LATE" if rng.random() < 0.3 else "ABSENT")
            db.add(
                AttendanceRecord(
                    student_id=stu.id,
                    semester_id=sem_curr.id,
                    record_date=rec_dt,
                    course_code=f"{dept_code}-{sem_num}01",
                    status=status_val,
                    percentage_snapshot=round(min(100.0, max(20.0, att + (5 - w) * (1.2 if att < 65 else -0.3))), 1),
                )
            )

        # Assessment timeline records
        assessments = [
            ("QUIZ", "Quiz 1: Core Foundations", quiz + rng.uniform(-4, 4), date(2026, 9, 20)),
            ("ASSIGNMENT", "Assignment 1: Applied Lab", assign + rng.uniform(-3, 4), date(2026, 10, 2)),
            ("QUIZ", "Quiz 2: Analytical Methods", quiz + rng.uniform(-5, 3), date(2026, 10, 14)),
            ("ASSIGNMENT", "Assignment 2: Case Study", assign + rng.uniform(-4, 3), date(2026, 10, 26)),
            ("MIDTERM", "Midterm Examination", mid, date(2026, 11, 10)),
        ]
        for a_type, title, score_val, a_date in assessments:
            db.add(
                AssessmentRecord(
                    student_id=stu.id,
                    semester_id=sem_curr.id,
                    assessment_type=a_type,
                    title=title,
                    course_code=f"{dept_code}-{sem_num}01",
                    score=round(min(100.0, max(10.0, score_val)), 1),
                    max_score=100.0,
                    weight_percentage=25.0 if a_type == "MIDTERM" else 10.0,
                    assessed_at=a_date,
                )
            )

        # Real ML prediction + SHAP explanation
        pred = generate_and_save_student_prediction(
            db,
            student=stu,
            academic_record=curr_rec,
            notify_on_high_risk=(idx < 5),
        )
        if pred.risk_category == "HIGH":
            high_risk_preds.append((stu, pred, advisor))

    # 6. Seed Interventions for several flagged students
    interv_templates = [
        ("Attendance follow-up", "Weekly Attendance & Engagement Check-in", "Schedule bi-weekly attendance monitoring and identify scheduling or transport barriers.", "IN_PROGRESS"),
        ("Extra tutoring", "Midterm Recovery Tutoring Plan", "Assign 2 hours/week peer-assisted tutoring focusing on core midterm problem sets.", "PENDING"),
        ("Academic counseling", "Academic Advising & Study Load Review", "Review semester workload, prerequisite readiness, and study schedule with advisor.", "COMPLETED"),
        ("Assignment support", "Structured Lab & Assignment Coaching", "Provide guided milestone check-ins prior to assignment deadlines.", "IN_PROGRESS"),
    ]
    for i, (stu, pred, advisor) in enumerate(high_risk_preds[:6]):
        cat, title, desc, st = interv_templates[i % len(interv_templates)]
        iv = Intervention(
            student_id=stu.id,
            teacher_id=advisor.id,
            prediction_id=pred.id,
            category=cat,
            title=title,
            description=desc,
            due_date=date.today() + timedelta(days=14 + i * 3),
            status=st,
            completed_at=datetime.now(timezone.utc) if st == "COMPLETED" else None,
        )
        db.add(iv)
        db.flush()
        db.add(
            InterventionUpdate(
                intervention_id=iv.id,
                author_user_id=advisor.user_id,
                previous_status=None,
                new_status="PENDING",
                progress_notes="Support plan created based on SHAP early-warning indicators.",
            )
        )
        if st in ("IN_PROGRESS", "COMPLETED"):
            db.add(
                InterventionUpdate(
                    intervention_id=iv.id,
                    author_user_id=advisor.user_id,
                    previous_status="PENDING",
                    new_status=st,
                    progress_notes=(
                        "Student attended initial consultation and started structured tutoring."
                        if st == "IN_PROGRESS"
                        else "Student completed advising plan and improved recent quiz attendance."
                    ),
                )
            )

    db.commit()
    return {
        "seeded": True,
        "students_created": len(created_students),
        "high_risk_flagged": len(high_risk_preds),
    }
