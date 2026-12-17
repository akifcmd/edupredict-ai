"""FastAPI application entrypoint for EduPredict AI."""
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import admin, analytics, auth, imports, interventions, predictions, reports, students
from app.core.config import settings
from app.database.session import check_database_connection
from app.ml.predictor import ml_predictor


@asynccontextmanager
async def lifespan(_app: FastAPI):
    # Ensure ML bundle is ready at startup (trains synthetic demo bundle if missing)
    ml_predictor.ensure_loaded()
    yield


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description=(
        "EduPredict AI – Intelligent Student Performance Early Warning System. "
        "Provides calibrated academic risk predictions with SHAP explainability as decision-support for faculty."
    ),
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_origin_regex=r"https://.*\.vercel\.app",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(students.router)
app.include_router(predictions.router)
app.include_router(interventions.router)
app.include_router(imports.router)
app.include_router(analytics.router)
app.include_router(reports.router)
app.include_router(admin.router)


@app.get("/api/health", tags=["Health"])
def health_check():
    db_ok, db_backend = check_database_connection()
    return {
        "status": "ok" if db_ok else "degraded",
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "environment": settings.APP_ENV,
        "database_connected": db_ok,
        "database_backend": db_backend,
    }
