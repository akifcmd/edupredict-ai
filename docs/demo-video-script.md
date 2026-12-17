# EduPredict AI — 2-Minute Project Explanation & Demo Video Script

**Target Duration:** 2:00 (120 seconds / ~280–300 spoken words at ~145 wpm)  
**Remotion Composition:** `demo-video/src/EduPredictDemo.tsx` (`3600` frames @ `30 fps`, `1920x1080`)

---

## Scene 1 (0:00 – 0:15 | Frames 0–450) — Title & Problem Hook
**On Screen:** EduPredict AI hero title & 3-card problem/solution summary.  
**Narration:**
> "Universities often discover a student is struggling only after final examination results are released—when it is already too late for meaningful support. I built **EduPredict AI**, an intelligent student performance early warning system designed to help faculty identify at-risk students mid-semester and act proactively."

---

## Scene 2 (0:15 – 0:30 | Frames 450–900) — Full-Stack Architecture
**On Screen:** 4-layer architecture cards (Next.js 15, FastAPI, ML + SHAP, Neon PostgreSQL).  
**Narration:**
> "EduPredict AI is architected as a production-grade SaaS platform: a responsive Next.js and TypeScript frontend, a FastAPI REST backend with Argon2 and JWT role-based security, a normalized 19-table Neon PostgreSQL database managed by Alembic, and an explainable machine learning pipeline powered by Scikit-learn, XGBoost, and TreeSHAP."

---

## Scene 3 (0:30 – 0:52 | Frames 900–1560) — Live Cohort Dashboard
**On Screen:** AI Cohort Insight banner, 6 KPI cards (`30` Students, `68.2%` Avg Performance, `10` High Risk, `8` Medium, `12` Low, `5` Active Interventions), Department & Risk Distribution charts.  
**Narration:**
> "Signing into the dashboard, faculty and administrators see real-time statistics queried directly from PostgreSQL—never hardcoded numbers. Across our 30-student demonstration cohort, the AI insight banner highlights 10 high-risk students showing attendance drops below 70% alongside declining quiz and midterm averages, broken down across departments and semester GPA trends."

---

## Scene 4 (0:52 – 1:18 | Frames 1560–2340) — Explainable AI & SHAP Deep Dive
**On Screen:** Random Forest (`89.1%` High-Risk Recall, `95.3%` ROC-AUC) vs XGBoost & Logistic Regression benchmark + Ali Raza SHAP waterfall bars.  
**Narration:**
> "To prevent target leakage, the ML engine excludes final exam scores and compares Logistic Regression, Random Forest, and XGBoost using calibrated probabilities, prioritizing High-Risk Recall—achieving 89.1% recall and a 0.953 ROC-AUC on validation. More importantly, for every prediction, TreeSHAP explains *why* a student was flagged. Here, red bars show that 55% attendance and 44% midterm marks increased predicted risk, translated into plain-English guidance for teachers."

---

## Scene 5 (1:18 – 1:36 | Frames 2340–2880) — Interventions & Progress Tracking
**On Screen:** Intervention cards transitioning across `PENDING` → `IN_PROGRESS` → `COMPLETED` with advisor progress notes.  
**Narration:**
> "Predictions lead directly to action. Teachers can launch structured academic support plans—such as extra tutoring, attendance follow-ups, or academic counseling—and record progress notes as students move from Pending to In Progress to Completed."

---

## Scene 6 (1:36 – 1:50 | Frames 2880–3300) — CSV Imports, Privacy & Reports
**On Screen:** 3-step CSV import wizard, ReportLab PDF/CSV export, and role-based privacy verification.  
**Narration:**
> "Administrators can onboard new cohorts using a 3-step CSV import wizard with column mapping and duplicate protection, export institutional PDF and CSV reports directly from live data, and enforce strict role privacy so students can view only their own academic progress and learning recommendations."

---

## Scene 7 (1:50 – 2:00 | Frames 3300–3600) — Ethical Closing
**On Screen:** Closing EduPredict AI banner & tech stack pill.  
**Narration:**
> "EduPredict AI treats every prediction strictly as a faculty decision-support indicator—never an automated penalty—turning early academic data into timely, transparent student support. Thank you."
