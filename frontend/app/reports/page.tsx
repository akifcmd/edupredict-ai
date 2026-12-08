"use client";

import React, { useEffect, useState } from "react";
import { Download, FileSpreadsheet, FileText } from "lucide-react";
import { AppShell } from "@/components/layout/AppShell";
import { Button, Card, CardHeader, Input, Select } from "@/components/ui/primitives";
import { useAuth } from "@/hooks/useAuth";
import { api, ApiError, getStoredToken } from "@/lib/api";
import { formatDateShort } from "@/lib/utils";
import { Department, GeneratedReportItem } from "@/types";

export default function ReportsPage() {
  const { academicYear } = useAuth();
  const [departments, setDepartments] = useState<Department[]>([]);
  const [reports, setReports] = useState<GeneratedReportItem[]>([]);
  const [generating, setGenerating] = useState(false);

  const [form, setForm] = useState({
    university_name: "Apex Institute of Technology",
    academic_year: academicYear,
    report_title: "Semester Academic Early-Warning Summary",
    department_code: "",
    report_format: "PDF" as "PDF" | "CSV",
  });

  const loadReports = () => {
    api.get<GeneratedReportItem[]>("/api/reports").then(setReports).catch(() => {});
  };

  useEffect(() => {
    api.get<Department[]>("/api/departments").then(setDepartments).catch(() => {});
    loadReports();
  }, []);

  const handleGenerate = async (e: React.FormEvent) => {
    e.preventDefault();
    setGenerating(true);
    try {
      await api.post("/api/reports/generate", {
        ...form,
        department_code: form.department_code || null,
      });
      loadReports();
    } catch (err) {
      alert(err instanceof ApiError ? err.message : "Failed to generate report.");
    } finally {
      setGenerating(false);
    }
  };

  const handleDownload = async (reportId: number, fmt: "PDF" | "CSV", title: string) => {
    const token = getStoredToken();
    const res = await fetch(api.downloadUrl(`/api/reports/${reportId}/download?format_override=${fmt}`), {
      headers: token ? { Authorization: `Bearer ${token}` } : {},
      credentials: "include",
    });
    if (!res.ok) {
      alert("Download failed.");
      return;
    }
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `${title.toLowerCase().replace(/\s+/g, "_")}.${fmt.toLowerCase()}`;
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <AppShell>
      <div className="space-y-6">
        <div>
          <h1 className="text-xl font-bold text-navy-900">Academic Risk Reports</h1>
          <p className="text-xs text-slate-500">
            Generate institutional PDF and CSV reports directly from verified PostgreSQL academic & prediction data.
          </p>
        </div>

        <Card>
          <CardHeader title="Generate Institutional Report" subtitle="Customize metadata and export scope" />
          <form onSubmit={handleGenerate} className="grid gap-4 p-5 sm:grid-cols-2 lg:grid-cols-3">
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">University Name</label>
              <Input
                required
                value={form.university_name}
                onChange={(e) => setForm({ ...form, university_name: e.target.value })}
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">Report Title</label>
              <Input
                required
                value={form.report_title}
                onChange={(e) => setForm({ ...form, report_title: e.target.value })}
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">Academic Year</label>
              <Select
                className="w-full"
                value={form.academic_year}
                onChange={(e) => setForm({ ...form, academic_year: e.target.value })}
              >
                <option value="2026-2027">2026-2027</option>
                <option value="2025-2026">2025-2026</option>
                <option value="2024-2025">2024-2025</option>
              </Select>
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">Department Scope</label>
              <Select
                className="w-full"
                value={form.department_code}
                onChange={(e) => setForm({ ...form, department_code: e.target.value })}
              >
                <option value="">All Departments</option>
                {departments.map((d) => (
                  <option key={d.id} value={d.code}>
                    {d.name}
                  </option>
                ))}
              </Select>
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">Primary Format</label>
              <Select
                className="w-full"
                value={form.report_format}
                onChange={(e) => setForm({ ...form, report_format: e.target.value as "PDF" | "CSV" })}
              >
                <option value="PDF">PDF Document</option>
                <option value="CSV">CSV Spreadsheet</option>
              </Select>
            </div>
            <div className="flex items-end">
              <Button type="submit" disabled={generating} className="w-full">
                {generating ? "Compiling Report..." : "Generate & Save Report"}
              </Button>
            </div>
          </form>
        </Card>

        <Card>
          <CardHeader title="Generated Report Archive" subtitle="Download any saved report as PDF or CSV" />
          <div className="divide-y divide-slate-100">
            {reports.length === 0 ? (
              <div className="p-6 text-center text-xs text-slate-500">
                No reports generated yet. Use the form above to compile your first institutional report.
              </div>
            ) : (
              reports.map((r) => {
                const summary = r.summary_json as {
                  total_students?: number;
                  average_gpa?: number;
                  risk_counts?: { HIGH?: number; MEDIUM?: number; LOW?: number };
                  findings?: string[];
                };
                return (
                  <div key={r.id} className="flex flex-wrap items-center justify-between gap-4 p-5">
                    <div className="space-y-1">
                      <div className="flex items-center gap-2">
                        <FileText className="h-4 w-4 text-navy-700" />
                        <span className="text-sm font-bold text-navy-900">{r.report_title}</span>
                      </div>
                      <div className="text-xs text-slate-500">
                        {r.university_name} · AY {r.academic_year} ·{" "}
                        {r.department_filter ? `Dept: ${r.department_filter}` : "All Departments"} · Generated{" "}
                        {formatDateShort(r.created_at)}
                      </div>
                      {summary.findings?.[0] && (
                        <p className="text-xs text-slate-600">{summary.findings[0]}</p>
                      )}
                    </div>
                    <div className="flex items-center gap-2">
                      <Button
                        variant="outline"
                        size="sm"
                        onClick={() => handleDownload(r.id, "CSV", r.report_title)}
                      >
                        <FileSpreadsheet className="h-3.5 w-3.5" /> CSV
                      </Button>
                      <Button
                        size="sm"
                        onClick={() => handleDownload(r.id, "PDF", r.report_title)}
                      >
                        <Download className="h-3.5 w-3.5" /> PDF
                      </Button>
                    </div>
                  </div>
                );
              })
            )}
          </div>
        </Card>
      </div>
    </AppShell>
  );
}
