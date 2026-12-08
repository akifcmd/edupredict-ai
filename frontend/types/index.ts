export type UserRole = "ADMIN" | "TEACHER" | "STUDENT";
export type RiskCategory = "LOW" | "MEDIUM" | "HIGH";
export type InterventionStatus = "PENDING" | "IN_PROGRESS" | "COMPLETED";

export interface UserProfile {
  id: number;
  email: string;
  full_name: string;
  role: UserRole;
  is_active: boolean;
  teacher_id?: number | null;
  student_id?: number | null;
  department_name?: string | null;
}

export interface Department {
  id: number;
  code: string;
  name: string;
  head_name?: string | null;
}

export interface Semester {
  id: number;
  name: string;
  academic_year: string;
  term_number: number;
  is_active: boolean;
}

export interface Teacher {
  id: number;
  user_id: number;
  employee_code: string;
  full_name: string;
  email: string;
  department_id: number;
  department_name: string;
  title: string;
  specialization?: string | null;
  assigned_student_count: number;
}

export interface StudentSummary {
  id: number;
  student_code: string;
  full_name: string;
  email: string;
  department_id: number;
  department_code: string;
  department_name: string;
  advisor_teacher_id?: number | null;
  advisor_name?: string | null;
  degree_program: string;
  current_semester: number;
  academic_year: string;
  enrollment_date: string;
  is_active: boolean;
  attendance_percentage: number;
  quiz_average: number;
  assignment_average: number;
  midterm_marks: number;
  final_marks?: number | null;
  previous_semester_gpa: number;
  current_semester_gpa: number;
  participation_score: number;
  performance_trend: number;
  latest_risk_category?: RiskCategory | null;
  latest_risk_probability?: number | null;
  latest_prediction_id?: number | null;
}

export interface ShapExplanationItem {
  feature_name: string;
  feature_label: string;
  feature_value: number;
  shap_value: number;
  direction: "INCREASES_RISK" | "DECREASES_RISK";
  relative_importance_pct: number;
  human_explanation: string;
}

export interface Prediction {
  id?: number | null;
  student_id?: number | null;
  student_code?: string | null;
  student_name?: string | null;
  department_name?: string | null;
  semester?: number | null;
  attendance_percentage?: number | null;
  average_marks?: number | null;
  previous_semester_gpa?: number | null;
  risk_category: RiskCategory;
  risk_probability: number;
  calibrated_confidence: number;
  probabilities: Record<string, number>;
  summary_explanation: string;
  recommended_actions: string[];
  model_version: string;
  algorithm_name: string;
  is_synthetic_demo: boolean;
  reviewed_by_name?: string | null;
  reviewed_at?: string | null;
  review_notes?: string | null;
  predicted_at: string;
  explanations: ShapExplanationItem[];
}

export interface StudentDetail {
  profile: StudentSummary;
  gpa_history: Array<{
    semester: string;
    academic_year: string;
    previous_gpa: number;
    current_gpa: number;
    attendance_percentage: number;
    midterm_marks: number;
  }>;
  attendance_history: Array<{
    id: number;
    record_date: string;
    course_code: string;
    status: string;
    percentage_snapshot?: number | null;
  }>;
  assessment_history: Array<{
    id: number;
    assessment_type: string;
    title: string;
    course_code: string;
    score: number;
    max_score: number;
    assessed_at: string;
  }>;
  predictions: Prediction[];
  interventions: Array<{
    id: number;
    category: string;
    title: string;
    description: string;
    status: InterventionStatus;
    due_date: string;
    teacher_name: string;
    created_at: string;
  }>;
}

export interface Intervention {
  id: number;
  student_id: number;
  student_code: string;
  student_name: string;
  department_name: string;
  teacher_id: number;
  teacher_name: string;
  prediction_id?: number | null;
  category: string;
  title: string;
  description: string;
  due_date: string;
  status: InterventionStatus;
  completed_at?: string | null;
  created_at: string;
  updated_at: string;
  updates: Array<{
    id: number;
    previous_status?: string | null;
    new_status: string;
    progress_notes: string;
    author_name?: string | null;
    created_at: string;
  }>;
}

export interface AnalyticsOverview {
  total_students: number;
  average_performance: number;
  average_gpa: number;
  average_attendance: number;
  high_risk_count: number;
  medium_risk_count: number;
  low_risk_count: number;
  active_interventions: number;
  completed_interventions: number;
  ai_insight: string;
}

export interface NotificationItem {
  id: number;
  title: string;
  message: string;
  category: string;
  link_url?: string | null;
  is_read: boolean;
  created_at: string;
}

export interface GeneratedReportItem {
  id: number;
  university_name: string;
  academic_year: string;
  department_filter?: string | null;
  report_title: string;
  report_format: "PDF" | "CSV";
  summary_json: Record<string, unknown>;
  created_at: string;
}
