# EduPredict AI — Deployment & Migration Guide (Vercel + Neon PostgreSQL)

## 1. Important Runtime Note for the Python ML Backend
EduPredict AI uses `scikit-learn`, `xgboost`, `shap`, `pandas`, `numpy`, and `reportlab`. Combined, those native scientific wheels exceed Vercel's 250 MB serverless Python function bundle limit.

Therefore, the recommended production architecture keeps the ML API completely modular:
- **Frontend (`frontend/`)**: Deployed on **Vercel** (Next.js App Router).
- **Database**: **Neon PostgreSQL** provisioned through the **Vercel Marketplace** (using `DATABASE_URL`, never `@vercel/postgres`).
- **Backend + ML Service (`backend/` + `ml/`)**: Deployed via `backend/Dockerfile` to **Render**, **Railway**, **Fly.io**, or **Google Cloud Run**, and connected to the Vercel frontend via `NEXT_PUBLIC_API_URL`.

## 2. Provisioning Neon PostgreSQL via Vercel Marketplace
1. Push the `edupredict-ai` repository to **GitHub**.
2. In the **Vercel Dashboard**, import the GitHub project and set the **Root Directory** to `frontend`.
3. Open **Integrations / Marketplace** in Vercel and add **Neon** (Serverless Postgres).
4. Attach the Neon database to your Vercel project so Vercel injects `DATABASE_URL` (with `?sslmode=require`).
5. Copy the Neon `DATABASE_URL` from Vercel Environment Variables (never commit it to Git).

## 3. Running Database Migrations Against Neon PostgreSQL
From your local terminal (or CI/CD release step) with `DATABASE_URL` set to your Neon connection string:
```bash
cd backend
# Activate virtual environment, then:
set DATABASE_URL=postgresql://USER:PASSWORD@HOST/neondb?sslmode=require
alembic upgrade head
```
(Optional development/demo seed ONLY for non-production environments:)
```bash
python ../database/seed/seed_dev.py
```

## 4. Deploying the Modular FastAPI + ML Backend
Deploy from the repository root using `backend/Dockerfile`:
- **Environment Variables required on Backend**:
  - `DATABASE_URL` = Neon PostgreSQL connection string (`postgresql://...?sslmode=require`)
  - `JWT_SECRET_KEY` = Cryptographically random 64-char secret
  - `APP_ENV` = `production`
  - `CORS_ORIGINS` = `https://your-vercel-app.vercel.app`
- Verify `GET https://your-backend-url/api/health` returns `"database_connected": true, "database_backend": "postgresql"`.

## 5. Configuring & Deploying the Vercel Frontend
In Vercel Project Settings -> Environment Variables:
- `NEXT_PUBLIC_API_URL` = `https://your-backend-url`
- `NEXT_PUBLIC_APP_NAME` = `EduPredict AI`
- `NEXT_PUBLIC_UNIVERSITY_NAME` = Your Institution Name

Trigger a Vercel build (`next build`) and verify:
1. `/login` authenticates against the live backend.
2. `/dashboard` loads real Neon PostgreSQL statistics.
3. `/predictions` & `/predictions/[id]` display SHAP explanations.
4. `/reports` generates and downloads live PDF and CSV reports.
