# EduPredict AI — System Architecture

## Overview
EduPredict AI is a decoupled, full-stack academic early-warning SaaS platform designed to help university administrators and faculty identify students who may benefit from early academic support, explain the contributing factors via SHAP, and track structured interventions.

## Architecture Layers

1. **Presentation Layer (`frontend/` — Next.js App Router + TypeScript + Tailwind CSS)**
   - Role-aware SaaS layout (`ADMIN`, `TEACHER`, `STUDENT`) with responsive sidebar & top navigation.
   - Recharts interactive visualizations for cohort performance trends, risk distribution, attendance correlation, department benchmarks, and SHAP feature attributions.
   - Communicates exclusively over REST with the FastAPI backend via `NEXT_PUBLIC_API_URL`.

2. **Application & Auth Layer (`backend/app/` — FastAPI + Pydantic v2)**
   - Argon2 password hashing (`argon2-cffi`) and HS256 JWT tokens (supported via both `Authorization: Bearer` header and HttpOnly cookies).
   - Role-based access control (`require_roles`) with strict Student isolation (students can view only their own profile, attendance, assessments, and supportive plans).
   - Sliding-window rate limiting on login, password reset, and prediction generation endpoints.
   - Transaction-safe CSV import validation with duplicate detection and no silent overwrites.
   - ReportLab PDF & UTF-8 CSV report synthesis directly from live PostgreSQL queries.

3. **AI / Explainable ML Pipeline (`ml/`)**
   - **Leak-Free Features**: Uses early/mid-semester indicators (`attendance_percentage`, `quiz_average`, `assignment_average`, `midterm_marks`, `previous_semester_gpa`, `participation_score`) plus engineered `performance_trend` and `current_progress_score`. Final examination marks are excluded from early-warning features to prevent target leakage.
   - **Preprocessing**: Duplicate removal, range clamping, median imputation (`SimpleImputer`), and scaling for linear models.
   - **Model Training & Calibration**: Trains Logistic Regression, Random Forest, and XGBoost with class-imbalance weighting and `CalibratedClassifierCV` probability calibration.
   - **Validation-Based Selection**: Selects the winning model using a composite validation score weighted heavily toward **High-Risk Recall** (`0.55 * recall_high_risk + 0.30 * f1_macro + 0.15 * roc_auc_ovr`).
   - **SHAP Explainability**: Computes per-prediction feature attributions (`TreeExplainer` / `LinearExplainer`), relative importance percentages, risk direction (`INCREASES_RISK` / `DECREASES_RISK`), and non-causal teacher-readable summaries.

4. **Persistence Layer (`database/` + Neon PostgreSQL)**
   - Normalized 18-table relational schema managed by SQLAlchemy 2.0 and Alembic migrations.
   - Configured via `DATABASE_URL` for Neon PostgreSQL (Vercel Marketplace integration) with SQLite local development/test support.
