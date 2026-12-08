# EduPredict AI — Database Schema Reference

Migrations are managed by Alembic in `database/migrations/` (configured via `backend/alembic.ini`).

## Normalized Tables

| Table | Purpose | Key Relationships |
|---|---|---|
| `users` | Auth accounts (`ADMIN`, `TEACHER`, `STUDENT`), Argon2 hashes, reset tokens | 1:1 with `teachers` or `students` |
| `departments` | Academic departments (`CS`, `SE`, `EE`, `BBA`, `DS`) | 1:N to `teachers`, `students` |
| `semesters` | Term metadata (`academic_year`, `term_number`, `is_active`) | 1:N to `academic_records` |
| `teachers` | Faculty advisors linked to `users` and `departments` | 1:N to `students`, `interventions` |
| `students` | Student profiles (`student_code`, `email`, program, semester) | N:1 `departments`, N:1 `teachers` |
| `academic_records` | Per-semester aggregate attendance, quiz/assignment/midterm/final marks, GPA | N:1 `students`, N:1 `semesters` |
| `attendance_records` | Dated attendance snapshots per course | N:1 `students`, N:1 `semesters` |
| `assessment_records` | Individual quizzes, assignments, midterms, finals | N:1 `students`, N:1 `semesters` |
| `model_versions` | ML model registry, validation/test metrics, confusion matrix, thresholds | 1:N to `predictions` |
| `predictions` | Risk category (`LOW`/`MEDIUM`/`HIGH`), calibrated confidence, review sign-off | N:1 `students`, N:1 `model_versions` |
| `prediction_explanations` | Per-feature SHAP values, direction, relative %, human explanation | N:1 `predictions` |
| `interventions` | Academic support plans (`PENDING`/`IN_PROGRESS`/`COMPLETED`) | N:1 `students`, N:1 `teachers` |
| `intervention_updates` | Append-only progress notes and status transition history | N:1 `interventions` |
| `notifications` | Risk alerts and intervention notifications per user | N:1 `users` |
| `audit_logs` | Security & mutation audit trail (logins, CRUD, reviews, imports, retrains) | N:1 `users` |
| `import_batches` | CSV dataset import audit log | N:1 `users` |
| `generated_reports` | Saved institutional report snapshots & metadata | N:1 `users` |
| `system_settings` | Key-value institutional settings & configurable risk thresholds | Standalone |
