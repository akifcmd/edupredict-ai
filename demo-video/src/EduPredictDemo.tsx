import React from "react";
import {
  AbsoluteFill,
  interpolate,
  Sequence,
  spring,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import {
  BrainCircuit,
  CheckCircle2,
  Database,
  FileSpreadsheet,
  FileText,
  GraduationCap,
  Layers,
  ShieldCheck,
  Sparkles,
} from "lucide-react";

const NAVY_900 = "#0A1931";
const NAVY_800 = "#0F2547";
const NAVY_700 = "#122E54";
const NAVY_600 = "#183F70";
const SKY_300 = "#7DD3FC";
const SLATE_50 = "#F8FAFC";
const SLATE_200 = "#E2E8F0";
const SLATE_500 = "#64748B";
const SLATE_700 = "#334155";

const fontFamily =
  'Inter, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif';

const SceneFade: React.FC<{ durationInFrames: number; children: React.ReactNode }> = ({
  durationInFrames,
  children,
}) => {
  const frame = useCurrentFrame();
  const opacity = interpolate(
    frame,
    [0, 15, durationInFrames - 15, durationInFrames],
    [0, 1, 1, 0],
    { extrapolateLeft: "clamp", extrapolateRight: "clamp" }
  );
  return <AbsoluteFill style={{ opacity, fontFamily }}>{children}</AbsoluteFill>;
};

const TopBarBadge: React.FC<{ step: string; title: string }> = ({ step, title }) => (
  <div
    style={{
      display: "flex",
      alignItems: "center",
      justifyContent: "space-between",
      marginBottom: 28,
    }}
  >
    <div style={{ display: "flex", alignItems: "center", gap: 14 }}>
      <div
        style={{
          width: 46,
          height: 46,
          borderRadius: 12,
          backgroundColor: NAVY_800,
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
        }}
      >
        <GraduationCap size={26} color={SKY_300} />
      </div>
      <div>
        <div style={{ fontSize: 16, fontWeight: 700, color: NAVY_600, letterSpacing: 1 }}>
          {step}
        </div>
        <div style={{ fontSize: 34, fontWeight: 800, color: NAVY_900 }}>{title}</div>
      </div>
    </div>
    <div
      style={{
        padding: "10px 20px",
        borderRadius: 999,
        backgroundColor: "#EEF4FB",
        border: "1px solid #D5E3F5",
        color: NAVY_800,
        fontSize: 18,
        fontWeight: 700,
      }}
    >
      EduPredict AI
    </div>
  </div>
);

/* ---------------- SCENE 1: Title & Problem Hook (0:00 - 0:15) ---------------- */
const SceneIntro: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const titleScale = spring({ frame, fps, config: { damping: 14 } });
  const cardSlide = interpolate(frame, [45, 85], [40, 0], { extrapolateRight: "clamp" });
  const cardOpacity = interpolate(frame, [45, 85], [0, 1], { extrapolateRight: "clamp" });

  return (
    <SceneFade durationInFrames={450}>
      <AbsoluteFill
        style={{
          background: `linear-gradient(135deg, ${NAVY_900} 0%, ${NAVY_800} 55%, ${NAVY_600} 100%)`,
          color: "white",
          padding: 90,
          justifyContent: "space-between",
        }}
      >
        <div style={{ display: "flex", alignItems: "center", gap: 18 }}>
          <div
            style={{
              width: 64,
              height: 64,
              borderRadius: 16,
              backgroundColor: "rgba(255,255,255,0.12)",
              border: "1px solid rgba(255,255,255,0.22)",
              display: "flex",
              alignItems: "center",
              justifyContent: "center",
            }}
          >
            <GraduationCap size={36} color={SKY_300} />
          </div>
          <div>
            <div style={{ fontSize: 28, fontWeight: 800 }}>EduPredict AI</div>
            <div style={{ fontSize: 18, color: "#BAE6FD" }}>
              Final Year Project · Commercial-Grade Academic SaaS
            </div>
          </div>
        </div>

        <div style={{ transform: `scale(${titleScale})`, transformOrigin: "left center" }}>
          <div
            style={{
              display: "inline-flex",
              alignItems: "center",
              gap: 10,
              padding: "10px 20px",
              borderRadius: 999,
              backgroundColor: "rgba(255,255,255,0.1)",
              color: SKY_300,
              fontSize: 20,
              fontWeight: 600,
              marginBottom: 24,
            }}
          >
            <ShieldCheck size={22} /> Explainable AI Early Warning System
          </div>
          <h1 style={{ fontSize: 72, fontWeight: 800, lineHeight: 1.1, margin: 0, maxWidth: 1450 }}>
            Identify at-risk students early — before semester outcomes decline.
          </h1>
        </div>

        <div
          style={{
            display: "grid",
            gridTemplateColumns: "1fr 1fr 1fr",
            gap: 28,
            opacity: cardOpacity,
            transform: `translateY(${cardSlide}px)`,
          }}
        >
          {[
            {
              label: "THE PROBLEM",
              text: "Universities often detect failing performance only after final exams — too late for mentoring.",
            },
            {
              label: "THE SOLUTION",
              text: "Analyze attendance, quizzes, assignments, midterms & GPA trends mid-semester.",
            },
            {
              label: "TRANSPARENT AI",
              text: "Calibrated risk predictions paired with SHAP explanations and faculty support plans.",
            },
          ].map((item) => (
            <div
              key={item.label}
              style={{
                padding: 28,
                borderRadius: 18,
                backgroundColor: "rgba(255,255,255,0.08)",
                border: "1px solid rgba(255,255,255,0.16)",
              }}
            >
              <div style={{ fontSize: 15, fontWeight: 700, color: SKY_300, marginBottom: 8 }}>
                {item.label}
              </div>
              <div style={{ fontSize: 22, lineHeight: 1.4, color: "#E2E8F0" }}>{item.text}</div>
            </div>
          ))}
        </div>
      </AbsoluteFill>
    </SceneFade>
  );
};

