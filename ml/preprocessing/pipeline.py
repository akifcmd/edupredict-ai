"""Leak-free preprocessing and feature engineering for EduPredict AI."""
from typing import Dict, List, Tuple
import numpy as np
import pandas as pd
from sklearn.impute import SimpleImputer


RAW_FEATURE_COLUMNS: List[str] = [
    "attendance_percentage",
    "quiz_average",
    "assignment_average",
    "midterm_marks",
    "previous_semester_gpa",
    "participation_score",
]

MODEL_FEATURE_COLUMNS: List[str] = [
    "attendance_percentage",
    "quiz_average",
    "assignment_average",
    "midterm_marks",
    "previous_semester_gpa",
    "participation_score",
    "performance_trend",
    "current_progress_score",
]

FEATURE_LABELS: Dict[str, str] = {
    "attendance_percentage": "Attendance Percentage",
    "quiz_average": "Quiz Average",
    "assignment_average": "Assignment Average",
    "midterm_marks": "Midterm Marks",
    "previous_semester_gpa": "Previous Semester GPA",
    "participation_score": "Class Participation",
    "performance_trend": "Pre-Midterm Performance Trend",
    "current_progress_score": "Current Academic Progress Score",
}

RISK_LABEL_TO_INT: Dict[str, int] = {"LOW": 0, "MEDIUM": 1, "HIGH": 2}
INT_TO_RISK_LABEL: Dict[int, str] = {0: "LOW", 1: "MEDIUM", 2: "HIGH"}


def validate_and_clean_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    """Validate schema, remove duplicates, and clamp numeric features to valid academic bounds."""
    cleaned = df.copy()
    if "student_code" in cleaned.columns:
        cleaned = cleaned.drop_duplicates(subset=["student_code"], keep="last")
    else:
        cleaned = cleaned.drop_duplicates()

    for col in ["attendance_percentage", "quiz_average", "assignment_average", "midterm_marks", "participation_score"]:
        if col in cleaned.columns:
            cleaned[col] = pd.to_numeric(cleaned[col], errors="coerce").clip(0.0, 100.0)
        else:
            cleaned[col] = np.nan

    if "previous_semester_gpa" in cleaned.columns:
        cleaned["previous_semester_gpa"] = pd.to_numeric(
            cleaned["previous_semester_gpa"], errors="coerce"
        ).clip(0.0, 4.0)
    else:
        cleaned["previous_semester_gpa"] = np.nan

    return cleaned


def engineer_features(df: pd.DataFrame) -> pd.DataFrame:
    """Compute leak-free derived academic features after missing-value imputation."""
    feat = df.copy()
    baseline = 0.5 * feat["quiz_average"] + 0.5 * feat["assignment_average"]
    feat["performance_trend"] = np.round(feat["midterm_marks"] - baseline, 4)
    feat["current_progress_score"] = np.round(
        0.20 * feat["quiz_average"]
        + 0.25 * feat["assignment_average"]
        + 0.35 * feat["midterm_marks"]
        + 0.20 * feat["participation_score"],
        4,
    )
    return feat[MODEL_FEATURE_COLUMNS]


class AcademicFeaturePreprocessor:
    """Fit-transform preprocessor ensuring zero leakage between train and validation/test splits."""

    def __init__(self) -> None:
        self.imputer = SimpleImputer(strategy="median")
        self.feature_names: List[str] = list(MODEL_FEATURE_COLUMNS)

    def fit_transform(self, df: pd.DataFrame) -> np.ndarray:
        cleaned = validate_and_clean_dataframe(df)
        raw_imputed = self.imputer.fit_transform(cleaned[RAW_FEATURE_COLUMNS])
        imputed_df = pd.DataFrame(raw_imputed, columns=RAW_FEATURE_COLUMNS, index=cleaned.index)
        engineered = engineer_features(imputed_df)
        return engineered.to_numpy(dtype=float)

    def transform(self, df: pd.DataFrame) -> np.ndarray:
        cleaned = validate_and_clean_dataframe(df)
        raw_imputed = self.imputer.transform(cleaned[RAW_FEATURE_COLUMNS])
        imputed_df = pd.DataFrame(raw_imputed, columns=RAW_FEATURE_COLUMNS, index=cleaned.index)
        engineered = engineer_features(imputed_df)
        return engineered.to_numpy(dtype=float)

    def transform_single(self, record: Dict[str, float | None]) -> Tuple[np.ndarray, Dict[str, float]]:
        """Transform a single student dictionary and return array + engineered feature dictionary."""
        df = pd.DataFrame([record])
        arr = self.transform(df)
        feat_dict = {name: float(arr[0, idx]) for idx, name in enumerate(self.feature_names)}
        return arr, feat_dict
