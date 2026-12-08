"""Pydantic request and response schemas for EduPredict AI."""
from datetime import date, datetime
from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, ConfigDict, EmailStr, Field


# --- Auth ---
class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    token: str = Field(min_length=12)
    new_password: str = Field(min_length=8, max_length=128)


class UserProfile(BaseModel):
    id: int
    email: EmailStr
    full_name: str
    role: Literal["ADMIN", "TEACHER", "STUDENT"]
    is_active: bool
    teacher_id: Optional[int] = None
    student_id: Optional[int] = None
    department_name: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserProfile


# --- Reference Entities ---
class DepartmentOut(BaseModel):
    id: int
    code: str
    name: str
    head_name: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


class SemesterOut(BaseModel):
    id: int
    name: str
    academic_year: str
    term_number: int
    is_active: bool

    model_config = ConfigDict(from_attributes=True)


class TeacherCreate(BaseModel):
    full_name: str = Field(min_length=2, max_length=255)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    employee_code: str = Field(min_length=2, max_length=64)
    department_id: int
    title: str = "Lecturer"
    specialization: Optional[str] = None


class TeacherOut(BaseModel):
    id: int
    user_id: int
    employee_code: str
    full_name: str
    email: EmailStr
    department_id: int
    department_name: str
    title: str
    specialization: Optional[str] = None
    assigned_student_count: int = 0


# --- Students & Academics ---
class StudentBase(BaseModel):
    student_code: str = Field(min_length=2, max_length=64)
    full_name: str = Field(min_length=2, max_length=255)
    email: EmailStr
    department_id: int
    advisor_teacher_id: Optional[int] = None
    degree_program: str = Field(min_length=2, max_length=160)
    current_semester: int = Field(ge=1, le=12)
    academic_year: str = Field(min_length=4, max_length=32)
    enrollment_date: date


class StudentCreate(StudentBase):
    attendance_percentage: float = Field(ge=0, le=100)
    quiz_average: float = Field(ge=0, le=100)
    assignment_average: float = Field(ge=0, le=100)
    midterm_marks: float = Field(ge=0, le=100)
    final_marks: Optional[float] = Field(default=None, ge=0, le=100)
    previous_semester_gpa: float = Field(ge=0, le=4.0)
    current_semester_gpa: float = Field(ge=0, le=4.0)
    participation_score: float = Field(default=75.0, ge=0, le=100)
    create_portal_account: bool = False
    portal_password: Optional[str] = Field(default=None, min_length=8, max_length=128)


class StudentUpdate(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=2, max_length=255)
    email: Optional[EmailStr] = None
    department_id: Optional[int] = None
    advisor_teacher_id: Optional[int] = None
    degree_program: Optional[str] = None
    current_semester: Optional[int] = Field(default=None, ge=1, le=12)
    academic_year: Optional[str] = None
    is_active: Optional[bool] = None
    attendance_percentage: Optional[float] = Field(default=None, ge=0, le=100)
    quiz_average: Optional[float] = Field(default=None, ge=0, le=100)
    assignment_average: Optional[float] = Field(default=None, ge=0, le=100)
    midterm_marks: Optional[float] = Field(default=None, ge=0, le=100)
    final_marks: Optional[float] = Field(default=None, ge=0, le=100)
    previous_semester_gpa: Optional[float] = Field(default=None, ge=0, le=4.0)
    current_semester_gpa: Optional[float] = Field(default=None, ge=0, le=4.0)
    participation_score: Optional[float] = Field(default=None, ge=0, le=100)


class StudentSummaryOut(BaseModel):
    id: int
    student_code: str
    full_name: str
    email: str
    department_id: int
    department_code: str
    department_name: str
    advisor_teacher_id: Optional[int] = None
    advisor_name: Optional[str] = None
    degree_program: str
    current_semester: int
    academic_year: str
    enrollment_date: date
    is_active: bool
    attendance_percentage: float
    quiz_average: float
    assignment_average: float
    midterm_marks: float
    final_marks: Optional[float] = None
    previous_semester_gpa: float
    current_semester_gpa: float
    participation_score: float
    performance_trend: float
    latest_risk_category: Optional[Literal["LOW", "MEDIUM", "HIGH"]] = None
    latest_risk_probability: Optional[float] = None
    latest_prediction_id: Optional[int] = None