/* ---------------- SCENE 2: Architecture & Stack (0:15 - 0:30) ---------------- */
const SceneArchitecture: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  const layers = [
    {
      icon: Layers,
      title: "Frontend SaaS Layer",
      tech: "Next.js 15 App Router · TypeScript · Tailwind · Recharts",
      desc: "Responsive Admin, Teacher & Student portals with interactive cohort charts and role-based routing.",
    },
    {
      icon: ShieldCheck,
      title: "Backend & Security API",
      tech: "Python · FastAPI · Pydantic · Argon2 + JWT RBAC",
      desc: "Rate-limited REST APIs, strict student privacy isolation, audit logs, and ReportLab PDF exports.",
    },
    {
      icon: BrainCircuit,
      title: "ML & Explainable AI Engine",
      tech: "Scikit-learn · Random Forest · XGBoost · Logistic Regression · SHAP",
      desc: "Leak-free preprocessing, probability calibration, and exact TreeSHAP per-feature explanations.",
    },
    {
      icon: Database,
      title: "Normalized Cloud Database",
      tech: "Neon Serverless PostgreSQL · SQLAlchemy · Alembic",
      desc: "19 normalized tables tracking students, assessments, predictions, SHAP factors & interventions.",
    },
  ];

  return (
    <SceneFade durationInFrames={450}>
      <AbsoluteFill style={{ backgroundColor: SLATE_50, padding: "60px 80px" }}>
        <TopBarBadge step="SYSTEM ARCHITECTURE" title="Full-Stack Production Architecture" />
        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 30, marginTop: 20 }}>
          {layers.map((layer, idx) => {
            const Icon = layer.icon;
            const s = spring({ frame: Math.max(0, frame - idx * 25), fps, config: { damping: 14 } });
            return (
              <div
                key={layer.title}
                style={{
                  backgroundColor: "white",
                  borderRadius: 20,
                  padding: 36,
                  border: `1px solid ${SLATE_200}`,
                  boxShadow: "0 10px 25px -5px rgba(15, 37, 71, 0.08)",
                  transform: `scale(${0.92 + 0.08 * s})`,
                  opacity: s,
                }}
              >
                <div style={{ display: "flex", alignItems: "center", gap: 16, marginBottom: 14 }}>
                  <div
                    style={{
                      width: 54,
                      height: 54,
                      borderRadius: 14,
                      backgroundColor: "#EEF4FB",
                      display: "flex",
                      alignItems: "center",
                      justifyContent: "center",
                    }}
                  >
                    <Icon size={28} color={NAVY_800} />
                  </div>
                  <div>
                    <div style={{ fontSize: 26, fontWeight: 800, color: NAVY_900 }}>
                      {layer.title}
                    </div>
                    <div style={{ fontSize: 16, fontWeight: 600, color: NAVY_600 }}>
                      {layer.tech}
                    </div>
                  </div>
                </div>
                <div style={{ fontSize: 20, color: SLATE_700, lineHeight: 1.45 }}>{layer.desc}</div>
              </div>
            );
          })}
        </div>
      </AbsoluteFill>
    </SceneFade>
  );
};

