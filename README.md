# EduPredict AI – Intelligent Student Performance Early Warning System

EduPredict AI is a full-stack, explainable AI academic early-warning SaaS platform built with **Next.js (App Router)**, **FastAPI**, **PostgreSQL (Neon)**, **Scikit-learn**, **XGBoost**, and **SHAP**.

> **Ethical & Decision-Support Notice:** AI risk predictions are calibrated decision-support indicators for faculty advising and student support. They never impose automated penalties, and models trained on the included synthetic dataset are explicitly labeled as demonstration models until retrained on authorized, anonymized institutional data.

---

## Project Structure

```text
edupredict-ai/
  frontend/        # Next.js 15 (App Router), TypeScript, Tailwind CSS, Recharts, Lucide
  backend/         # FastAPI REST API, SQLAlchemy ORM, Argon2/JWT Auth, ReportLab PDFs, pytest
  ml/              # Synthetic dataset generator, leak-free preprocessing, LR/RF/XGB training, SHAP
  database/        # Alembic migrations (versions/) and development seed script
  docs/            # Architecture, database schema, API reference, and Vercel+Neon deployment guide
  .env.example
  .gitignore
```

---

## Key Capabilities

- **Role-Based Authentication & Privacy**: `ADMIN`, `TEACHER`, and `STUDENT` roles with Argon2 password hashing, JWT + HttpOnly cookies, sliding-window rate limiting, password reset flow, audit logging, and strict student record isolation.
- **Calibrated ML Pipeline + SHAP Explainability**:
  - Trains and compares **Logistic Regression**, **Random Forest**, and **XGBoost** with missing-value imputation, class-imbalance handling, leak-free early-term features (excluding `final_marks`), and `CalibratedClassifierCV` probability calibration.
  - Selects the optimal model using validation **High-Risk Recall** & Macro F1.
  - Generates per-student SHAP feature attributions and teacher-readable explanations.
- **Interactive Dashboards & Analytics**: 6 live database-backed KPI cards, 6 Recharts visualizations, AI cohort insight banner, and full ML evaluation metrics (confusion matrix, ROC-AUC, High-Risk Recall).
- **Student Management & CSV Import Wizard**: Full CRUD, multi-criteria filtering/sorting, and a 3-step CSV import pipeline with column mapping, duplicate detection (no silent overwrites), and validation reporting.
- **Interventions & Institutional Reports**: Track support plans (`PENDING` → `IN_PROGRESS` → `COMPLETED`) with progress note timelines, and export live database summaries as **PDF** or **CSV**.

---

## Local Development Quickstart

### 1. Backend & ML Setup
```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate  |  macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt

# Train synthetic demonstration ML model
set PYTHONPATH=..
python -m ml.training.train_models

# Run Alembic migrations (defaults to local SQLite dev DB unless DATABASE_URL is set)
alembic upgrade head

# Seed development demo users, 30 students, records, SHAP predictions & interventions
python ../database/seed/seed_dev.py

# Start FastAPI server
uvicorn app.main:app --reload --port 8000
```

### 2. Frontend Setup
```bash
cd frontend
npm install
npm run dev
```
Open `http://localhost:3000`.

### 3. Development Sandbox Accounts
- **Admin**: `admin@edupredict.edu` / `Admin@12345`
- **Teacher**: `sarah.khan@edupredict.edu` / `Teacher@12345`
- **Student**: `ali.raza@edupredict.edu` / `Student@12345`

---

## Automated Testing

```bash
cd backend
pytest -v
```

---

## Documentation
- [Architecture Overview](docs/architecture.md)
- [Database Schema](docs/database-schema.md)
- [API Documentation](docs/api-documentation.md)
- [Vercel & Neon PostgreSQL Deployment Guide](docs/deployment-guide.md)

---

## Production Readiness Checklist
- [ ] Provision **Neon PostgreSQL** via Vercel Marketplace (do not use deprecated `@vercel/postgres`).
- [ ] Set production `DATABASE_URL` (`sslmode=require`) and strong 64-char `JWT_SECRET_KEY`.
- [ ] Run `alembic upgrade head` against the Neon database.
- [ ] Deploy `backend/Dockerfile` and verify `GET /api/health` reports `database_connected: true`.
- [ ] Configure `NEXT_PUBLIC_API_URL` and `CORS_ORIGINS` between Vercel and the backend.
- [ ] Upload authorized, anonymized institutional training data via Admin Settings before production clinical/academic advising use.
