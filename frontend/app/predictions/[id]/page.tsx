"use client";

import React, { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { ArrowLeft, CheckCircle2, ClipboardCheck, ShieldAlert } from "lucide-react";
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
import { Button, Card, CardHeader, RiskBadge, Skeleton } from "@/components/ui/primitives";
import { api, ApiError } from "@/lib/api";
import { formatDateShort } from "@/lib/utils";
import { Prediction, StudentDetail } from "@/types";

export default function PredictionDetailPage() {
  const { id } = useParams<{ id: string }>();
  const [pred, setPred] = useState<Prediction | null>(null);
  const [studentDetail, setStudentDetail] = useState<StudentDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [reviewNotes, setReviewNotes] = useState("");
  const [reviewing, setReviewing] = useState(false);

  const loadData = useCallback(async () => {
    setLoading(true);
    try {
      const p = await api.get<Prediction>(`/api/predictions/${id}`);
      setPred(p);
      setReviewNotes(p.review_notes || "");
      if (p.student_id) {
        const s = await api.get<StudentDetail>(`/api/students/${p.student_id}`);
        setStudentDetail(s);
      }
    } catch {
      // handled in UI
    } finally {
      setLoading(false);
    }
  }, [id]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const handleMarkReviewed = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!pred?.id) return;
    setReviewing(true);
    try {
      const updated = await api.post<Prediction>(`/api/predictions/${pred.id}/review`, {
        review_notes: reviewNotes,
      });
      setPred(updated);
    } catch (err) {
      alert(err instanceof ApiError ? err.message : "Failed to save review.");
    } finally {
      setReviewing(false);
    }
  };

  return (
    <AppShell>
      <div className="space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <Link href="/predictions" className="inline-flex items-center gap-1.5 text-xs font-medium text-navy-700 hover:underline">
            <ArrowLeft className="h-3.5 w-3.5" /> Back to AI Predictions
          </Link>
          {pred?.student_id && (
            <Link
              href={`/students/${pred.student_id}`}
              className="text-xs font-semibold text-navy-700 hover:underline"
            >
              Open Full Student Profile →
            </Link>
          )}
        </div>

        {loading || !pred ? (
          <Skeleton className="h-72" />
        ) : (
          <>
            {/* 1 & 2 & 3. Risk Category, Score, Academic Summary */}
            <Card className="p-6">
              <div className="flex flex-wrap items-start justify-between gap-4">
                <div>
                  <div className="flex items-center gap-3">
                    <h1 className="text-xl font-bold text-navy-900">{pred.student_name}</h1>
                    <RiskBadge risk={pred.risk_category} />
                  </div>
                  <p className="mt-1 text-xs text-slate-500">
                    {pred.student_code} · {pred.department_name} · Semester {pred.semester} · Model{" "}
                    {pred.algorithm_name} ({pred.model_version})
                  </p>
                </div>
                <div className="rounded-xl border border-navy-100 bg-navy-50/70 px-4 py-2.5 text-right">
                  <div className="text-[11px] font-medium text-slate-500">Calibrated Confidence</div>
                  <div className="text-2xl font-bold text-navy-900">
                    {(pred.calibrated_confidence * 100).toFixed(1)}%
                  </div>
                </div>
              </div>

              <div className="mt-4 rounded-xl border border-slate-200 bg-slate-50/80 p-4 text-xs leading-relaxed text-slate-700">
                <span className="font-semibold text-navy-900">AI Decision-Support Explanation: </span>
                {pred.summary_explanation}
              </div>

              <div className="mt-5 grid gap-4 border-t border-slate-100 pt-4 sm:grid-cols-4">
                <div>
                  <div className="text-[11px] text-slate-500">Attendance</div>
                  <div className="text-base font-bold text-navy-900">{pred.attendance_percentage}%</div>
                </div>
                <div>
                  <div className="text-[11px] text-slate-500">Average Marks</div>
                  <div className="text-base font-bold text-navy-900">{pred.average_marks}%</div>
                </div>
                <div>
                  <div className="text-[11px] text-slate-500">Previous GPA</div>
                  <div className="text-base font-bold text-navy-900">{pred.previous_semester_gpa?.toFixed(2)}</div>
                </div>
                <div>
                  <div className="text-[11px] text-slate-500">Class Probabilities</div>
                  <div className="text-xs font-semibold text-slate-700">
                    L: {((pred.probabilities.LOW || 0) * 100).toFixed(0)}% · M:{" "}
                    {((pred.probabilities.MEDIUM || 0) * 100).toFixed(0)}% · H:{" "}
                    {((pred.probabilities.HIGH || 0) * 100).toFixed(0)}%
                  </div>
                </div>
              </div>
            </Card>

            {/* 4. SHAP Feature Importance & Explanations */}
            <div className="grid gap-6 lg:grid-cols-2">
              <Card>
                <CardHeader
                  title="SHAP Feature Importance"
                  subtitle="Red bars push risk higher; green bars protect against risk"
                />
                <div className="h-72 p-4">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={pred.explanations} layout="vertical" margin={{ left: 30 }}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                      <XAxis type="number" tick={{ fontSize: 10 }} />
                      <YAxis type="category" dataKey="feature_label" width={145} tick={{ fontSize: 10 }} />
                      <Tooltip />
                      <Bar dataKey="shap_value" name="SHAP Contribution">
                        {pred.explanations.map((entry, idx) => (
                          <Cell
                            key={idx}
                            fill={entry.direction === "INCREASES_RISK" ? "#EF4444" : "#10B981"}
                          />
                        ))}
                      </Bar>
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </Card>

              <Card>
                <CardHeader
                  title="Teacher-Readable Factor Breakdown"
                  subtitle="Relative contribution of each academic indicator"
                />
                <div className="divide-y divide-slate-100">
                  {pred.explanations.map((item) => (
                    <div key={item.feature_name} className="px-5 py-3">
                      <div className="flex items-center justify-between text-xs">
                        <span className="font-semibold text-navy-900">
                          {item.feature_label} ({item.feature_value})
                        </span>
                        <span
                          className={`rounded-full px-2 py-0.5 text-[10px] font-semibold ${
                            item.direction === "INCREASES_RISK"
                              ? "bg-red-50 text-red-700"
                              : "bg-emerald-50 text-emerald-700"
                          }`}
                        >
                          {item.direction === "INCREASES_RISK" ? "Increases Risk" : "Reduces Risk"} ·{" "}
                          {item.relative_importance_pct}%
                        </span>
                      </div>
                      <p className="mt-1 text-xs text-slate-600">{item.human_explanation}</p>
                    </div>
                  ))}
                </div>
              </Card>
            </div>

            {/* 5 & 6 & 7. Performance Trend, Attendance History, Assessment History */}
            {studentDetail && (
              <div className="grid gap-6 lg:grid-cols-3">
                <Card>
                  <CardHeader title="Performance Trend" subtitle="Historical GPA trajectory" />
                  <div className="h-56 p-4">
                    <ResponsiveContainer width="100%" height="100%">
                      <LineChart data={studentDetail.gpa_history}>
                        <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                        <XAxis dataKey="semester" tick={{ fontSize: 10 }} />
                        <YAxis domain={[0, 4]} tick={{ fontSize: 10 }} />
                        <Tooltip />
                        <Line type="monotone" dataKey="current_gpa" stroke="#0F2547" strokeWidth={2} />
                      </LineChart>
                    </ResponsiveContainer>
                  </div>
                </Card>

                <Card>
                  <CardHeader title="Attendance History" subtitle="Recent course check-ins" />
                  <div className="max-h-56 divide-y divide-slate-100 overflow-y-auto">
                    {studentDetail.attendance_history.map((a) => (
                      <div key={a.id} className="flex items-center justify-between px-4 py-2.5 text-xs">
                        <span>{formatDateShort(a.record_date)}</span>
                        <span className="font-semibold">{a.status}</span>
                      </div>
                    ))}
                  </div>
                </Card>

                <Card>
                  <CardHeader title="Assessment History" subtitle="Quizzes, assignments, and exams" />
                  <div className="max-h-56 divide-y divide-slate-100 overflow-y-auto">
                    {studentDetail.assessment_history.map((a) => (
                      <div key={a.id} className="flex items-center justify-between px-4 py-2.5 text-xs">
                        <div>
                          <div className="font-medium text-navy-900">{a.title}</div>
                          <div className="text-[10px] text-slate-400">{a.assessment_type}</div>
                        </div>
                        <span className="font-semibold text-navy-800">{a.score}%</span>
                      </div>
                    ))}
                  </div>
                </Card>
              </div>
            )}

            {/* 8 & 9. Suggested Support & Teacher Review */}
            <div className="grid gap-6 lg:grid-cols-2">
              <Card>
                <CardHeader
                  title="Suggested Academic Support"
                  subtitle="Recommended supportive actions (non-punitive)"
                />
                <div className="space-y-2.5 p-5">
                  {pred.recommended_actions.map((rec, i) => (
                    <div key={i} className="flex items-start gap-2.5 rounded-lg border border-navy-100 bg-navy-50/40 p-3 text-xs text-navy-900">
                      <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0 text-navy-600" />
                      <span>{rec}</span>
                    </div>
                  ))}
                </div>
              </Card>

              <Card>
                <CardHeader
                  title="Teacher Review & Sign-Off"
                  subtitle="Document faculty assessment and mark this prediction as reviewed"
                />
                <form onSubmit={handleMarkReviewed} className="space-y-4 p-5">
                  {pred.reviewed_at && (
                    <div className="flex items-center gap-2 rounded-lg border border-emerald-200 bg-emerald-50 p-3 text-xs font-medium text-emerald-800">
                      <CheckCircle2 className="h-4 w-4" />
                      Reviewed by {pred.reviewed_by_name || "Faculty"} on {formatDateShort(pred.reviewed_at)}
                    </div>
                  )}
                  <div>
                    <label className="mb-1 block text-xs font-semibold text-slate-700">
                      Faculty Review Notes
                    </label>
                    <textarea
                      rows={3}
                      value={reviewNotes}
                      onChange={(e) => setReviewNotes(e.target.value)}
                      placeholder="Record advising observations or planned follow-up..."
                      className="w-full rounded-lg border border-slate-200 p-2.5 text-sm focus:border-navy-500 focus:outline-none"
                    />
                  </div>
                  <div className="flex items-center justify-between gap-2">
                    <Button type="submit" disabled={reviewing}>
                      <ClipboardCheck className="h-4 w-4" />
                      {reviewing ? "Saving..." : pred.reviewed_at ? "Update Review" : "Mark as Reviewed"}
                    </Button>
                    <Link
                      href={`/interventions?student_id=${pred.student_id}&prediction_id=${pred.id}`}
                      className="text-xs font-semibold text-navy-700 hover:underline"
                    >
                      Create Support Plan →
                    </Link>
                  </div>
                </form>
              </Card>
            </div>
          </>
        )}
      </div>
    </AppShell>
  );
}