/* ---------------- SCENE 3: Live Cohort Dashboard (0:30 - 0:52) ---------------- */
const SceneDashboard: React.FC = () => {
  const frame = useCurrentFrame();
  const progress = interpolate(frame, [10, 75], [0, 1], { extrapolateRight: "clamp" });

  const kpis = [
    { label: "Total Students", val: Math.round(30 * progress), sub: "Avg Att: 73.5%", color: NAVY_900, bg: "white", border: SLATE_200 },
    { label: "Avg Performance", val: `${(68.2 * progress).toFixed(1)}%`, sub: "Mean GPA: 2.80", color: NAVY_900, bg: "white", border: SLATE_200 },
    { label: "High Risk", val: Math.round(10 * progress), sub: "Priority review", color: "#B91C1C", bg: "#FEF2F2", border: "#FECACA" },
    { label: "Medium Risk", val: Math.round(8 * progress), sub: "Monitor closely", color: "#B45309", bg: "#FFFBEB", border: "#FDE68A" },
    { label: "Low Risk", val: Math.round(12 * progress), sub: "On-track progress", color: "#047857", bg: "#ECFDF5", border: "#A7F3D0" },
    { label: "Active Interventions", val: Math.round(5 * progress), sub: "1 completed", color: NAVY_900, bg: "white", border: SLATE_200 },
  ];

  const depts = [
    { code: "CS", perf: 67, high: 3 },
    { code: "SE", perf: 71, high: 2 },
    { code: "DS", perf: 72, high: 2 },
    { code: "EE", perf: 56, high: 2 },
    { code: "BBA", perf: 75, high: 1 },
  ];

  return (
    <SceneFade durationInFrames={660}>
      <AbsoluteFill style={{ backgroundColor: SLATE_50, padding: "52px 72px" }}>
        <TopBarBadge step="LIVE ANALYTICS DASHBOARD" title="Database-Driven Early Warning Overview" />

        {/* AI Insight Banner */}
        <div
          style={{
            display: "flex",
            alignItems: "center",
            gap: 18,
            padding: "20px 26px",
            borderRadius: 16,
            background: "linear-gradient(90deg, #EEF4FB 0%, #F0F9FF 100%)",
            border: "1px solid #ADC8EB",
            marginBottom: 26,
          }}
        >
          <div
            style={{
              width: 46,
              height: 46,
              borderRadius: 12,
              backgroundColor: NAVY_800,
              display: "flex",
              alignItems: "center",
              justifyContent: "center",
            }}
          >
            <Sparkles size={24} color={SKY_300} />
          </div>
          <div>
            <div style={{ fontSize: 14, fontWeight: 800, color: NAVY_800, letterSpacing: 0.8 }}>
              AI COHORT INSIGHT
            </div>
            <div style={{ fontSize: 21, color: NAVY_900, fontWeight: 500 }}>
              AI has identified 10 high-risk students showing attendance below 70% and declining assessment averages.
            </div>
          </div>
        </div>

        {/* 6 KPI Cards */}
        <div style={{ display: "grid", gridTemplateColumns: "repeat(6, 1fr)", gap: 18, marginBottom: 28 }}>
          {kpis.map((k) => (
            <div
              key={k.label}
              style={{
                backgroundColor: k.bg,
                border: `1px solid ${k.border}`,
                borderRadius: 16,
                padding: 20,
              }}
            >
              <div style={{ fontSize: 15, fontWeight: 600, color: SLATE_500 }}>{k.label}</div>
              <div style={{ fontSize: 40, fontWeight: 800, color: k.color, marginTop: 8 }}>{k.val}</div>
              <div style={{ fontSize: 14, color: SLATE_500, marginTop: 4 }}>{k.sub}</div>
            </div>
          ))}
        </div>

        {/* Charts Row */}
        <div style={{ display: "grid", gridTemplateColumns: "1.3fr 1fr", gap: 24, flex: 1 }}>
          <div
            style={{
              backgroundColor: "white",
              borderRadius: 18,
              border: `1px solid ${SLATE_200}`,
              padding: 28,
            }}
          >
            <div style={{ fontSize: 20, fontWeight: 700, color: NAVY_900, marginBottom: 20 }}>
              Department-Wise Performance & High-Risk Concentration
            </div>
            <div style={{ display: "flex", alignItems: "flex-end", gap: 36, height: 270, paddingTop: 20 }}>
              {depts.map((d) => {
                const h = d.perf * 2.8 * progress;
                return (
                  <div key={d.code} style={{ flex: 1, textAlign: "center" }}>
                    <div style={{ fontSize: 16, fontWeight: 700, color: NAVY_800, marginBottom: 6 }}>
                      {Math.round(d.perf * progress)}%
                    </div>
                    <div
                      style={{
                        height: h,
                        backgroundColor: NAVY_800,
                        borderRadius: "10px 10px 0 0",
                        margin: "0 auto",
                        width: "70%",
                      }}
                    />
                    <div style={{ fontSize: 18, fontWeight: 700, color: SLATE_700, marginTop: 10 }}>
                      {d.code}
                    </div>
                    <div style={{ fontSize: 14, color: "#DC2626", fontWeight: 600 }}>
                      {d.high} High Risk
                    </div>
                  </div>
                );
              })}
            </div>
          </div>

          <div
            style={{
              backgroundColor: "white",
              borderRadius: 18,
              border: `1px solid ${SLATE_200}`,
              padding: 28,
              display: "flex",
              flexDirection: "column",
              justifyContent: "space-between",
            }}
          >
            <div style={{ fontSize: 20, fontWeight: 700, color: NAVY_900 }}>
              Cohort Risk Distribution (30 Active Students)
            </div>
            {[
              { name: "Low Risk (On Track)", count: 12, pct: 40, color: "#10B981" },
              { name: "Medium Risk (Monitor)", count: 8, pct: 27, color: "#F59E0B" },
              { name: "High Risk (Flagged)", count: 10, pct: 33, color: "#EF4444" },
            ].map((row) => (
              <div key={row.name}>
                <div style={{ display: "flex", justifyContent: "space-between", fontSize: 18, fontWeight: 600, marginBottom: 8 }}>
                  <span style={{ color: NAVY_900 }}>{row.name}</span>
                  <span style={{ color: row.color }}>{row.count} students ({row.pct}%)</span>
                </div>
                <div style={{ height: 20, borderRadius: 999, backgroundColor: "#F1F5F9", overflow: "hidden" }}>
                  <div
                    style={{
                      width: `${row.pct * progress}%`,
                      height: "100%",
                      backgroundColor: row.color,
                      borderRadius: 999,
                    }}
                  />
                </div>
              </div>
            ))}
          </div>
        </div>
      </AbsoluteFill>
    </SceneFade>
  );
};

