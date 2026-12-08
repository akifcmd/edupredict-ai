"use client";

import React, { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { BrainCircuit, CheckCircle2, Play, SlidersHorizontal } from "lucide-react";
import { AppShell } from "@/components/layout/AppShell";
import {
  Button,
  Card,
  EmptyState,
  Input,
  Modal,
  RiskBadge,
  Select,
  Skeleton,
} from "@/components/ui/primitives";
import { api, ApiError } from "@/lib/api";
import { formatDateShort } from "@/lib/utils";
import { Department, Prediction } from "@/types";

export default function PredictionsPage() {
  const [predictions, setPredictions] = useState<Prediction[]>([]);
  const [departments, setDepartments] = useState<Department[]>([]);
  const [loading, setLoading] = useState(true);
  const [batchRunning, setBatchRunning] = useState(false);

  const [riskFilter, setRiskFilter] = useState("");
  const [deptFilter, setDeptFilter] = useState("");
  const [semFilter, setSemFilter] = useState("");
  const [reviewFilter, setReviewFilter] = useState("");

  // What-If ML Simulator Modal
  const [simOpen, setSimOpen] = useState(false);
  const [simLoading, setSimLoading] = useState(false);
  const [simResult, setSimResult] = useState<Prediction | null>(null);
  const [simInput, setSimInput] = useState({
    attendance_percentage: "62",
    quiz_average: "58",
    assignment_average: "61",
    midterm_marks: "52",
    previous_semester_gpa: "2.35",
    participation_score: "60",
  });

  const loadPredictions = useCallback(() => {
    setLoading(true);
    const qs = new URLSearchParams({ latest_only: "true" });
    if (riskFilter) qs.set("risk_category", riskFilter);
    if (deptFilter) qs.set("department_code", deptFilter);
    if (semFilter) qs.set("semester", semFilter);
    if (reviewFilter) qs.set("reviewed", reviewFilter);
    api
      .get<Prediction[]>(`/api/predictions?${qs.toString()}`)
      .then(setPredictions)
      .catch(() => {})
      .finally(() => setLoading(false));
  }, [riskFilter, deptFilter, semFilter, reviewFilter]);

  useEffect(() => {
    api.get<Department[]>("/api/departments").then(setDepartments).catch(() => {});
  }, []);

  useEffect(() => {
    loadPredictions();
  }, [loadPredictions]);

  const handleBatchRun = async () => {
    setBatchRunning(true);
    try {
      await api.post("/api/predictions/batch");
      loadPredictions();
    } catch (err) {
      alert(err instanceof ApiError ? err.message : "Batch prediction failed.");
    } finally {
      setBatchRunning(false);
    }
  };

  const handleSimulate = async (e: React.FormEvent) => {
    e.preventDefault();
    setSimLoading(true);
    try {
      const res = await api.post<Prediction>("/api/predictions/generate", {
        attendance_percentage: Number(simInput.attendance_percentage),
        quiz_average: Number(simInput.quiz_average),
        assignment_average: Number(simInput.assignment_average),
        midterm_marks: Number(simInput.midterm_marks),
        previous_semester_gpa: Number(simInput.previous_semester_gpa),
        participation_score: Number(simInput.participation_score),
        save_to_db: false,
      });
      setSimResult(res);
    } catch (err) {
      alert(err instanceof ApiError ? err.message : "Simulation failed.");
    } finally {
      setSimLoading(false);
    }
  };

  return (
    <AppShell>
      <div className="space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h1 className="text-xl font-bold text-navy-900">AI Risk Predictions</h1>
            <p className="text-xs text-slate-500">
              Calibrated risk predictions with SHAP explainability. Click any row to review contributing factors.
            </p>
          </div>
          <div className="flex items-center gap-2">
            <Button variant="outline" size="sm" onClick={() => setSimOpen(true)}>
              <SlidersHorizontal className="h-3.5 w-3.5" /> What-If Risk Simulator
            </Button>
            <Button size="sm" onClick={handleBatchRun} disabled={batchRunning}>
              <Play className="h-3.5 w-3.5" />
              {batchRunning ? "Running Batch..." : "Re-evaluate Cohort"}
            </Button>
          </div>
        </div>

        {/* Filter Bar */}
        <Card className="grid gap-3 p-4 sm:grid-cols-2 lg:grid-cols-4">
          <Select value={riskFilter} onChange={(e) => setRiskFilter(e.target.value)}>
            <option value="">All Risk Categories</option>
            <option value="HIGH">High Risk</option>
            <option value="MEDIUM">Medium Risk</option>
            <option value="LOW">Low Risk</option>
          </Select>
          <Select value={deptFilter} onChange={(e) => setDeptFilter(e.target.value)}>
            <option value="">All Departments</option>
            {departments.map((d) => (
              <option key={d.id} value={d.code}>
                {d.name}
              </option>
            ))}
          </Select>
          <Select value={semFilter} onChange={(e) => setSemFilter(e.target.value)}>
            <option value="">All Semesters</option>
            {[1, 2, 3, 4, 5, 6, 7, 8].map((s) => (
              <option key={s} value={String(s)}>
                Semester {s}
              </option>
            ))}
          </Select>
          <Select value={reviewFilter} onChange={(e) => setReviewFilter(e.target.value)}>
            <option value="">All Review States</option>
            <option value="false">Needs Teacher Review</option>
            <option value="true">Reviewed</option>
          </Select>
        </Card>

        <Card>
          {loading ? (
            <div className="space-y-3 p-5">
              {[...Array(6)].map((_, i) => (
                <Skeleton key={i} className="h-12" />
              ))}
            </div>
          ) : predictions.length === 0 ? (
            <div className="p-6">
              <EmptyState
                icon={BrainCircuit}
                title="No predictions match your filters"
                description="Adjust your risk, department, or review filters, or re-evaluate the student cohort."
              />
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead className="border-b border-slate-100 bg-slate-50 text-xs uppercase text-slate-500">
                  <tr>
                    <th className="px-5 py-3">Student</th>
                    <th className="px-5 py-3">Department / Sem</th>
                    <th className="px-5 py-3">Predicted Risk</th>
                    <th className="px-5 py-3">Confidence</th>
                    <th className="px-5 py-3">Attendance</th>
                    <th className="px-5 py-3">Avg Marks</th>
                    <th className="px-5 py-3">Prev GPA</th>
                    <th className="px-5 py-3">Date</th>
                    <th className="px-5 py-3">Review</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {predictions.map((p) => (
                    <tr key={p.id} className="hover:bg-slate-50/80">
                      <td className="px-5 py-3">
                        <Link
                          href={`/predictions/${p.id}`}
                          className="font-semibold text-navy-900 hover:text-navy-600 hover:underline"
                        >
                          {p.student_name}
                        </Link>
                        <div className="text-xs text-slate-500">{p.student_code}</div>
                      </td>
                      <td className="px-5 py-3 text-xs text-slate-600">
                        <div>{p.department_name}</div>
                        <div className="text-slate-400">Sem {p.semester}</div>
                      </td>
                      <td className="px-5 py-3">
                        <RiskBadge risk={p.risk_category} />
                      </td>
                      <td className="px-5 py-3 text-xs font-semibold text-navy-800">
                        {(p.calibrated_confidence * 100).toFixed(0)}%
                      </td>
                      <td className="px-5 py-3 text-xs">{p.attendance_percentage}%</td>
                      <td className="px-5 py-3 text-xs">{p.average_marks}%</td>
                      <td className="px-5 py-3 text-xs">{p.previous_semester_gpa?.toFixed(2)}</td>
                      <td className="px-5 py-3 text-xs text-slate-500">{formatDateShort(p.predicted_at)}</td>
                      <td className="px-5 py-3 text-xs">
                        {p.reviewed_at ? (
                          <span className="inline-flex items-center gap-1 font-medium text-emerald-700">
                            <CheckCircle2 className="h-3.5 w-3.5" /> Reviewed
                          </span>
                        ) : (
                          <Link
                            href={`/predictions/${p.id}`}
                            className="font-semibold text-navy-700 hover:underline"
                          >
                            Review →
                          </Link>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </Card>
      </div>

      {/* What-If Simulator Modal */}
      <Modal
        open={simOpen}
        onClose={() => setSimOpen(false)}
        title="Live ML What-If Simulator"
        subtitle="Test how changes in attendance, quizzes, assignments, or midterm marks affect calibrated risk and SHAP explanations."
        maxWidth="max-w-2xl"
      >
        <form onSubmit={handleSimulate} className="space-y-4">
          <div className="grid gap-3 sm:grid-cols-3">
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">Attendance %</label>
              <Input
                type="number"
                min={0}
                max={100}
                value={simInput.attendance_percentage}
                onChange={(e) => setSimInput({ ...simInput, attendance_percentage: e.target.value })}
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">Quiz Average %</label>
              <Input
                type="number"
                min={0}
                max={100}
                value={simInput.quiz_average}
                onChange={(e) => setSimInput({ ...simInput, quiz_average: e.target.value })}
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">Assignment Avg %</label>
              <Input
                type="number"
                min={0}
                max={100}
                value={simInput.assignment_average}
                onChange={(e) => setSimInput({ ...simInput, assignment_average: e.target.value })}
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">Midterm Marks %</label>
              <Input
                type="number"
                min={0}
                max={100}
                value={simInput.midterm_marks}
                onChange={(e) => setSimInput({ ...simInput, midterm_marks: e.target.value })}
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">Previous GPA</label>
              <Input
                type="number"
                step="0.01"
                min={0}
                max={4}
                value={simInput.previous_semester_gpa}
                onChange={(e) => setSimInput({ ...simInput, previous_semester_gpa: e.target.value })}
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">Participation %</label>
              <Input
                type="number"
                min={0}
                max={100}
                value={simInput.participation_score}
                onChange={(e) => setSimInput({ ...simInput, participation_score: e.target.value })}
              />
            </div>
          </div>

          <Button type="submit" disabled={simLoading} className="w-full">
            {simLoading ? "Computing SHAP & Calibrated Probabilities..." : "Run Prediction"}
          </Button>
        </form>

        {simResult && (
          <div className="mt-5 space-y-3 border-t border-slate-100 pt-4">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <RiskBadge risk={simResult.risk_category} />
                <span className="text-xs font-semibold text-navy-900">
                  Confidence: {(simResult.calibrated_confidence * 100).toFixed(1)}%
                </span>
              </div>
              <span className="text-[11px] text-slate-500">
                {simResult.algorithm_name} ({simResult.model_version})
              </span>
            </div>
            <p className="rounded-lg bg-slate-50 p-3 text-xs text-slate-700">{simResult.summary_explanation}</p>
            <div className="space-y-1.5">
              {simResult.explanations.slice(0, 4).map((e) => (
                <div key={e.feature_name} className="flex items-center justify-between text-xs">
                  <span className="font-medium text-slate-700">{e.feature_label} ({e.feature_value})</span>
                  <span className={e.direction === "INCREASES_RISK" ? "text-red-600 font-semibold" : "text-emerald-600 font-semibold"}>
                    {e.direction === "INCREASES_RISK" ? "↑ Increases Risk" : "↓ Reduces Risk"} ({e.relative_importance_pct}%)
                  </span>
                </div>
              ))}
            </div>
          </div>
        )}
      </Modal>
    </AppShell>
  );
}
