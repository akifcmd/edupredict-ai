"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { AlertCircle, ArrowLeft, CheckCircle2, FileSpreadsheet, UploadCloud } from "lucide-react";
import { AppShell } from "@/components/layout/AppShell";
import { Button, Card, CardHeader, Select } from "@/components/ui/primitives";
import { api, ApiError } from "@/lib/api";
import { formatDateShort } from "@/lib/utils";

const TARGET_FIELDS = [
  "student_code",
  "full_name",
  "email",
  "department_code",
  "semester",
  "attendance_percentage",
  "quiz_average",
  "assignment_average",
  "midterm_marks",
  "previous_semester_gpa",
  "current_semester_gpa",
];

interface PreviewResponse {
  headers: string[];
  suggested_mapping: Record<string, string>;
  total_rows: number;
  valid_count: number;
  duplicate_count: number;
  error_count: number;
  missing_value_report: Record<string, number>;
  duplicates: Array<{ row: number; student_code: string; reason: string }>;
  errors: Array<{ row: number; student_code: string; errors: string[] }>;
  preview_rows: Array<Record<string, unknown>>;
}

interface ImportHistoryItem {
  id: number;
  filename: string;
  uploaded_by: string;
  total_rows: number;
  imported_rows: number;
  skipped_rows: number;
  error_count: number;
  status: string;
  created_at: string;
}