/* ---------------- SCENE 4: ML Pipeline & SHAP Explainability (0:52 - 1:18) ---------------- */
const SceneShap: React.FC = () => {
  const frame = useCurrentFrame();
  const barProgress = interpolate(frame, [30, 120], [0, 1], { extrapolateRight: "clamp" });

  const shapFeatures = [
    { label: "Current Progress Score (48.2%)", val: 0.175, inc: true },
    { label: "Attendance Percentage (55.0%)", val: 0.142, inc: true },
    { label: "Midterm Marks (44.0%)", val: 0.115, inc: true },
    { label: "Previous Semester GPA (2.00)", val: 0.084, inc: true },
    { label: "Assignment Average (52.0%)", val: 0.062, inc: true },
    { label: "Pre-Midterm Trend (-7.0)", val: 0.041, inc: true },
    { label: "Class Participation (68.0%)", val: -0.025, inc: false },
  ];

  return (
    <SceneFade durationInFrames={780}>
      <AbsoluteFill style={{ backgroundColor: SLATE_50, padding: "52px 72px" }}>
        <TopBarBadge step="EXPLAINABLE AI ENGINE" title="Model Calibration & Exact SHAP Attributions" />

        <div style={{ display: "grid", gridTemplateColumns: "1fr 1.35fr", gap: 28, flex: 1 }}>
          {/* Left: Model Comparison */}
          <div style={{ display: "flex", flexDirection: "column", gap: 20 }}>
            <div
              style={{
                backgroundColor: NAVY_900,
                color: "white",
                borderRadius: 18,
                padding: 28,
              }}
            >
              <div style={{ fontSize: 15, fontWeight: 700, color: SKY_300 }}>
                SELECTED MODEL (VALIDATION HIGH-RISK RECALL)
              </div>
              <div style={{ fontSize: 34, fontWeight: 800, marginTop: 6 }}>
                Calibrated Random Forest
              </div>
              <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1fr", gap: 14, marginTop: 22 }}>
                {[
                  { k: "High-Risk Recall", v: "89.1%" },
                  { k: "ROC-AUC (OvR)", v: "95.3%" },
                  { k: "Test Accuracy", v: "83.7%" },
                ].map((m) => (
                  <div
                    key={m.k}
                    style={{
                      backgroundColor: "rgba(255,255,255,0.1)",
                      borderRadius: 12,
                      padding: 14,
                    }}
                  >
                    <div style={{ fontSize: 13, color: "#CBD5E1" }}>{m.k}</div>
                    <div style={{ fontSize: 28, fontWeight: 800, color: SKY_300, marginTop: 4 }}>{m.v}</div>
                  </div>
                ))}
              </div>
            </div>

            <div
              style={{
                backgroundColor: "white",
                borderRadius: 18,
                border: `1px solid ${SLATE_200}`,
                padding: 26,
                flex: 1,
              }}
            >
              <div style={{ fontSize: 20, fontWeight: 700, color: NAVY_900, marginBottom: 14 }}>
                3-Model Benchmark (No Target Leakage)
              </div>
              <div style={{ fontSize: 16, color: SLATE_500, marginBottom: 16 }}>
                Final exam marks excluded at prediction time; probabilities calibrated via 3-fold CV.
              </div>
              {[
                { name: "Random Forest (Active)", recall: "89.1%", auc: "0.953", active: true },
                { name: "XGBoost Classifier", recall: "85.9%", auc: "0.941", active: false },
                { name: "Logistic Regression", recall: "82.8%", auc: "0.918", active: false },
              ].map((row) => (
                <div
                  key={row.name}
                  style={{
                    display: "flex",
                    justifyContent: "space-between",
                    padding: "14px 16px",
                    borderRadius: 10,
                    marginBottom: 8,
                    backgroundColor: row.active ? "#EEF4FB" : "#F8FAFC",
                    border: row.active ? "1px solid #ADC8EB" : `1px solid ${SLATE_200}`,
                    fontSize: 18,
                    fontWeight: row.active ? 700 : 500,
                    color: NAVY_900,
                  }}
                >
                  <span>{row.name}</span>
                  <span>Recall {row.recall} · AUC {row.auc}</span>
                </div>
              ))}
            </div>
          </div>

          {/* Right: Student SHAP Breakdown */}
          <div
            style={{
              backgroundColor: "white",
              borderRadius: 18,
              border: `1px solid ${SLATE_200}`,
              padding: 32,
              display: "flex",
              flexDirection: "column",
              justifyContent: "space-between",
            }}
          >
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
              <div>
                <div style={{ fontSize: 24, fontWeight: 800, color: NAVY_900 }}>
                  Student Profile: Ali Raza (STU-2026-001)
                </div>
                <div style={{ fontSize: 16, color: SLATE_500 }}>
                  B.S. Computer Science · Semester 5 · SHAP Feature Contributions
                </div>
              </div>
              <div
                style={{
                  padding: "8px 18px",
                  borderRadius: 999,
                  backgroundColor: "#FEF2F2",
                  border: "1px solid #FECACA",
                  color: "#B91C1C",
                  fontSize: 18,
                  fontWeight: 800,
                }}
              >
                HIGH RISK · 93.7% Confidence
              </div>
            </div>

            <div style={{ display: "flex", flexDirection: "column", gap: 14, margin: "20px 0" }}>
              {shapFeatures.map((f) => {
                const widthPct = Math.min(100, (Math.abs(f.val) / 0.18) * 100) * barProgress;
                return (
                  <div key={f.label} style={{ display: "grid", gridTemplateColumns: "330px 1fr 120px", alignItems: "center", gap: 16 }}>
                    <div style={{ fontSize: 17, fontWeight: 600, color: NAVY_900 }}>{f.label}</div>
                    <div style={{ height: 22, backgroundColor: "#F1F5F9", borderRadius: 8, overflow: "hidden" }}>
                      <div
                        style={{
                          width: `${widthPct}%`,
                          height: "100%",
                          backgroundColor: f.inc ? "#EF4444" : "#10B981",
                          borderRadius: 8,
                        }}
                      />
                    </div>
                    <div
                      style={{
                        fontSize: 16,
                        fontWeight: 700,
                        textAlign: "right",
                        color: f.inc ? "#DC2626" : "#059669",
                      }}
                    >
                      {f.val > 0 ? `+${f.val.toFixed(3)}` : f.val.toFixed(3)}
                    </div>
                  </div>
                );
              })}
            </div>

            <div
              style={{
                borderRadius: 12,
                backgroundColor: "#EEF4FB",
                border: "1px solid #D5E3F5",
                padding: 18,
                fontSize: 18,
                color: NAVY_900,
                lineHeight: 1.45,
              }}
            >
              <strong>Teacher Explanation:</strong> Attendance (55%) and current assessment scores are the primary
              factors contributing to this elevated risk estimate. Recommended: attendance follow-up and midterm recovery tutoring.
            </div>
          </div>
        </div>
      </AbsoluteFill>
    </SceneFade>
  );
};

