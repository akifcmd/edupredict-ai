"""Synthetic Student Performance Dataset Generator (Development & Demo Only).

IMPORTANT: This module generates clearly labeled SYNTHETIC demonstration records.
It does NOT represent real university students. Administrators can upload an
authorized, anonymized institutional CSV dataset through the Data Import or
Settings interface to retrain the pipeline on real data.
"""
from pathlib import Path
import numpy as np
import pandas as pd


DEPARTMENTS = ["CS", "SE", "EE", "BBA", "DS"]


def generate_synthetic_dataset(
    n_samples: int = 1500,
    seed: int = 42,
    output_path: Path | None = None,
) -> pd.DataFrame:
    """Generate a realistic synthetic dataset with early-warning academic features."""
    rng = np.random.default_rng(seed)

    departments = rng.choice(DEPARTMENTS, size=n_samples, p=[0.28, 0.24, 0.18, 0.16, 0.14])
    semesters = rng.integers(1, 9, size=n_samples)

    # Latent academic engagement and prior foundation
    engagement = rng.normal(0.0, 1.0, size=n_samples)
    prior_foundation = rng.normal(0.0, 1.0, size=n_samples)

    previous_semester_gpa = np.clip(
        2.78 + 0.48 * prior_foundation + 0.15 * engagement + rng.normal(0, 0.28, n_samples),
        0.80,
        4.00,
    )
    attendance_percentage = np.clip(
        78.5 + 11.5 * engagement + 3.2 * prior_foundation + rng.normal(0, 7.5, n_samples),
        28.0,
        100.0,
    )
    participation_score = np.clip(
        73.0 + 12.0 * engagement + 4.0 * prior_foundation + rng.normal(0, 9.0, n_samples),
        18.0,
        100.0,
    )
    quiz_average = np.clip(
        69.5 + 9.0 * prior_foundation + 8.5 * engagement + rng.normal(0, 8.5, n_samples),
        15.0,
        100.0,
    )
    assignment_average = np.clip(
        72.0 + 8.0 * prior_foundation + 10.5 * engagement + rng.normal(0, 8.0, n_samples),
        18.0,
        100.0,
    )

    # Simulate mid-term trajectory (some students decline mid-semester despite decent past GPA)
    midterm_shock = rng.normal(0.0, 7.5, size=n_samples)
    midterm_marks = np.clip(
        66.0 + 9.5 * prior_foundation + 10.0 * engagement + midterm_shock,
        12.0,
        100.0,
    )

    # Non-linear latent risk score (only using early-term signals + stochastic noise)
    early_composite = (
        0.20 * quiz_average
        + 0.25 * assignment_average
        + 0.35 * midterm_marks
        + 0.20 * participation_score
    )
    gpa_norm = (previous_semester_gpa / 4.0) * 100.0
    trend = midterm_marks - (0.5 * quiz_average + 0.5 * assignment_average)

    # Compounding risk when attendance is below 70% or midterm drops sharply
    attendance_penalty = np.where(attendance_percentage < 70.0, (70.0 - attendance_percentage) * 0.45, 0.0)
    low_gpa_penalty = np.where(previous_semester_gpa < 2.3, (2.3 - previous_semester_gpa) * 14.0, 0.0)
    decline_penalty = np.where(trend < -8.0, (-8.0 - trend) * 0.35, 0.0)

    latent_strength = (
        0.42 * early_composite
        + 0.28 * attendance_percentage
        + 0.30 * gpa_norm
        - attendance_penalty
        - low_gpa_penalty
        - decline_penalty
        + rng.normal(0, 4.2, size=n_samples)
    )

    # 3 risk classes: 0=LOW, 1=MEDIUM, 2=HIGH
    risk_code = np.where(
        latent_strength < 58.5,
        2,  # HIGH RISK (~22-26%)
        np.where(latent_strength < 71.5, 1, 0),  # MEDIUM (~30-35%) / LOW (~40-45%)
    )

    risk_label = np.where(risk_code == 2, "HIGH", np.where(risk_code == 1, "MEDIUM", "LOW"))

    df = pd.DataFrame(
        {
            "student_code": [f"SYN-{2026}-{i + 1:04d}" for i in range(n_samples)],
            "department": departments,
            "semester": semesters,
            "attendance_percentage": np.round(attendance_percentage, 2),
            "quiz_average": np.round(quiz_average, 2),
            "assignment_average": np.round(assignment_average, 2),
            "midterm_marks": np.round(midterm_marks, 2),
            "previous_semester_gpa": np.round(previous_semester_gpa, 2),
            "participation_score": np.round(participation_score, 2),
            "risk_label": risk_label,
            "is_synthetic": True,
        }
    )

    # Inject small percentage of missing values (~2.5%) in optional continuous fields to verify imputation
    for col in ["quiz_average", "assignment_average", "participation_score"]:
        mask = rng.random(n_samples) < 0.025
        df.loc[mask, col] = np.nan

    if output_path is not None:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        df.to_csv(output_path, index=False)

    return df


if __name__ == "__main__":
    out = Path(__file__).resolve().parent / "synthetic_student_performance.csv"
    generated = generate_synthetic_dataset(output_path=out)
    print(f"Generated {len(generated)} synthetic records at {out}")
    print(generated["risk_label"].value_counts(normalize=True).round(3))
