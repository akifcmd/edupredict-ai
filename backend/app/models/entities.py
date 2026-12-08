"""Normalized SQLAlchemy ORM models for EduPredict AI."""
from datetime import date, datetime, timezone
from sqlalchemy import (
    Boolean,
    Column,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship
from app.database.session import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, nullable=False, index=True)
    full_name = Column(String(255), nullable=False)
    password_hash = Column(String(512), nullable=False)
    role = Column(String(32), nullable=False, index=True)  # ADMIN | TEACHER | STUDENT
    is_active = Column(Boolean, default=True, nullable=False)
    reset_token_hash = Column(String(255), nullable=True)
    reset_token_expires_at = Column(DateTime(timezone=True), nullable=True)
    last_login_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    teacher_profile = relationship("Teacher", back_populates="user", uselist=False)
    student_profile = relationship("Student", back_populates="user", uselist=False)
    notifications = relationship("Notification", back_populates="user", cascade="all, delete-orphan")


class Department(Base):
    __tablename__ = "departments"

    id = Column(Integer, primary_key=True, index=True)
    code = Column(String(24), unique=True, nullable=False, index=True)
    name = Column(String(255), unique=True, nullable=False)
    head_name = Column(String(255), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    teachers = relationship("Teacher", back_populates="department")
    students = relationship("Student", back_populates="department")


class Semester(Base):
    __tablename__ = "semesters"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    academic_year = Column(String(32), nullable=False, index=True)
    term_number = Column(Integer, nullable=False)
    is_active = Column(Boolean, default=False, nullable=False)
    start_date = Column(Date, nullable=True)
    end_date = Column(Date, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    __table_args__ = (
        UniqueConstraint("academic_year", "term_number", name="uq_semester_year_term"),
    )


class Teacher(Base):
    __tablename__ = "teachers"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    employee_code = Column(String(64), unique=True, nullable=False, index=True)
    department_id = Column(Integer, ForeignKey("departments.id", ondelete="RESTRICT"), nullable=False, index=True)
    title = Column(String(120), default="Lecturer", nullable=False)
    specialization = Column(String(255), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    user = relationship("User", back_populates="teacher_profile")
    department = relationship("Department", back_populates="teachers")
    assigned_students = relationship("Student", back_populates="advisor_teacher")
    interventions = relationship("Intervention", back_populates="teacher")


class Student(Base):
    __tablename__ = "students"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), unique=True, nullable=True)
    student_code = Column(String(64), unique=True, nullable=False, index=True)
    full_name = Column(String(255), nullable=False, index=True)
    email = Column(String(255), unique=True, nullable=False, index=True)
    department_id = Column(Integer, ForeignKey("departments.id", ondelete="RESTRICT"), nullable=False, index=True)
    advisor_teacher_id = Column(Integer, ForeignKey("teachers.id", ondelete="SET NULL"), nullable=True, index=True)
    degree_program = Column(String(160), nullable=False)
    current_semester = Column(Integer, nullable=False, index=True)
    academic_year = Column(String(32), nullable=False, index=True)
    enrollment_date = Column(Date, nullable=False, default=date.today)
    is_active = Column(Boolean, default=True, nullable=False, index=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    user = relationship("User", back_populates="student_profile")
    department = relationship("Department", back_populates="students")
    advisor_teacher = relationship("Teacher", back_populates="assigned_students")
    academic_records = relationship("AcademicRecord", back_populates="student", cascade="all, delete-orphan")
    attendance_records = relationship("AttendanceRecord", back_populates="student", cascade="all, delete-orphan")
    assessment_records = relationship("AssessmentRecord", back_populates="student", cascade="all, delete-orphan")
    predictions = relationship("Prediction", back_populates="student", cascade="all, delete-orphan")
    interventions = relationship("Intervention", back_populates="student", cascade="all, delete-orphan")


class AcademicRecord(Base):
    __tablename__ = "academic_records"

    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True)
    semester_id = Column(Integer, ForeignKey("semesters.id", ondelete="RESTRICT"), nullable=False, index=True)
    attendance_percentage = Column(Float, nullable=False)
    quiz_average = Column(Float, nullable=False)
    assignment_average = Column(Float, nullable=False)
    midterm_marks = Column(Float, nullable=False)
    final_marks = Column(Float, nullable=True)  # Optional until end of semester (excluded from early prediction)
    previous_semester_gpa = Column(Float, nullable=False)
    current_semester_gpa = Column(Float, nullable=False)
    participation_score = Column(Float, default=75.0, nullable=False)
    performance_trend = Column(Float, default=0.0, nullable=False)
    is_current = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    student = relationship("Student", back_populates="academic_records")
    semester = relationship("Semester")

    __table_args__ = (
        Index("ix_academic_records_student_current", "student_id", "is_current"),
    )


class AttendanceRecord(Base):
    __tablename__ = "attendance_records"

    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True)
    semester_id = Column(Integer, ForeignKey("semesters.id", ondelete="RESTRICT"), nullable=False, index=True)
    record_date = Column(Date, nullable=False, index=True)
    course_code = Column(String(32), nullable=False)
    status = Column(String(24), nullable=False)  # PRESENT | ABSENT | LATE | EXCUSED
    percentage_snapshot = Column(Float, nullable=True)
    notes = Column(String(255), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    student = relationship("Student", back_populates="attendance_records")
    semester = relationship("Semester")


class AssessmentRecord(Base):
    __tablename__ = "assessment_records"

    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True)
    semester_id = Column(Integer, ForeignKey("semesters.id", ondelete="RESTRICT"), nullable=False, index=True)
    assessment_type = Column(String(32), nullable=False, index=True)  # QUIZ | ASSIGNMENT | MIDTERM | FINAL | PARTICIPATION
    title = Column(String(160), nullable=False)
    course_code = Column(String(32), nullable=False)
    score = Column(Float, nullable=False)
    max_score = Column(Float, default=100.0, nullable=False)
    weight_percentage = Column(Float, default=10.0, nullable=False)
    assessed_at = Column(Date, nullable=False, index=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    student = relationship("Student", back_populates="assessment_records")
    semester = relationship("Semester")


class ModelVersion(Base):
    __tablename__ = "model_versions"

    id = Column(Integer, primary_key=True, index=True)
    version_tag = Column(String(64), unique=True, nullable=False, index=True)
    algorithm_name = Column(String(64), nullable=False)
    is_active = Column(Boolean, default=True, nullable=False, index=True)
    is_synthetic_demo = Column(Boolean, default=True, nullable=False)
    dataset_label = Column(String(255), nullable=False)
    training_samples = Column(Integer, nullable=False)
    accuracy = Column(Float, nullable=False)
    precision_macro = Column(Float, nullable=False)
    recall_macro = Column(Float, nullable=False)
    recall_high_risk = Column(Float, nullable=False)
    f1_macro = Column(Float, nullable=False)
    f1_high_risk = Column(Float, nullable=False)
    roc_auc_ovr = Column(Float, nullable=False)
    confusion_matrix_json = Column(JSON, nullable=False)
    all_models_comparison_json = Column(JSON, nullable=False)
    high_risk_threshold = Column(Float, default=0.55, nullable=False)
    medium_risk_threshold = Column(Float, default=0.30, nullable=False)
    artifact_path = Column(String(512), nullable=False)
    trained_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    predictions = relationship("Prediction", back_populates="model_version")


class Prediction(Base):
    __tablename__ = "predictions"

    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True)
    academic_record_id = Column(Integer, ForeignKey("academic_records.id", ondelete="SET NULL"), nullable=True)
    model_version_id = Column(Integer, ForeignKey("model_versions.id", ondelete="RESTRICT"), nullable=False, index=True)
    risk_category = Column(String(16), nullable=False, index=True)  # LOW | MEDIUM | HIGH
    risk_probability = Column(Float, nullable=False)  # Calibrated probability of elevated academic risk
    calibrated_confidence = Column(Float, nullable=False)
    probabilities_json = Column(JSON, nullable=False)  # {"LOW": p0, "MEDIUM": p1, "HIGH": p2}
    summary_explanation = Column(Text, nullable=False)
    recommended_actions_json = Column(JSON, nullable=False)
    reviewed_by_teacher_id = Column(Integer, ForeignKey("teachers.id", ondelete="SET NULL"), nullable=True)
    reviewed_at = Column(DateTime(timezone=True), nullable=True)
    review_notes = Column(Text, nullable=True)
    is_latest = Column(Boolean, default=True, nullable=False, index=True)
    predicted_at = Column(DateTime(timezone=True), default=utcnow, nullable=False, index=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    student = relationship("Student", back_populates="predictions")
    academic_record = relationship("AcademicRecord")
    model_version = relationship("ModelVersion", back_populates="predictions")
    reviewed_by_teacher = relationship("Teacher")
    explanations = relationship("PredictionExplanation", back_populates="prediction", cascade="all, delete-orphan")


class PredictionExplanation(Base):
    __tablename__ = "prediction_explanations"

    id = Column(Integer, primary_key=True, index=True)
    prediction_id = Column(Integer, ForeignKey("predictions.id", ondelete="CASCADE"), nullable=False, index=True)
    feature_name = Column(String(64), nullable=False)
    feature_label = Column(String(128), nullable=False)
    feature_value = Column(Float, nullable=False)
    shap_value = Column(Float, nullable=False)
    direction = Column(String(24), nullable=False)  # INCREASES_RISK | DECREASES_RISK
    relative_importance_pct = Column(Float, nullable=False)
    human_explanation = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    prediction = relationship("Prediction", back_populates="explanations")


class Intervention(Base):
    __tablename__ = "interventions"

    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True)
    teacher_id = Column(Integer, ForeignKey("teachers.id", ondelete="RESTRICT"), nullable=False, index=True)
    prediction_id = Column(Integer, ForeignKey("predictions.id", ondelete="SET NULL"), nullable=True)
    category = Column(String(64), nullable=False, index=True)
    title = Column(String(200), nullable=False)
    description = Column(Text, nullable=False)
    due_date = Column(Date, nullable=False)
    status = Column(String(24), default="PENDING", nullable=False, index=True)  # PENDING | IN_PROGRESS | COMPLETED
    completed_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    student = relationship("Student", back_populates="interventions")
    teacher = relationship("Teacher", back_populates="interventions")
    prediction = relationship("Prediction")
    updates = relationship("InterventionUpdate", back_populates="intervention", cascade="all, delete-orphan")


