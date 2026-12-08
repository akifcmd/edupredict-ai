"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import {
  AlertTriangle,
  ArrowUpRight,
  BookOpen,
  CheckCircle2,
  ClipboardList,
  ShieldAlert,
  Sparkles,
  TrendingUp,
  Users,
} from "lucide-react";
import {
  Area,
  AreaChart,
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
  Scatter,
  ScatterChart,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { AppShell } from "@/components/layout/AppShell";
import { Card, CardHeader, RiskBadge, Skeleton } from "@/components/ui/primitives";
import { useAuth } from "@/hooks/useAuth";
import { api } from "@/lib/api";
import { AnalyticsOverview, Prediction, StudentDetail } from "@/types";

interface PerformanceData {
  semester_gpa_comparison: Array<{
    semester: string;
    avg_gpa: number;
    avg_performance: number;
    avg_attendance: number;
    high_risk_students: number;
  }>;
  department_performance: Array<{
    code: string;
    department: string;
    students: number;
    avg_performance: number;
    avg_gpa: number;
    high_risk: number;
  }>;
  attendance_vs_performance: Array<{
    student_name: string;
    attendance: number;
    performance: number;
    risk: string;
  }>;
}

interface RiskDistData {
  distribution: Array<{ name: string; key: string; value: number; color: string }>;
}

export default function DashboardPage() {
  const { user, academicYear } = useAuth();
  const [overview, setOverview] = useState<AnalyticsOverview | null>(null);
  const [perf, setPerf] = useState<PerformanceData | null>(null);
  const [riskDist, setRiskDist] = useState<RiskDistData | null>(null);
  const [topPredictions, setTopPredictions] = useState<Prediction[]>([]);
  const [studentDetail, setStudentDetail] = useState<StudentDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!user) return;
    setLoading(true);
    setError(null);

    if (user.role === "STUDENT" && user.student_id) {
      api
        .get<StudentDetail>(`/api/students/${user.student_id}`)
        .then((res) => setStudentDetail(res))
        .catch((err) => setError(err.message || "Failed to load student dashboard."))
        .finally(() => setLoading(false));
      return;
    }

    const qs = `?academic_year=${encodeURIComponent(academicYear)}`;
    Promise.all([
      api.get<AnalyticsOverview>(`/api/analytics/overview${qs}`),
      api.get<PerformanceData>(`/api/analytics/performance${qs}`),
      api.get<RiskDistData>(`/api/analytics/risk-distribution${qs}`),
      api.get<Prediction[]>(`/api/predictions?latest_only=true`),
    ])
      .then(([ov, pf, rd, preds]) => {
        setOverview(ov);
        setPerf(pf);
        setRiskDist(rd);
        setTopPredictions(preds.slice(0, 6));
      })
      .catch((err) => setError(err.message || "Failed to load dashboard metrics."))
      .finally(() => setLoading(false));
  }, [user, academicYear]);

  if (user?.role === "STUDENT") {
    const profile = studentDetail?.profile;
    const latestPred = studentDetail?.predictions?.[0];
    return (
      <AppShell>
        <div className="space-y-6">
          <div>
            <h1 className="text-xl font-bold text-navy-900">My Academic Overview</h1>
            <p className="text-xs text-slate-500">
              Personal academic progress, attendance record, and supportive learning recommendations.
            </p>
          </div>

          {loading ? (
            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
              {[...Array(4)].map((_, i) => (
                <Skeleton key={i} className="h-28" />
              ))}
            </div>
          ) : error ? (
            <div className="rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700">{error}</div>
          ) : profile ? (
            <>
              <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
                <Card className="p-5">
                  <div className="text-xs font-medium text-slate-500">Current Semester GPA</div>
                  <div className="mt-2 text-2xl font-bold text-navy-900">{profile.current_semester_gpa.toFixed(2)}</div>
                  <div className="mt-1 text-xs text-slate-500">Previous GPA: {profile.previous_semester_gpa.toFixed(2)}</div>
                </Card>
                <Card className="p-5">
                  <div className="text-xs font-medium text-slate-500">Attendance Percentage</div>
                  <div className="mt-2 text-2xl font-bold text-navy-900">{profile.attendance_percentage}%</div>
                  <div className="mt-1 text-xs text-slate-500">Target institutional threshold: 75%</div>
                </Card>
                <Card className="p-5">
                  <div className="text-xs font-medium text-slate-500">Midterm & Assessment Avg</div>
                  <div className="mt-2 text-2xl font-bold text-navy-900">
                    {((profile.quiz_average + profile.assignment_average + profile.midterm_marks) / 3).toFixed(1)}%
                  </div>
                  <div className="mt-1 text-xs text-slate-500">Midterm: {profile.midterm_marks}%</div>
                </Card>
                <Card className="p-5">
                  <div className="text-xs font-medium text-slate-500">Active Support Plans</div>
                  <div className="mt-2 text-2xl font-bold text-navy-900">{studentDetail?.interventions.length || 0}</div>
                  <div className="mt-1 text-xs text-slate-500">Advisor: {profile.advisor_name || "Assigned Faculty"}</div>
                </Card>
              </div>

              <div className="grid gap-6 lg:grid-cols-2">
                <Card>
                  <CardHeader title="Semester GPA Progress" subtitle="Your cumulative performance trend" />
                  <div className="h-64 p-4">
                    <ResponsiveContainer width="100%" height="100%">
                      <LineChart data={studentDetail?.gpa_history || []}>
                        <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                        <XAxis dataKey="semester" tick={{ fontSize: 11 }} />
                        <YAxis domain={[0, 4]} tick={{ fontSize: 11 }} />
                        <Tooltip />
                        <Line type="monotone" dataKey="current_gpa" name="GPA" stroke="#0F2547" strokeWidth={2.5} />
                      </LineChart>
                    </ResponsiveContainer>
                  </div>
                </Card>

                <Card>
                  <CardHeader
                    title="Supportive Learning Recommendations"
                    subtitle="Guidance generated to help strengthen your academic outcomes"
                  />
                  <div className="space-y-3 p-5">
                    {latestPred?.recommended_actions?.map((rec, i) => (
                      <div key={i} className="flex items-start gap-2.5 rounded-lg border border-navy-100 bg-navy-50/50 p-3 text-xs text-navy-900">
                        <BookOpen className="mt-0.5 h-4 w-4 shrink-0 text-navy-600" />
                        <span>{rec}</span>
                      </div>
                    ))}
                  </div>
                </Card>
              </div>
            </>
          ) : null}
        </div>
      </AppShell>
    );
  }

  const scatterLow = perf?.attendance_vs_performance.filter((p) => p.risk === "LOW") || [];
  const scatterMed = perf?.attendance_vs_performance.filter((p) => p.risk === "MEDIUM") || [];
  const scatterHigh = perf?.attendance_vs_performance.filter((p) => p.risk === "HIGH") || [];

  return (
    <AppShell>
      <div className="space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h1 className="text-xl font-bold text-navy-900">Academic Early Warning Dashboard</h1>
            <p className="text-xs text-slate-500">
              Real-time university cohort analytics and explainable AI risk indicators for AY {academicYear}.
            </p>
          </div>
          <div className="flex items-center gap-2">
            <Link
              href="/predictions"
              className="inline-flex h-9 items-center gap-1.5 rounded-lg bg-navy-800 px-4 text-xs font-medium text-white hover:bg-navy-700"
            >
              Review AI Predictions <ArrowUpRight className="h-3.5 w-3.5" />
            </Link>
          </div>
        </div>

        {error && (
          <div className="rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700">{error}</div>
        )}

        {/* AI Insight Banner */}
        {overview && (
          <div className="flex items-start gap-3 rounded-xl border border-navy-200 bg-gradient-to-r from-navy-50 to-sky-50/70 p-4 shadow-sm">
            <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-navy-800 text-white">
              <Sparkles className="h-4 w-4 text-sky-300" />
            </div>
            <div>
              <div className="text-xs font-bold uppercase tracking-wide text-navy-800">
                AI Cohort Insight
              </div>
              <p className="mt-0.5 text-sm text-navy-900">{overview.ai_insight}</p>
            </div>
          </div>
        )}

        {/* 6 KPI Cards */}
        {loading || !overview ? (
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6">
            {[...Array(6)].map((_, i) => (
              <Skeleton key={i} className="h-28" />
            ))}
          </div>
        ) : (
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6">
            <Card className="p-4">
              <div className="flex items-center justify-between text-xs font-medium text-slate-500">
                <span>Total Students</span>
                <Users className="h-4 w-4 text-navy-600" />
              </div>
              <div className="mt-2 text-2xl font-bold text-navy-900">{overview.total_students}</div>
              <div className="mt-1 text-[11px] text-slate-500">Avg Att: {overview.average_attendance}%</div>
            </Card>

            <Card className="p-4">
              <div className="flex items-center justify-between text-xs font-medium text-slate-500">
                <span>Avg Performance</span>
                <TrendingUp className="h-4 w-4 text-navy-600" />
              </div>
              <div className="mt-2 text-2xl font-bold text-navy-900">{overview.average_performance}%</div>
              <div className="mt-1 text-[11px] text-slate-500">Mean GPA: {overview.average_gpa.toFixed(2)}</div>
            </Card>

            <Card className="border-red-200/80 bg-red-50/20 p-4">
              <div className="flex items-center justify-between text-xs font-medium text-red-700">
                <span>High Risk Students</span>
                <ShieldAlert className="h-4 w-4 text-red-600" />
              </div>
              <div className="mt-2 text-2xl font-bold text-red-700">{overview.high_risk_count}</div>
              <div className="mt-1 text-[11px] text-red-600/80">Priority teacher review</div>
            </Card>

            <Card className="border-amber-200/80 bg-amber-50/20 p-4">
              <div className="flex items-center justify-between text-xs font-medium text-amber-700">
                <span>Medium Risk</span>
                <AlertTriangle className="h-4 w-4 text-amber-600" />
              </div>
              <div className="mt-2 text-2xl font-bold text-amber-700">{overview.medium_risk_count}</div>
              <div className="mt-1 text-[11px] text-amber-600/80">Monitor progress closely</div>
            </Card>

            <Card className="border-emerald-200/80 bg-emerald-50/20 p-4">
              <div className="flex items-center justify-between text-xs font-medium text-emerald-700">
                <span>Low Risk Students</span>
                <CheckCircle2 className="h-4 w-4 text-emerald-600" />
              </div>
              <div className="mt-2 text-2xl font-bold text-emerald-700">{overview.low_risk_count}</div>
              <div className="mt-1 text-[11px] text-emerald-600/80">On-track progress</div>
            </Card>

            <Card className="p-4">
              <div className="flex items-center justify-between text-xs font-medium text-slate-500">
                <span>Active Interventions</span>
                <ClipboardList className="h-4 w-4 text-navy-600" />
              </div>
              <div className="mt-2 text-2xl font-bold text-navy-900">{overview.active_interventions}</div>
              <div className="mt-1 text-[11px] text-slate-500">{overview.completed_interventions} completed</div>
            </Card>
          </div>
        )}

        {/* 6 Interactive Charts */}
        <div className="grid gap-6 lg:grid-cols-2">
          {/* 1. Overall Academic Performance Trend */}
          <Card>
            <CardHeader title="Overall Academic Performance Trend" subtitle="Assessment average (%) across terms" />
            <div className="h-72 p-4">
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={perf?.semester_gpa_comparison || []}>
                  <defs>
                    <linearGradient id="perfGrad" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor="#183F70" stopOpacity={0.28} />
                      <stop offset="95%" stopColor="#183F70" stopOpacity={0.02} />
                    </linearGradient>
                  </defs>
                  <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                  <XAxis dataKey="semester" tick={{ fontSize: 11 }} />
                  <YAxis domain={[0, 100]} tick={{ fontSize: 11 }} />
                  <Tooltip />
                  <Area
                    type="monotone"
                    dataKey="avg_performance"
                    name="Avg Performance (%)"
                    stroke="#0F2547"
                    strokeWidth={2}
                    fill="url(#perfGrad)"
                  />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          </Card>

          {/* 2. Student Risk Distribution */}
          <Card>
            <CardHeader title="Student Risk Distribution" subtitle="Current cohort classification" />
            <div className="h-72 p-4">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={riskDist?.distribution || []}
                    dataKey="value"
                    nameKey="name"
                    cx="50%"
                    cy="50%"
                    innerRadius={58}
                    outerRadius={92}
                    paddingAngle={3}
                  >
                    {(riskDist?.distribution || []).map((entry) => (
                      <Cell key={entry.key} fill={entry.color} />
                    ))}
                  </Pie>
                  <Tooltip />
                  <Legend />
                </PieChart>
              </ResponsiveContainer>
            </div>
          </Card>

          {/* 3. Attendance vs Academic Performance */}
          <Card>
            <CardHeader
              title="Attendance vs Academic Performance"
              subtitle="Each point represents an active student colored by risk"
            />
            <div className="h-72 p-4">
              <ResponsiveContainer width="100%" height="100%">
                <ScatterChart>
                  <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                  <XAxis type="number" dataKey="attendance" name="Attendance" unit="%" domain={[30, 100]} tick={{ fontSize: 11 }} />
                  <YAxis type="number" dataKey="performance" name="Avg Marks" unit="%" domain={[25, 100]} tick={{ fontSize: 11 }} />
                  <Tooltip cursor={{ strokeDasharray: "3 3" }} />
                  <Legend />
                  <Scatter name="Low Risk" data={scatterLow} fill="#10B981" />
                  <Scatter name="Medium Risk" data={scatterMed} fill="#F59E0B" />
                  <Scatter name="High Risk" data={scatterHigh} fill="#EF4444" />
                </ScatterChart>
              </ResponsiveContainer>
            </div>
          </Card>

          {/* 4. Department-wise Student Performance */}
          <Card>
            <CardHeader title="Department-wise Performance" subtitle="Average marks (%) and attendance (%) by department" />
            <div className="h-72 p-4">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={perf?.department_performance || []}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                  <XAxis dataKey="code" tick={{ fontSize: 11 }} />
                  <YAxis domain={[0, 100]} tick={{ fontSize: 11 }} />
                  <Tooltip />
                  <Legend />
                  <Bar dataKey="avg_performance" name="Avg Marks (%)" fill="#0F2547" radius={[4, 4, 0, 0]} />
                  <Bar dataKey="high_risk" name="High Risk Count" fill="#EF4444" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </Card>

          {/* 5. Semester-wise GPA Comparison */}
          <Card>
            <CardHeader title="Semester-wise GPA Comparison" subtitle="Cohort mean GPA progression" />
            <div className="h-72 p-4">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={perf?.semester_gpa_comparison || []}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                  <XAxis dataKey="semester" tick={{ fontSize: 11 }} />
                  <YAxis domain={[0, 4]} tick={{ fontSize: 11 }} />
                  <Tooltip />
                  <Legend />
                  <Line type="monotone" dataKey="avg_gpa" name="Mean GPA" stroke="#245796" strokeWidth={2.5} />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </Card>

          {/* 6. High-Risk Student Trends */}
          <Card>
            <CardHeader title="High-Risk Student Trends" subtitle="Flagged high-risk count across recent terms" />
            <div className="h-72 p-4">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={perf?.semester_gpa_comparison || []}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                  <XAxis dataKey="semester" tick={{ fontSize: 11 }} />
                  <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
                  <Tooltip />
                  <Bar dataKey="high_risk_students" name="High-Risk Students" fill="#DC2626" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </Card>
        </div>

        {/* Priority Students Table */}
        <Card>
          <CardHeader
            title="Priority Predictions Requiring Review"
            subtitle="Click any student to inspect SHAP feature explanations and initiate support plans"
            action={
              <Link href="/predictions" className="text-xs font-semibold text-navy-700 hover:underline">
                View all predictions →
              </Link>
            }
          />
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-slate-100 bg-slate-50/70 text-xs uppercase text-slate-500">
                <tr>
                  <th className="px-5 py-3">Student</th>
                  <th className="px-5 py-3">Department</th>
                  <th className="px-5 py-3">Attendance</th>
                  <th className="px-5 py-3">Prev GPA</th>
                  <th className="px-5 py-3">Risk Level</th>
                  <th className="px-5 py-3">Confidence</th>
                  <th className="px-5 py-3 text-right">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {topPredictions.map((p) => (
                  <tr key={p.id} className="hover:bg-slate-50/70">
                    <td className="px-5 py-3">
                      <div className="font-medium text-navy-900">{p.student_name}</div>
                      <div className="text-xs text-slate-500">{p.student_code}</div>
                    </td>
                    <td className="px-5 py-3 text-xs text-slate-600">{p.department_name}</td>
                    <td className="px-5 py-3 text-xs font-medium">{p.attendance_percentage}%</td>
                    <td className="px-5 py-3 text-xs font-medium">{p.previous_semester_gpa?.toFixed(2)}</td>
                    <td className="px-5 py-3">
                      <RiskBadge risk={p.risk_category} />
                    </td>
                    <td className="px-5 py-3 text-xs font-semibold text-navy-800">
                      {(p.calibrated_confidence * 100).toFixed(0)}%
                    </td>
                    <td className="px-5 py-3 text-right">
                      <Link
                        href={`/predictions/${p.id}`}
                        className="text-xs font-semibold text-navy-700 hover:underline"
                      >
                        Inspect SHAP →
                      </Link>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>
      </div>
    </AppShell>
  );
}