export default function StudentImportPage() {
  const [file, setFile] = useState<File | null>(null);
  const [preview, setPreview] = useState<PreviewResponse | null>(null);
  const [mapping, setMapping] = useState<Record<string, string>>({});
  const [history, setHistory] = useState<ImportHistoryItem[]>([]);
  const [loading, setLoading] = useState(false);
  const [resultMsg, setResultMsg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const loadHistory = () => {
    api.get<ImportHistoryItem[]>("/api/imports/history").then(setHistory).catch(() => {});
  };

  useEffect(() => {
    loadHistory();
  }, []);

  const handlePreview = async (selectedFile: File, customMapping?: Record<string, string>) => {
    setLoading(true);
    setError(null);
    setResultMsg(null);
    try {
      const fd = new FormData();
      fd.append("file", selectedFile);
      if (customMapping) {
        fd.append("column_mapping_json", JSON.stringify(customMapping));
      }
      const res = await api.post<PreviewResponse>("/api/imports/preview", fd);
      setPreview(res);
      setMapping(res.suggested_mapping);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to parse CSV.");
    } finally {
      setLoading(false);
    }
  };

  const handleConfirmImport = async () => {
    if (!file) return;
    setLoading(true);
    setError(null);
    try {
      const fd = new FormData();
      fd.append("file", file);
      fd.append("column_mapping_json", JSON.stringify(mapping));
      const res = await api.post<{
        imported_rows: number;
        skipped_rows: number;
        duplicate_count: number;
        error_count: number;
      }>("/api/imports/confirm", fd);
      setResultMsg(
        `Import finished: ${res.imported_rows} new students imported, ${res.skipped_rows} skipped (${res.duplicate_count} duplicates, ${res.error_count} row errors).`
      );
      setPreview(null);
      setFile(null);
      loadHistory();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Import confirmation failed.");
    } finally {
      setLoading(false);
    }
  };

  const downloadSampleCsv = () => {
    const csv = [
      "student_code,full_name,email,department_code,semester,attendance_percentage,quiz_average,assignment_average,midterm_marks,previous_semester_gpa,current_semester_gpa",
      "STU-2026-901,Zainab Farooq,zainab.farooq@edupredict.edu,CS,4,63,56,60,52,2.25,2.10",
      "STU-2026-902,Omer Suleman,omer.suleman@edupredict.edu,SE,5,89,84,87,82,3.48,3.55",
    ].join("\n");
    const blob = new Blob([csv], { type: "text/csv;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "edupredict_sample_import.csv";
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <AppShell>
      <div className="space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <Link href="/students" className="inline-flex items-center gap-1.5 text-xs font-medium text-navy-700 hover:underline">
              <ArrowLeft className="h-3.5 w-3.5" /> Back to Students
            </Link>
            <h1 className="mt-1 text-xl font-bold text-navy-900">Academic Dataset CSV Import</h1>
            <p className="text-xs text-slate-500">
              Map CSV columns, validate ranges, detect duplicates without overwriting existing records, and preview before importing.
            </p>
          </div>
          <Button variant="outline" size="sm" onClick={downloadSampleCsv}>
            <FileSpreadsheet className="h-3.5 w-3.5" /> Download Sample CSV
          </Button>
        </div>

        {error && <div className="rounded-xl border border-red-200 bg-red-50 p-4 text-xs text-red-700">{error}</div>}
        {resultMsg && (
          <div className="flex items-center gap-2 rounded-xl border border-emerald-200 bg-emerald-50 p-4 text-xs font-medium text-emerald-800">
            <CheckCircle2 className="h-4 w-4 shrink-0" /> {resultMsg}
          </div>
        )}

        <Card className="p-6">
          <label className="flex cursor-pointer flex-col items-center justify-center rounded-xl border-2 border-dashed border-slate-200 bg-slate-50/70 p-8 text-center hover:border-navy-400">
            <UploadCloud className="h-8 w-8 text-navy-600" />
            <span className="mt-2 text-sm font-semibold text-navy-900">
              {file ? file.name : "Select a UTF-8 CSV file to preview"}
            </span>
            <span className="mt-1 text-xs text-slate-500">Max 10 MB · Duplicates are safely flagged and skipped</span>
            <input
              type="file"
              accept=".csv"
              className="hidden"
              onChange={(e) => {
                const f = e.target.files?.[0];
                if (f) {
                  setFile(f);
                  handlePreview(f);
                }
              }}
            />
          </label>
        </Card>

        {preview && (
          <div className="space-y-6">
            <Card>
              <CardHeader
                title="Step 2: Column Mapping & Validation Summary"
                subtitle={`Total Rows: ${preview.total_rows} · Valid: ${preview.valid_count} · Duplicates: ${preview.duplicate_count} · Errors: ${preview.error_count}`}
                action={
                  <div className="flex gap-2">
                    <Button
                      variant="outline"
                      size="sm"
                      disabled={loading || !file}
                      onClick={() => file && handlePreview(file, mapping)}
                    >
                      Re-validate Mapping
                    </Button>
                    <Button
                      size="sm"
                      disabled={loading || preview.valid_count === 0}
                      onClick={handleConfirmImport}
                    >
                      Confirm Import ({preview.valid_count} valid rows)
                    </Button>
                  </div>
                }
              />
              <div className="grid gap-3 p-5 sm:grid-cols-2 lg:grid-cols-3">
                {TARGET_FIELDS.map((field) => (
                  <div key={field} className="space-y-1">
                    <label className="block text-[11px] font-semibold text-slate-600">{field}</label>
                    <Select
                      className="w-full text-xs"
                      value={mapping[field] || ""}
                      onChange={(e) => setMapping({ ...mapping, [field]: e.target.value })}
                    >
                      <option value="">-- Unmapped --</option>
                      {preview.headers.map((h) => (
                        <option key={h} value={h}>
                          {h}
                        </option>
                      ))}
                    </Select>
                  </div>
                ))}
              </div>
            </Card>

            {(preview.error_count > 0 || preview.duplicate_count > 0) && (
              <Card className="border-amber-200 bg-amber-50/30 p-5">
                <div className="flex items-center gap-2 text-xs font-bold text-amber-800">
                  <AlertCircle className="h-4 w-4" /> Validation & Duplicate Report
                </div>
                <div className="mt-2 space-y-1 text-xs text-amber-900">
                  {preview.duplicates.map((d, i) => (
                    <div key={`dup-${i}`}>
                      Row {d.row} ({d.student_code}): {d.reason} (skipped to prevent silent overwrite)
                    </div>
                  ))}
                  {preview.errors.map((err, i) => (
                    <div key={`err-${i}`} className="text-red-700">
                      Row {err.row} ({err.student_code}): {err.errors.join("; ")}
                    </div>
                  ))}
                </div>
              </Card>
            )}

            <Card>
              <CardHeader title="Preview Rows" subtitle="Showing up to first 50 rows prior to database commit" />
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead className="border-b border-slate-100 bg-slate-50 uppercase text-slate-500">
                    <tr>
                      <th className="px-4 py-2.5">Row</th>
                      <th className="px-4 py-2.5">Student ID</th>
                      <th className="px-4 py-2.5">Name</th>
                      <th className="px-4 py-2.5">Dept</th>
                      <th className="px-4 py-2.5">Attendance</th>
                      <th className="px-4 py-2.5">GPA</th>
                      <th className="px-4 py-2.5">Status</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {preview.preview_rows.map((r, i) => (
                      <tr key={i}>
                        <td className="px-4 py-2">{String(r.row_number)}</td>
                        <td className="px-4 py-2 font-medium">{String(r.student_code || "—")}</td>
                        <td className="px-4 py-2">{String(r.full_name || "—")}</td>
                        <td className="px-4 py-2">{String(r.department_code || "—")}</td>
                        <td className="px-4 py-2">{String(r.attendance_percentage ?? "—")}%</td>
                        <td className="px-4 py-2">{String(r.current_semester_gpa ?? "—")}</td>
                        <td className="px-4 py-2 font-semibold">{String(r.status)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </Card>
          </div>
        )}

        <Card>
          <CardHeader title="Import History" subtitle="Audit trail of uploaded academic CSV batches" />
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-slate-100 bg-slate-50 uppercase text-slate-500">
                <tr>
                  <th className="px-5 py-3">File</th>
                  <th className="px-5 py-3">Uploaded By</th>
                  <th className="px-5 py-3">Imported / Total</th>
                  <th className="px-5 py-3">Skipped</th>
                  <th className="px-5 py-3">Status</th>
                  <th className="px-5 py-3">Date</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {history.length === 0 ? (
                  <tr>
                    <td colSpan={6} className="px-5 py-6 text-center text-slate-500">
                      No CSV import batches recorded yet.
                    </td>
                  </tr>
                ) : (
                  history.map((h) => (
                    <tr key={h.id}>
                      <td className="px-5 py-3 font-medium text-navy-900">{h.filename}</td>
                      <td className="px-5 py-3">{h.uploaded_by}</td>
                      <td className="px-5 py-3">
                        {h.imported_rows} / {h.total_rows}
                      </td>
                      <td className="px-5 py-3">{h.skipped_rows}</td>
                      <td className="px-5 py-3 font-semibold">{h.status}</td>
                      <td className="px-5 py-3 text-slate-500">{formatDateShort(h.created_at)}</td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </Card>
      </div>
    </AppShell>
  );
}