# --- Predictions & SHAP ---
class PredictionGenerateRequest(BaseModel):
    student_id: Optional[int] = None
    attendance_percentage: Optional[float] = Field(default=None, ge=0, le=100)
    quiz_average: Optional[float] = Field(default=None, ge=0, le=100)
    assignment_average: Optional[float] = Field(default=None, ge=0, le=100)
    midterm_marks: Optional[float] = Field(default=None, ge=0, le=100)
    previous_semester_gpa: Optional[float] = Field(default=None, ge=0, le=4.0)
    participation_score: Optional[float] = Field(default=None, ge=0, le=100)
    save_to_db: bool = True


class PredictionReviewRequest(BaseModel):
    review_notes: Optional[str] = None


class ExplanationItemOut(BaseModel):
    feature_name: str
    feature_label: str
    feature_value: float
    shap_value: float
    direction: Literal["INCREASES_RISK", "DECREASES_RISK"]
    relative_importance_pct: float
    human_explanation: str


class PredictionOut(BaseModel):
    id: Optional[int] = None
    student_id: Optional[int] = None
    student_code: Optional[str] = None
    student_name: Optional[str] = None
    department_name: Optional[str] = None
    semester: Optional[int] = None
    attendance_percentage: Optional[float] = None
    average_marks: Optional[float] = None
    previous_semester_gpa: Optional[float] = None
    risk_category: Literal["LOW", "MEDIUM", "HIGH"]
    risk_probability: float
    calibrated_confidence: float
    probabilities: Dict[str, float]
    summary_explanation: str
    recommended_actions: List[str]
    model_version: str
    algorithm_name: str
    is_synthetic_demo: bool
    reviewed_by_name: Optional[str] = None
    reviewed_at: Optional[datetime] = None
    review_notes: Optional[str] = None
    predicted_at: datetime
    explanations: List[ExplanationItemOut] = []


# --- Interventions ---
class InterventionCreate(BaseModel):
    student_id: int
    prediction_id: Optional[int] = None
    category: Literal[
        "Academic counseling",
        "Additional learning resources",
        "Assignment support",
        "Extra tutoring",
        "Attendance follow-up",
        "Teacher consultation",
    ]
    title: str = Field(min_length=3, max_length=200)
    description: str = Field(min_length=5)
    due_date: date


class InterventionUpdatePayload(BaseModel):
    status: Literal["PENDING", "IN_PROGRESS", "COMPLETED"]
    progress_notes: str = Field(min_length=2)


class InterventionTimelineItem(BaseModel):
    id: int
    previous_status: Optional[str] = None
    new_status: str
    progress_notes: str
    author_name: Optional[str] = None
    created_at: datetime


class InterventionOut(BaseModel):
    id: int
    student_id: int
    student_code: str
    student_name: str
    department_name: str
    teacher_id: int
    teacher_name: str
    prediction_id: Optional[int] = None
    category: str
    title: str
    description: str
    due_date: date
    status: Literal["PENDING", "IN_PROGRESS", "COMPLETED"]
    completed_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime
    updates: List[InterventionTimelineItem] = []


# --- Reports ---
class ReportGenerateRequest(BaseModel):
    university_name: str = Field(min_length=2, max_length=255)
    academic_year: str = Field(min_length=4, max_length=32)
    report_title: str = Field(min_length=3, max_length=255)
    department_code: Optional[str] = None
    report_format: Literal["PDF", "CSV"] = "PDF"


class ReportOut(BaseModel):
    id: int
    university_name: str
    academic_year: str
    department_filter: Optional[str] = None
    report_title: str
    report_format: str
    summary_json: Dict[str, Any]
    created_at: datetime


# --- Settings ---
class SettingsUpdatePayload(BaseModel):
    university_name: Optional[str] = None
    active_academic_year: Optional[str] = None
    high_risk_threshold: Optional[float] = Field(default=None, ge=0.30, le=0.90)
    medium_risk_threshold: Optional[float] = Field(default=None, ge=0.10, le=0.60)
