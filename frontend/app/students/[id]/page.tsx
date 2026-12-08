"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { ArrowLeft, BrainCircuit, Calendar, ClipboardPlus, RefreshCw } from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { AppShell } from "@/components/layout/AppShell";
import { Button, Card, CardHeader, Input, Modal, RiskBadge, Select, Skeleton } from "@/components/ui/primitives";
import { useAuth } from "@/hooks/useAuth";
import { api, ApiError } from "@/lib/api";
import { formatDateShort } from "@/lib/utils";
import { StudentDetail } from "@/types";

export default function StudentDetailPage() {
  const { id } = useParams<{ id: string }>();
  const { user } = useAuth();
  const [data, setData] = useState<StudentDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [regenerating, setRegenerating] = useState(false);

  const [ivModalOpen, setIvModalOpen] = useState(false);
  const [ivForm, setIvForm] = useState({
    category: "Academic counseling",
    title: "",
    description: "",
    due_date: new Date(Date.now() + 14 * 86400000).toISOString().slice(0, 10),
  });

  const loadDetail = () => {
    setLoading(true);
    api
      .get<StudentDetail>(`/api/students/${id}`)
      .then(setData)
      .catch((err) => setError(err instanceof ApiError ? err.message : "Unable to load student profile."))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    loadDetail();
  }, [id]);

  const handleRegeneratePrediction = async () => {
    if (!data) return;
    setRegenerating(true);
    try {
      await api.post("/api/predictions/generate", { student_id: data.profile.id });
      loadDetail();
    } catch (err) {
      alert(err instanceof ApiError ? err.message : "Prediction failed.");
    } finally {
      setRegenerating(false);
    }
  };

  const handleCreateIntervention = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!data) return;
    try {
      await api.post("/api/interventions", {
        student_id: data.profile.id,
        prediction_id: data.predictions[0]?.id || null,
        ...ivForm,
      });
      setIvModalOpen(false);
      loadDetail();
    } catch (err) {
      alert(err instanceof ApiError ? err.message : "Failed to create intervention.");
    }
  };

  const latestPred = data?.predictions?.[0];

  return (
    <AppShell>
      <div className="space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <Link
            href={user?.role === "STUDENT" ? "/dashboard" : "/students"}
            className="inline-flex items-center gap-1.5 text-xs font-medium text-navy-700 hover:underline"
          >
            <ArrowLeft className="h-3.5 w-3.5" /> Back
          </Link>

          {user?.role !== "STUDENT" && data && (
            <div className="flex items-center gap-2">
              <Button variant="outline" size="sm" onClick={handleRegeneratePrediction} disabled={regenerating}>
                <RefreshCw className={`h-3.5 w-3.5 ${regenerating ? "animate-spin" : ""}`} />
                Refresh AI Prediction
              </Button>
              <Button size="sm" onClick={() => setIvModalOpen(true)}>
                <ClipboardPlus className="h-3.5 w-3.5" /> Create Intervention
              </Button>
            </div>
          )}
        </div>

        {loading ? (
          <Skeleton className="h-64" />
        ) : error ? (
          <div className="rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700">{error}</div>
        ) : data ? (
          <>
            {/* Header Summary Card */}
            <Card className="p-6">
              <div className="flex flex-wrap items-start justify-between gap-4">
                <div>
                  <div className="flex items-center gap-3">
                    <h1 className="text-xl font-bold text-navy-900">{data.profile.full_name}</h1>
                    <RiskBadge risk={data.profile.latest_risk_category} />
                  </div>
                  <p className="mt-1 text-xs text-slate-500">
                    {data.profile.student_code} · {data.profile.degree_program} · {data.profile.department_name} · Semester{" "}
                    {data.profile.current_semester} · Enrolled {formatDateShort(data.profile.enrollment_date)}
                  </p>
                </div>
                <div className="text-right text-xs text-slate-500">
                  <div>Email: {data.profile.email}</div>
                  <div>Advisor: {data.profile.advisor_name || "Unassigned"}</div>
                </div>
              </div>

              <div className="mt-5 grid gap-3 border-t border-slate-100 pt-5 sm:grid-cols-3 lg:grid-cols-6">
                <div>
                  <div className="text-[11px] text-slate-500">Attendance</div>
                  <div className="text-lg font-bold text-navy-900">{data.profile.attendance_percentage}%</div>
                </div>
                <div>
                  <div className="text-[11px] text-slate-500">Quiz Average</div>
                  <div className="text-lg font-bold text-navy-900">{data.profile.quiz_average}%</div>
                </div>
                <div>
                  <div className="text-[11px] text-slate-500">Assignment Avg</div>
                  <div className="text-lg font-bold text-navy-900">{data.profile.assignment_average}%</div>
                </div>
                <div>
                  <div className="text-[11px] text-slate-500">Midterm Marks</div>
                  <div className="text-lg font-bold text-navy-900">{data.profile.midterm_marks}%</div>
                </div>
                <div>
                  <div className="text-[11px] text-slate-500">Prev GPA</div>
                  <div className="text-lg font-bold text-navy-900">{data.profile.previous_semester_gpa.toFixed(2)}</div>
                </div>
                <div>
                  <div className="text-[11px] text-slate-500">Current GPA</div>
                  <div className="text-lg font-bold text-navy-900">{data.profile.current_semester_gpa.toFixed(2)}</div>
                </div>
              </div>
            </Card>

            {/* SHAP Explanation + GPA History */}
            <div className="grid gap-6 lg:grid-cols-2">
              <Card>
                <CardHeader
                  title="Explainable AI (SHAP Feature Contributions)"
                  subtitle={
                    latestPred
                      ? `${latestPred.algorithm_name} (${latestPred.model_version}) · Calibrated confidence ${(
                          latestPred.calibrated_confidence * 100
                        ).toFixed(0)}%`
                      : "No prediction yet"
                  }
                />
                {latestPred ? (
                  <div className="space-y-4 p-5">
                    <div className="rounded-lg border border-navy-100 bg-navy-50/50 p-3 text-xs text-navy-900">
                      {latestPred.summary_explanation}
                    </div>
                    <div className="h-56">
                      <ResponsiveContainer width="100%" height="100%">
                        <BarChart data={latestPred.explanations} layout="vertical" margin={{ left: 30 }}>
                          <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                          <XAxis type="number" tick={{ fontSize: 10 }} />
                          <YAxis type="category" dataKey="feature_label" width={140} tick={{ fontSize: 10 }} />
                          <Tooltip />
                          <Bar dataKey="shap_value" name="SHAP Impact">
                            {latestPred.explanations.map((item, idx) => (
                              <Cell
                                key={idx}
                                fill={item.direction === "INCREASES_RISK" ? "#EF4444" : "#10B981"}
                              />
                            ))}
                          </Bar>
                        </BarChart>
                      </ResponsiveContainer>
                    </div>
                  </div>
                ) : null}
              </Card>

              <Card>
                <CardHeader title="Semester GPA & Performance History" subtitle="Multi-term academic trajectory" />
                <div className="h-72 p-4">
                  <ResponsiveContainer width="100%" height="100%">
                    <LineChart data={data.gpa_history}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                      <XAxis dataKey="semester" tick={{ fontSize: 11 }} />
                      <YAxis domain={[0, 4]} tick={{ fontSize: 11 }} />
                      <Tooltip />
                      <Line type="monotone" dataKey="current_gpa" name="Semester GPA" stroke="#0F2547" strokeWidth={2.5} />
                    </LineChart>
                  </ResponsiveContainer>
                </div>
              </Card>
            </div>

            {/* Recommended Actions & Interventions */}
            <div className="grid gap-6 lg:grid-cols-2">
              <Card>
                <CardHeader title="Recommended Academic Support" subtitle="Decision-support next steps" />
                <div className="space-y-2.5 p-5">
                  {latestPred?.recommended_actions.map((act, i) => (
                    <div key={i} className="flex items-start gap-2.5 rounded-lg border border-slate-200 p-3 text-xs text-slate-700">
                      <BrainCircuit className="mt-0.5 h-4 w-4 shrink-0 text-navy-600" />
                      <span>{act}</span>
                    </div>
                  ))}
                </div>
              </Card>

              <Card>
                <CardHeader title="Interventions & Advising History" subtitle="Active and completed plans" />
                <div className="divide-y divide-slate-100">
                  {data.interventions.length === 0 ? (
                    <div className="p-5 text-xs text-slate-500">No interventions logged for this student yet.</div>
                  ) : (
                    data.interventions.map((iv) => (
                      <div key={iv.id} className="p-4">
                        <div className="flex items-center justify-between gap-2">
                          <span className="text-xs font-semibold text-navy-900">{iv.title}</span>
                          <span className="rounded-full bg-slate-100 px-2 py-0.5 text-[10px] font-semibold text-slate-700">
                            {iv.status}
                          </span>
                        </div>
                        <div className="mt-1 text-xs text-slate-600">{iv.description}</div>
                        <div className="mt-1.5 flex items-center gap-3 text-[11px] text-slate-400">
                          <span>{iv.category}</span>
                          <span>Due {formatDateShort(iv.due_date)}</span>
                        </div>
                      </div>
                    ))
                  )}
                </div>
              </Card>
            </div>

            {/* Attendance & Assessment History */}
            <div className="grid gap-6 lg:grid-cols-2">
              <Card>
                <CardHeader title="Recent Attendance Records" subtitle="Weekly attendance snapshots" />
                <div className="divide-y divide-slate-100">
                  {data.attendance_history.map((a) => (
                    <div key={a.id} className="flex items-center justify-between px-5 py-3 text-xs">
                      <div className="flex items-center gap-2">
                        <Calendar className="h-3.5 w-3.5 text-slate-400" />
                        <span className="font-medium text-navy-900">{formatDateShort(a.record_date)}</span>
                        <span className="text-slate-500">({a.course_code})</span>
                      </div>
                      <span
                        className={`rounded-full px-2 py-0.5 text-[10px] font-semibold ${
                          a.status === "PRESENT"
                            ? "bg-emerald-50 text-emerald-700"
                            : a.status === "LATE"
                            ? "bg-amber-50 text-amber-700"
                            : "bg-red-50 text-red-700"
                        }`}
                      >
                        {a.status}
                      </span>
                    </div>
                  ))}
                </div>
              </Card>

              <Card>
                <CardHeader title="Assessment History" subtitle="Quizzes, assignments, and midterm marks" />
                <div className="divide-y divide-slate-100">
                  {data.assessment_history.map((a) => (
                    <div key={a.id} className="flex items-center justify-between px-5 py-3 text-xs">
                      <div>
                        <div className="font-medium text-navy-900">{a.title}</div>
                        <div className="text-[11px] text-slate-500">
                          {a.assessment_type} · {formatDateShort(a.assessed_at)}
                        </div>
                      </div>
                      <span className="font-semibold text-navy-800">
                        {a.score} / {a.max_score}
                      </span>
                    </div>
                  ))}
                </div>
              </Card>
            </div>
          </>
        ) : null}
      </div>

      <Modal
        open={ivModalOpen}
        onClose={() => setIvModalOpen(false)}
        title="Create Academic Support Plan"
        subtitle={`Assign a structured intervention for ${data?.profile.full_name || ""}`}
      >
        <form onSubmit={handleCreateIntervention} className="space-y-4">
          <div>
            <label className="mb-1 block text-xs font-semibold text-slate-700">Category</label>
            <Select
              className="w-full"
              value={ivForm.category}
              onChange={(e) => setIvForm({ ...ivForm, category: e.target.value })}
            >
              <option value="Academic counseling">Academic counseling</option>
              <option value="Additional learning resources">Additional learning resources</option>
              <option value="Assignment support">Assignment support</option>
              <option value="Extra tutoring">Extra tutoring</option>
              <option value="Attendance follow-up">Attendance follow-up</option>
              <option value="Teacher consultation">Teacher consultation</option>
            </Select>
          </div>
          <div>
            <label className="mb-1 block text-xs font-semibold text-slate-700">Plan Title</label>
            <Input
              required
              placeholder="e.g., Weekly Midterm Recovery Tutoring"
              value={ivForm.title}
              onChange={(e) => setIvForm({ ...ivForm, title: e.target.value })}
            />
          </div>
          <div>
            <label className="mb-1 block text-xs font-semibold text-slate-700">Support Description</label>
            <textarea
              required
              rows={3}
              value={ivForm.description}
              onChange={(e) => setIvForm({ ...ivForm, description: e.target.value })}
              className="w-full rounded-lg border border-slate-200 p-2.5 text-sm focus:border-navy-500 focus:outline-none"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs font-semibold text-slate-700">Target Due Date</label>
            <Input
              type="date"
              required
              value={ivForm.due_date}
              onChange={(e) => setIvForm({ ...ivForm, due_date: e.target.value })}
            />
          </div>
          <div className="flex justify-end gap-2">
            <Button type="button" variant="outline" onClick={() => setIvModalOpen(false)}>
              Cancel
            </Button>
            <Button type="submit">Create Support Plan</Button>
          </div>
        </form>
      </Modal>
    </AppShell>
  );
}
