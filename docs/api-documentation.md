# EduPredict AI — REST API Documentation

Base URL (local): `http://localhost:8000`  
Interactive OpenAPI / Swagger Docs: `GET /docs`  
Health Check: `GET /api/health`

## Authentication (`/api/auth`)
- `POST /api/auth/login` — Authenticate with email & password; returns JWT `access_token` + sets HttpOnly cookie.
- `POST /api/auth/logout` — Clears session cookie and writes audit log.
- `GET /api/auth/me` — Returns current authenticated `UserProfile`.
- `POST /api/auth/forgot-password` — Issues expiring SHA-256 hashed reset token.
- `POST /api/auth/reset-password` — Verifies reset token and updates Argon2 password hash.

## Students (`/api/students`)
- `GET /api/students` — Search (`search`), filter (`department_code`, `semester`, `risk_category`, `academic_year`), and sort (`sort_by`, `sort_dir`). Enforces role scoping.
- `POST /api/students` (`ADMIN`) — Creates student, academic record, and generates initial calibrated ML prediction + SHAP explanation.
- `GET /api/students/{id}` — Returns full profile, GPA history, attendance history, assessment history, prediction history, SHAP factors, and interventions.
- `PUT /api/students/{id}` (`ADMIN`, `TEACHER`) — Updates student & academic marks and recalculates prediction.
- `DELETE /api/students/{id}` (`ADMIN`) — Deactivates (`is_active=false`) or hard-deletes (`?hard_delete=true`).

## AI Predictions (`/api/predictions`)
- `GET /api/predictions` — Lists predictions filtered by `risk_category`, `department_code`, `semester`, `reviewed`, `latest_only`.
- `POST /api/predictions/generate` (`ADMIN`, `TEACHER`) — Generates prediction for `student_id` or ad-hoc what-if metrics (`save_to_db=false`).
- `POST /api/predictions/batch` (`ADMIN`, `TEACHER`) — Re-evaluates all active authorized students.
- `GET /api/predictions/{id}` — Full prediction + SHAP breakdown.
- `GET /api/predictions/{id}/explanation` — SHAP feature importance list.
- `POST /api/predictions/{id}/review` (`ADMIN`, `TEACHER`) — Marks prediction reviewed by faculty with notes.

## Interventions (`/api/interventions`)
- `GET /api/interventions` — Lists interventions filtered by `status`, `category`, `student_id`.
- `POST /api/interventions` (`ADMIN`, `TEACHER`) — Creates support plan and notifies student if portal-linked.
- `PUT /api/interventions/{id}` (`ADMIN`, `TEACHER`) — Updates status (`PENDING`, `IN_PROGRESS`, `COMPLETED`) and appends timeline update.
- `DELETE /api/interventions/{id}` (`ADMIN`, `TEACHER`) — Deletes an intervention.

## CSV Data Imports (`/api/imports`)
- `POST /api/imports/preview` (`ADMIN`) — Multipart CSV upload + optional `column_mapping_json`; returns validation errors, duplicate detection, missing-value report, and row preview.
- `POST /api/imports/confirm` (`ADMIN`) — Persists valid non-duplicate rows inside a transaction and logs `ImportBatch`.
- `GET /api/imports/history` (`ADMIN`) — Returns import batch history.

## Analytics & Reports (`/api/analytics`, `/api/reports`)
- `GET /api/analytics/overview` — KPI cards & live AI cohort insight.
- `GET /api/analytics/performance` — Semester GPA comparison, department stats, attendance scatter & brackets, intervention stats.
- `GET /api/analytics/risk-distribution` — Low/Medium/High counts.
- `GET /api/analytics/model-performance` — Active model metrics, confusion matrix, and LR vs RF vs XGBoost comparison.
- `GET /api/reports` & `POST /api/reports/generate` — Generate institutional summary snapshots.
- `GET /api/reports/{id}/download?format_override=PDF|CSV` — Download ReportLab PDF or UTF-8 CSV.

## Administration (`/api/settings`, `/api/teachers`, `/api/ml/retrain`)
- `GET /api/departments`, `GET /api/semesters`, `GET/POST /api/teachers`
- `GET /api/notifications`, `PATCH /api/notifications/{id}/read`
- `GET/PUT /api/settings` — University name, active academic year, risk thresholds.
- `POST /api/ml/retrain` (`ADMIN`) — Retrain all 3 candidate models on synthetic or uploaded CSV dataset.