/* ---------------- SCENE 5: Interventions Workflow (1:18 - 1:36) ---------------- */
const SceneInterventions: React.FC = () => {
  const frame = useCurrentFrame();
  const stage = frame < 180 ? 0 : frame < 360 ? 1 : 2;

  const cards = [
    {
      status: "PENDING",
      title: "Midterm Recovery Tutoring Plan",
      student: "Ali Raza (STU-2026-001)",
      cat: "Extra tutoring",
      note: "Support plan initialized from SHAP early-warning indicators.",
      activeIdx: 0,
    },
    {
      status: "IN_PROGRESS",
      title: "Weekly Attendance & Engagement Check-in",
      student: "Hamza Tariq (STU-2026-005)",
      cat: "Attendance follow-up",
      note: "Student attended initial faculty consultation and started bi-weekly check-ins.",
      activeIdx: 1,
    },
    {
      status: "COMPLETED",
      title: "Academic Advising & Study Load Review",
      student: "Usman Ghani (STU-2026-007)",
      cat: "Academic counseling",
      note: "Completed advising plan and improved recent quiz attendance to 84%.",
      activeIdx: 2,
    },
  ];

  return (
    <SceneFade durationInFrames={540}>
      <AbsoluteFill style={{ backgroundColor: SLATE_50, padding: "56px 80px" }}>
        <TopBarBadge step="INTERVENTION TRACKING" title="Structured Faculty Support Plans & Progress Timeline" />

        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1fr", gap: 28, marginTop: 20 }}>
          {cards.map((c, idx) => {
            const highlighted = idx === stage;
            return (
              <div
                key={c.title}
                style={{
                  backgroundColor: "white",
                  borderRadius: 20,
                  padding: 32,
                  border: highlighted ? `2px solid ${NAVY_600}` : `1px solid ${SLATE_200}`,
                  boxShadow: highlighted
                    ? "0 16px 32px -8px rgba(15, 37, 71, 0.16)"
                    : "0 4px 12px rgba(15, 37, 71, 0.05)",
                  display: "flex",
                  flexDirection: "column",
                  justifyContent: "space-between",
                  height: 540,
                }}
              >
                <div>
                  <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 18 }}>
                    <span style={{ fontSize: 15, fontWeight: 700, color: NAVY_600, textTransform: "uppercase" }}>
                      {c.cat}
                    </span>
                    <span
                      style={{
                        padding: "6px 14px",
                        borderRadius: 999,
                        fontSize: 14,
                        fontWeight: 700,
                        backgroundColor:
                          c.status === "COMPLETED"
                            ? "#ECFDF5"
                            : c.status === "IN_PROGRESS"
                            ? "#EFF6FF"
                            : "#F1F5F9",
                        color:
                          c.status === "COMPLETED"
                            ? "#047857"
                            : c.status === "IN_PROGRESS"
                            ? "#1D4ED8"
                            : SLATE_700,
                      }}
                    >
                      {c.status.replace("_", " ")}
                    </span>
                  </div>
                  <div style={{ fontSize: 26, fontWeight: 800, color: NAVY_900, lineHeight: 1.25 }}>
                    {c.title}
                  </div>
                  <div style={{ fontSize: 18, color: SLATE_500, marginTop: 10 }}>{c.student}</div>
                </div>

                <div style={{ borderTop: `1px solid ${SLATE_200}`, paddingTop: 20 }}>
                  <div style={{ fontSize: 14, fontWeight: 700, color: SLATE_500, marginBottom: 8 }}>
                    LATEST PROGRESS NOTE
                  </div>
                  <div
                    style={{
                      backgroundColor: SLATE_50,
                      borderRadius: 12,
                      padding: 18,
                      fontSize: 18,
                      color: SLATE_700,
                      lineHeight: 1.45,
                    }}
                  >
                    {c.note}
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      </AbsoluteFill>
    </SceneFade>
  );
};

/* ---------------- SCENE 6: CSV Import, Privacy & Reports (1:36 - 1:50) ---------------- */
const SceneReportsAndSecurity: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  const features = [
    {
      icon: FileSpreadsheet,
      title: "3-Step CSV Import Wizard",
      desc: "Interactive column mapping, range validation, missing-value check & duplicate protection without silent overwrites.",
    },
    {
      icon: FileText,
      title: "Institutional PDF & CSV Reports",
      desc: "One-click ReportLab PDF & UTF-8 CSV exports generated directly from live PostgreSQL cohort statistics.",
    },
    {
      icon: ShieldCheck,
      title: "Role-Based Privacy & Audit Trail",
      desc: "Admin, Teacher & Student portals backed by Argon2, JWT, rate limiting, and strict student record isolation.",
    },
  ];

  return (
    <SceneFade durationInFrames={420}>
      <AbsoluteFill style={{ backgroundColor: SLATE_50, padding: "56px 80px" }}>
        <TopBarBadge step="DATA GOVERNANCE & REPORTING" title="CSV Imports, Security & Institutional Exports" />
        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1fr", gap: 30, marginTop: 30 }}>
          {features.map((f, i) => {
            const Icon = f.icon;
            const s = spring({ frame: Math.max(0, frame - i * 20), fps, config: { damping: 14 } });
            return (
              <div
                key={f.title}
                style={{
                  backgroundColor: "white",
                  borderRadius: 20,
                  padding: 36,
                  border: `1px solid ${SLATE_200}`,
                  transform: `translateY(${(1 - s) * 30}px)`,
                  opacity: s,
                  height: 460,
                  display: "flex",
                  flexDirection: "column",
                  justifyContent: "space-between",
                }}
              >
                <div>
                  <div
                    style={{
                      width: 64,
                      height: 64,
                      borderRadius: 16,
                      backgroundColor: "#EEF4FB",
                      display: "flex",
                      alignItems: "center",
                      justifyContent: "center",
                      marginBottom: 24,
                    }}
                  >
                    <Icon size={32} color={NAVY_800} />
                  </div>
                  <div style={{ fontSize: 28, fontWeight: 800, color: NAVY_900, marginBottom: 14 }}>
                    {f.title}
                  </div>
                  <div style={{ fontSize: 20, color: SLATE_700, lineHeight: 1.5 }}>{f.desc}</div>
                </div>
                <div style={{ display: "flex", alignItems: "center", gap: 10, color: "#059669", fontSize: 18, fontWeight: 700 }}>
                  <CheckCircle2 size={22} /> Verified in Automated Pytest Suite
                </div>
              </div>
            );
          })}
        </div>
      </AbsoluteFill>
    </SceneFade>
  );
};

/* ---------------- SCENE 7: Closing Summary (1:50 - 2:00) ---------------- */
const SceneClosing: React.FC = () => {
  return (
    <SceneFade durationInFrames={300}>
      <AbsoluteFill
        style={{
          background: `linear-gradient(135deg, ${NAVY_900} 0%, ${NAVY_800} 60%, ${NAVY_600} 100%)`,
          color: "white",
          alignItems: "center",
          justifyContent: "center",
          textAlign: "center",
          padding: 90,
        }}
      >
        <div
          style={{
            width: 84,
            height: 84,
            borderRadius: 22,
            backgroundColor: "rgba(255,255,255,0.12)",
            border: "1px solid rgba(255,255,255,0.22)",
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            marginBottom: 28,
          }}
        >
          <GraduationCap size={46} color={SKY_300} />
        </div>
        <h2 style={{ fontSize: 64, fontWeight: 800, margin: 0 }}>EduPredict AI</h2>
        <p style={{ fontSize: 28, color: "#BAE6FD", maxWidth: 1100, marginTop: 18, lineHeight: 1.4 }}>
          Explainable AI as a decision-support partner for university faculty — empowering timely mentoring,
          not automated student judgment.
        </p>
        <div
          style={{
            marginTop: 40,
            padding: "14px 30px",
            borderRadius: 999,
            backgroundColor: "rgba(255,255,255,0.12)",
            border: "1px solid rgba(255,255,255,0.2)",
            fontSize: 20,
            fontWeight: 600,
            color: "white",
          }}
        >
          Next.js · FastAPI · Neon PostgreSQL · Scikit-learn · XGBoost · TreeSHAP
        </div>
      </AbsoluteFill>
    </SceneFade>
  );
};

/* ---------------- MASTER 2-MINUTE COMPOSITION (3600 frames @ 30fps) ---------------- */
export const EduPredictDemo: React.FC = () => {
  return (
    <AbsoluteFill style={{ backgroundColor: NAVY_900 }}>
      <Sequence from={0} durationInFrames={450}>
        <SceneIntro />
      </Sequence>
      <Sequence from={450} durationInFrames={450}>
        <SceneArchitecture />
      </Sequence>
      <Sequence from={900} durationInFrames={660}>
        <SceneDashboard />
      </Sequence>
      <Sequence from={1560} durationInFrames={780}>
        <SceneShap />
      </Sequence>
      <Sequence from={2340} durationInFrames={540}>
        <SceneInterventions />
      </Sequence>
      <Sequence from={2880} durationInFrames={420}>
        <SceneReportsAndSecurity />
      </Sequence>
      <Sequence from={3300} durationInFrames={300}>
        <SceneClosing />
      </Sequence>
    </AbsoluteFill>
  );
};