class InterventionUpdate(Base):
    __tablename__ = "intervention_updates"

    id = Column(Integer, primary_key=True, index=True)
    intervention_id = Column(Integer, ForeignKey("interventions.id", ondelete="CASCADE"), nullable=False, index=True)
    author_user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    previous_status = Column(String(24), nullable=True)
    new_status = Column(String(24), nullable=False)
    progress_notes = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    intervention = relationship("Intervention", back_populates="updates")
    author = relationship("User")


class Notification(Base):
    __tablename__ = "notifications"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(200), nullable=False)
    message = Column(Text, nullable=False)
    category = Column(String(32), default="SYSTEM", nullable=False)
    link_url = Column(String(255), nullable=True)
    is_read = Column(Boolean, default=False, nullable=False, index=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    user = relationship("User", back_populates="notifications")


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    action = Column(String(64), nullable=False, index=True)
    resource_type = Column(String(64), nullable=False, index=True)
    resource_id = Column(String(64), nullable=True)
    details_json = Column(JSON, nullable=True)
    ip_address = Column(String(64), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False, index=True)

    user = relationship("User")


class ImportBatch(Base):
    __tablename__ = "import_batches"

    id = Column(Integer, primary_key=True, index=True)
    uploaded_by_user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    filename = Column(String(255), nullable=False)
    total_rows = Column(Integer, nullable=False)
    imported_rows = Column(Integer, nullable=False)
    skipped_rows = Column(Integer, nullable=False)
    error_count = Column(Integer, default=0, nullable=False)
    status = Column(String(32), nullable=False)  # COMPLETED | PARTIAL | FAILED
    summary_json = Column(JSON, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    uploaded_by = relationship("User")


class GeneratedReport(Base):
    __tablename__ = "generated_reports"

    id = Column(Integer, primary_key=True, index=True)
    generated_by_user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    university_name = Column(String(255), nullable=False)
    academic_year = Column(String(32), nullable=False)
    department_filter = Column(String(64), nullable=True)
    report_title = Column(String(255), nullable=False)
    report_format = Column(String(16), nullable=False)  # PDF | CSV
    summary_json = Column(JSON, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    generated_by = relationship("User")


class SystemSetting(Base):
    __tablename__ = "system_settings"

    id = Column(Integer, primary_key=True, index=True)
    setting_key = Column(String(64), unique=True, nullable=False, index=True)
    setting_value = Column(String(512), nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)
