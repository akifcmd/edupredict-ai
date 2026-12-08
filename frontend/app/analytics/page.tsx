"use client";

import React, { useEffect, useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Line,
  LineChart,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { AppShell } from "@/components/layout/AppShell";
import { Card, CardHeader, Select, Skeleton } from "@/components/ui/primitives";
import { useAuth } from "@/hooks/useAuth";
import { api } from "@/lib/api";
import { Department } from "@/types";

interface ModelComparison {
  algorithm_name: string;
  validation: {
    accuracy: number;
    recall_high_risk: number;
    f1_macro: number;
    roc_auc_ovr: number;
  };
  test: {
    accuracy: number;
    precision_macro: number;
    recall_macro: number;
    recall_high_risk: number;
    f1_macro: number;
    f1_high_risk: number;
    roc_auc_ovr: number;
  };
}

interface ActiveModel {
  version_tag: string;
  algorithm_name: string;
  is_synthetic_demo: boolean;
  dataset_label: string;
  training_samples: number;
  accuracy: number;
  precision_macro: number;
  recall_macro: number;
  recall_high_risk: number;
  f1_macro: number;
  roc_auc_ovr: number;
  confusion_matrix: number[][];
  all_models_comparison: ModelComparison[];
}

export default function AnalyticsPage() {
  const { academicYear } = useAuth();
  const [departments, setDepartments] = useState<Department[]>([]);
  const [deptFilter, setDeptFilter] = useState("");
  const [yearFilter, setYearFilter] = useState(academicYear);
  const [perf, setPerf] = useState<{
    semester_gpa_comparison: Array<{ semester: string; avg_gpa: number; avg_performance: number }>;
    department_performance: Array<{ code: string; department: string; avg_performance: number; avg_gpa: number; avg_attendance: number }>;
    attendance_distribution: Array<{ bracket: string; students: number }>;
    intervention_stats: Array<{ status: string; count: number }>;
  } | null>(null);
  const [riskDist, setRiskDist] = useState<Array<{ name: string; value: number; color: string }>>([]);
  const [modelData, setModelData] = useState<ActiveModel | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.get<Department[]>("/api/departments").then(setDepartments).catch(() => {});
  }, []);

  useEffect(() => {
    setLoading(true);
    const qs = new URLSearchParams();
    if (yearFilter) qs.set("academic_year", yearFilter);
    if (deptFilter) qs.set("department_code", deptFilter);
    const q = `?${qs.toString()}`;

    Promise.all([
      api.get<typeof perf>(`/api/analytics/performance${q}`),
      api.get<{ distribution: Array<{ name: string; value: number; color: string }> }>(
        `/api/analytics/risk-distribution${q}`
      ),
      api.get<{ active_model: ActiveModel | null }>("/api/analytics/model-performance"),
    ])
      .then(([p, r, m]) => {
        setPerf(p);
        setRiskDist(r.distribution);
        setModelData(m.active_model);
      })
      .finally(() => setLoading(false));
  }, [yearFilter, deptFilter]);

  return (
    <AppShell>
      <div className="space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h1 className="text-xl font-bold text-navy-900">Institutional & ML Analytics</h1>
            <p className="text-xs text-slate-500">
              Department comparisons, attendance distributions, intervention success tracking, and ML model evaluation.
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            <Select value={yearFilter} onChange={(e) => setYearFilter(e.target.value)}>
              <option value="2026-2027">AY 2026-2027</option>
              <option value="2025-2026">AY 2025-2026</option>
              <option value="2024-2025">AY 2024-2025</option>
            </Select>
            <Select value={deptFilter} onChange={(e) => setDeptFilter(e.target.value)}>
              <option value="">All Departments</option>
              {departments.map((d) => (
                <option key={d.id} value={d.code}>
                  {d.name}
                </option>
              ))}
            </Select>
          </div>
        </div>

        {loading ? (
          <div className="grid gap-6 lg:grid-cols-2">
            {[...Array(4)].map((_, i) => (
              <Skeleton key={i} className="h-72" />
            ))}
          </div>
        ) : (
          <>
            <div className="grid gap-6 lg:grid-cols-2">
              <Card>
                <CardHeader title="Department-wise Academic Analysis" subtitle="Average GPA and attendance by department" />
                <div className="h-72 p-4">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={perf?.department_performance || []}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                      <XAxis dataKey="code" tick={{ fontSize: 11 }} />
                      <YAxis domain={[0, 100]} tick={{ fontSize: 11 }} />
                      <Tooltip />
                      <Legend />
                      <Bar dataKey="avg_performance" name="Avg Marks (%)" fill="#0F2547" radius={[4, 4, 0, 0]} />
                      <Bar dataKey="avg_attendance" name="Avg Attendance (%)" fill="#4A80C4" radius={[4, 4, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </Card>

              <Card>
                <CardHeader title="Attendance Distribution" subtitle="Student count by attendance bracket" />
                <div className="h-72 p-4">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={perf?.attendance_distribution || []}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                      <XAxis dataKey="bracket" tick={{ fontSize: 11 }} />
                      <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
                      <Tooltip />
                      <Bar dataKey="students" name="Students" fill="#183F70" radius={[4, 4, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </Card>

              <Card>
                <CardHeader title="GPA & Performance Trends" subtitle="Semester-over-semester GPA progression" />
                <div className="h-72 p-4">
                  <ResponsiveContainer width="100%" height="100%">
                    <LineChart data={perf?.semester_gpa_comparison || []}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                      <XAxis dataKey="semester" tick={{ fontSize: 11 }} />
                      <YAxis domain={[0, 4]} tick={{ fontSize: 11 }} />
                      <Tooltip />
                      <Line type="monotone" dataKey="avg_gpa" name="Mean GPA" stroke="#0F2547" strokeWidth={2.5} />
                    </LineChart>
                  </ResponsiveContainer>
                </div>
              </Card>

              <Card>
                <CardHeader title="Risk Distribution & Intervention Progress" subtitle="Current cohort support pipeline" />
                <div className="grid h-72 grid-cols-2 p-4">
                  <ResponsiveContainer width="100%" height="100%">
                    <PieChart>
                      <Pie data={riskDist} dataKey="value" nameKey="name" innerRadius={40} outerRadius={70}>
                        {riskDist.map((entry, idx) => (
                          <Cell key={idx} fill={entry.color} />
                        ))}
                      </Pie>
                      <Tooltip />
                      <Legend wrapperStyle={{ fontSize: "11px" }} />
                    </PieChart>
                  </ResponsiveContainer>
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={perf?.intervention_stats || []}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                      <XAxis dataKey="status" tick={{ fontSize: 9 }} />
                      <YAxis allowDecimals={false} tick={{ fontSize: 10 }} />
                      <Tooltip />
                      <Bar dataKey="count" name="Interventions" fill="#245796" radius={[4, 4, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </Card>
            </div>

            {/* ML Model Evaluation Section */}
            {modelData && (
              <Card>
                <CardHeader
                  title={`ML Model Evaluation — Active: ${modelData.algorithm_name} (${modelData.version_tag})`}
                  subtitle={`${modelData.dataset_label} · Training Samples: ${modelData.training_samples} · Selected via validation High-Risk Recall & Macro F1`}
                />
                <div className="space-y-6 p-5">
                  {modelData.is_synthetic_demo && (
                    <div className="rounded-lg border border-amber-200 bg-amber-50 px-4 py-2.5 text-xs text-amber-800">
                      <strong>Demonstration Dataset Notice:</strong> The active model was trained on a clearly labeled
                      synthetic demonstration dataset. Upload an authorized, anonymized institutional CSV in Settings to
                      retrain for production university cohorts.
                    </div>
                  )}

                  <div className="grid gap-4 sm:grid-cols-3 lg:grid-cols-6">
                    <div className="rounded-lg border border-slate-200 p-3">
                      <div className="text-[11px] text-slate-500">High-Risk Recall</div>
                      <div className="mt-1 text-lg font-bold text-navy-900">
                        {(modelData.recall_high_risk * 100).toFixed(1)}%
                      </div>
                    </div>
                    <div className="rounded-lg border border-slate-200 p-3">
                      <div className="text-[11px] text-slate-500">Accuracy</div>
                      <div className="mt-1 text-lg font-bold text-navy-900">
                        {(modelData.accuracy * 100).toFixed(1)}%
                      </div>
                    </div>
                    <div className="rounded-lg border border-slate-200 p-3">
                      <div className="text-[11px] text-slate-500">Macro Precision</div>
                      <div className="mt-1 text-lg font-bold text-navy-900">
                        {(modelData.precision_macro * 100).toFixed(1)}%
                      </div>
                    </div>
                    <div className="rounded-lg border border-slate-200 p-3">
                      <div className="text-[11px] text-slate-500">Macro Recall</div>
                      <div className="mt-1 text-lg font-bold text-navy-900">
                        {(modelData.recall_macro * 100).toFixed(1)}%
                      </div>
                    </div>
                    <div className="rounded-lg border border-slate-200 p-3">
                      <div className="text-[11px] text-slate-500">Macro F1</div>
                      <div className="mt-1 text-lg font-bold text-navy-900">
                        {(modelData.f1_macro * 100).toFixed(1)}%
                      </div>
                    </div>
                    <div className="rounded-lg border border-slate-200 p-3">
                      <div className="text-[11px] text-slate-500">ROC-AUC (OvR)</div>
                      <div className="mt-1 text-lg font-bold text-navy-900">
                        {(modelData.roc_auc_ovr * 100).toFixed(1)}%
                      </div>
                    </div>
                  </div>

                  <div className="grid gap-6 lg:grid-cols-2">
                    <div>
                      <h4 className="mb-2 text-xs font-semibold uppercase tracking-wide text-slate-500">
                        Model Comparison (Holdout Test Set)
                      </h4>
                      <div className="overflow-x-auto rounded-lg border border-slate-200">
                        <table className="w-full text-left text-xs">
                          <thead className="bg-slate-50 text-slate-500">
                            <tr>
                              <th className="px-4 py-2.5">Algorithm</th>
                              <th className="px-4 py-2.5">High-Risk Recall</th>
                              <th className="px-4 py-2.5">Macro F1</th>
                              <th className="px-4 py-2.5">Accuracy</th>
                              <th className="px-4 py-2.5">ROC-AUC</th>
                            </tr>
                          </thead>
                          <tbody className="divide-y divide-slate-100">
                            {modelData.all_models_comparison.map((m) => (
                              <tr
                                key={m.algorithm_name}
                                className={
                                  m.algorithm_name === modelData.algorithm_name
                                    ? "bg-navy-50/60 font-semibold text-navy-900"
                                    : ""
                                }
                              >
                                <td className="px-4 py-2.5">{m.algorithm_name}</td>
                                <td className="px-4 py-2.5">{(m.test.recall_high_risk * 100).toFixed(1)}%</td>
                                <td className="px-4 py-2.5">{(m.test.f1_macro * 100).toFixed(1)}%</td>
                                <td className="px-4 py-2.5">{(m.test.accuracy * 100).toFixed(1)}%</td>
                                <td className="px-4 py-2.5">{(m.test.roc_auc_ovr * 100).toFixed(1)}%</td>
                              </tr>
                            ))}
                          </tbody>
                        </table>
                      </div>
                    </div>

                    <div>
                      <h4 className="mb-2 text-xs font-semibold uppercase tracking-wide text-slate-500">
                        Confusion Matrix (Rows = Actual, Cols = Predicted: Low / Med / High)
                      </h4>
                      <div className="overflow-x-auto rounded-lg border border-slate-200">
                        <table className="w-full text-center text-xs">
                          <thead className="bg-slate-50 text-slate-500">
                            <tr>
                              <th className="px-3 py-2 text-left">Actual \ Pred</th>
                              <th className="px-3 py-2">Low</th>
                              <th className="px-3 py-2">Medium</th>
                              <th className="px-3 py-2">High</th>
                            </tr>
                          </thead>
                          <tbody className="divide-y divide-slate-100">
                            {["Low Risk", "Medium Risk", "High Risk"].map((label, rowIdx) => (
                              <tr key={label}>
                                <td className="px-3 py-2 text-left font-semibold text-navy-900">{label}</td>
                                {(modelData.confusion_matrix[rowIdx] || [0, 0, 0]).map((val, colIdx) => (
                                  <td
                                    key={colIdx}
                                    className={`px-3 py-2 font-medium ${
                                      rowIdx === colIdx ? "bg-emerald-50 font-bold text-emerald-800" : "text-slate-600"
                                    }`}
                                  >
                                    {val}
                                  </td>
                                ))}
                              </tr>
                            ))}
                          </tbody>
                        </table>
                      </div>
                    </div>
                  </div>
                </div>
              </Card>
            )}
          </>
        )}
      </div>
    </AppShell>
  );
}
