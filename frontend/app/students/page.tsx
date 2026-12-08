"use client";

import React, { Suspense, useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { Edit2, Plus, Search, Trash2, Upload, Users } from "lucide-react";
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
import { useAuth } from "@/hooks/useAuth";
import { api, ApiError } from "@/lib/api";
import { Department, StudentSummary } from "@/types";

function StudentsContent() {
  const { user, academicYear } = useAuth();
  const searchParams = useSearchParams();
  const [students, setStudents] = useState<StudentSummary[]>([]);
  const [departments, setDepartments] = useState<Department[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [search, setSearch] = useState(searchParams.get("search") || "");
  const [deptFilter, setDeptFilter] = useState("");
  const [semFilter, setSemFilter] = useState("");
  const [riskFilter, setRiskFilter] = useState("");
  const [sortBy, setSortBy] = useState("name");
  const [sortDir, setSortDir] = useState("asc");

  const [modalOpen, setModalOpen] = useState(false);
  const [editing, setEditing] = useState<StudentSummary | null>(null);
  const [saving, setSaving] = useState(false);
  const [formErr, setFormErr] = useState<string | null>(null);

  const [form, setForm] = useState({
    student_code: "",
    full_name: "",
    email: "",
    department_id: "1",
    degree_program: "B.S. Computer Science",
    current_semester: "4",
    academic_year: academicYear,
    enrollment_date: new Date().toISOString().slice(0, 10),
    attendance_percentage: "80",
    quiz_average: "75",
    assignment_average: "78",
    midterm_marks: "72",
    previous_semester_gpa: "3.0",
    current_semester_gpa: "3.05",
    participation_score: "76",
  });

  const loadStudents = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const qs = new URLSearchParams();
      if (search.trim()) qs.set("search", search.trim());
      if (deptFilter) qs.set("department_code", deptFilter);
      if (semFilter) qs.set("semester", semFilter);
      if (riskFilter) qs.set("risk_category", riskFilter);
      qs.set("sort_by", sortBy);
      qs.set("sort_dir", sortDir);
      const data = await api.get<StudentSummary[]>(`/api/students?${qs.toString()}`);
      setStudents(data);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to load students.");
    } finally {
      setLoading(false);
    }
  }, [search, deptFilter, semFilter, riskFilter, sortBy, sortDir]);

  useEffect(() => {
    api.get<Department[]>("/api/departments").then(setDepartments).catch(() => {});
  }, []);

  useEffect(() => {
    loadStudents();
  }, [loadStudents]);

  const openCreateModal = () => {
    setEditing(null);
    setFormErr(null);
    setForm({
      student_code: `STU-2026-${Math.floor(100 + Math.random() * 899)}`,
      full_name: "",
      email: "",
      department_id: String(departments[0]?.id || 1),
      degree_program: "B.S. Computer Science",
      current_semester: "4",
      academic_year: academicYear,
      enrollment_date: new Date().toISOString().slice(0, 10),
      attendance_percentage: "78",
      quiz_average: "74",
      assignment_average: "76",
      midterm_marks: "70",
      previous_semester_gpa: "2.95",
      current_semester_gpa: "3.00",
      participation_score: "75",
    });
    setModalOpen(true);
  };

  const openEditModal = (stu: StudentSummary) => {
    setEditing(stu);
    setFormErr(null);
    setForm({
      student_code: stu.student_code,
      full_name: stu.full_name,
      email: stu.email,
      department_id: String(stu.department_id),
      degree_program: stu.degree_program,
      current_semester: String(stu.current_semester),
      academic_year: stu.academic_year,
      enrollment_date: stu.enrollment_date,
      attendance_percentage: String(stu.attendance_percentage),
      quiz_average: String(stu.quiz_average),
      assignment_average: String(stu.assignment_average),
      midterm_marks: String(stu.midterm_marks),
      previous_semester_gpa: String(stu.previous_semester_gpa),
      current_semester_gpa: String(stu.current_semester_gpa),
      participation_score: String(stu.participation_score),
    });
    setModalOpen(true);
  };

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setFormErr(null);
    try {
      const payload = {
        student_code: form.student_code,
        full_name: form.full_name,
        email: form.email,
        department_id: Number(form.department_id),
        degree_program: form.degree_program,
        current_semester: Number(form.current_semester),
        academic_year: form.academic_year,
        enrollment_date: form.enrollment_date,
        attendance_percentage: Number(form.attendance_percentage),
        quiz_average: Number(form.quiz_average),
        assignment_average: Number(form.assignment_average),
        midterm_marks: Number(form.midterm_marks),
        previous_semester_gpa: Number(form.previous_semester_gpa),
        current_semester_gpa: Number(form.current_semester_gpa),
        participation_score: Number(form.participation_score),
      };
      if (editing) {
        await api.put(`/api/students/${editing.id}`, payload);
      } else {
        await api.post("/api/students", payload);
      }
      setModalOpen(false);
      loadStudents();
    } catch (err) {
      setFormErr(err instanceof ApiError ? err.message : "Failed to save student record.");
    } finally {
      setSaving(false);
    }
  };

  const handleDeactivate = async (stu: StudentSummary) => {
    if (!confirm(`Deactivate student ${stu.full_name} (${stu.student_code})?`)) return;
    try {
      await api.delete(`/api/students/${stu.id}`);
      loadStudents();
    } catch (err) {
      alert(err instanceof ApiError ? err.message : "Failed to deactivate student.");
    }
  };

  return (
    <AppShell>
      <div className="space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h1 className="text-xl font-bold text-navy-900">Student Management</h1>
            <p className="text-xs text-slate-500">
              Monitor academic metrics, filter by risk category, and inspect individual SHAP profiles.
            </p>
          </div>
          {user?.role === "ADMIN" && (
            <div className="flex items-center gap-2">
              <Link
                href="/students/import"
                className="inline-flex h-9 items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3.5 text-xs font-medium text-navy-800 hover:bg-slate-50"
              >
                <Upload className="h-3.5 w-3.5" /> Import CSV
              </Link>
              <Button onClick={openCreateModal} size="sm">
                <Plus className="h-4 w-4" /> Add Student
              </Button>
            </div>
          )}
        </div>

        {/* Filters */}
        <Card className="p-4">
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
            <div className="relative lg:col-span-2">
              <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
              <Input
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                placeholder="Search by student ID, name, or email..."
                className="pl-9"
              />
            </div>

            <Select value={deptFilter} onChange={(e) => setDeptFilter(e.target.value)}>
              <option value="">All Departments</option>
              {departments.map((d) => (
                <option key={d.id} value={d.code}>
                  {d.code} – {d.name}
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

            <Select value={riskFilter} onChange={(e) => setRiskFilter(e.target.value)}>
              <option value="">All Risk Levels</option>
              <option value="HIGH">High Risk</option>
              <option value="MEDIUM">Medium Risk</option>
              <option value="LOW">Low Risk</option>
            </Select>
          </div>

          <div className="mt-3 flex flex-wrap items-center justify-between gap-2 border-t border-slate-100 pt-3 text-xs text-slate-500">
            <span>Showing {students.length} active students</span>
            <div className="flex items-center gap-2">
              <span>Sort by:</span>
              <Select
                value={sortBy}
                onChange={(e) => setSortBy(e.target.value)}
                className="h-7 text-xs"
              >
                <option value="name">Name</option>
                <option value="risk">Risk Level</option>
                <option value="attendance">Attendance</option>
                <option value="gpa">Current GPA</option>
                <option value="semester">Semester</option>
              </Select>
              <Button
                variant="outline"
                size="sm"
                className="h-7 px-2"
                onClick={() => setSortDir((d) => (d === "asc" ? "desc" : "asc"))}
              >
                {sortDir === "asc" ? "↑ Asc" : "↓ Desc"}
              </Button>
            </div>
          </div>
        </Card>

        {error && (
          <div className="rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700">{error}</div>
        )}

        {/* Students Table */}
        <Card>
          {loading ? (
            <div className="space-y-3 p-5">
              {[...Array(6)].map((_, i) => (
                <Skeleton key={i} className="h-12" />
              ))}
            </div>
          ) : students.length === 0 ? (
            <div className="p-6">
              <EmptyState
                icon={Users}
                title="No students match these filters"
                description="Try clearing your department, semester, or risk filters, or add a new student record."
              />
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead className="border-b border-slate-100 bg-slate-50 text-xs uppercase text-slate-500">
                  <tr>
                    <th className="px-5 py-3">Student</th>
                    <th className="px-5 py-3">Department / Sem</th>
                    <th className="px-5 py-3">Attendance</th>
                    <th className="px-5 py-3">Midterm</th>
                    <th className="px-5 py-3">Curr GPA</th>
                    <th className="px-5 py-3">AI Risk</th>
                    <th className="px-5 py-3 text-right">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {students.map((s) => (
                    <tr key={s.id} className="hover:bg-slate-50/70">
                      <td className="px-5 py-3">
                        <Link
                          href={`/students/${s.id}`}
                          className="font-semibold text-navy-900 hover:text-navy-600 hover:underline"
                        >
                          {s.full_name}
                        </Link>
                        <div className="text-xs text-slate-500">
                          {s.student_code} · {s.email}
                        </div>
                      </td>
                      <td className="px-5 py-3 text-xs text-slate-700">
                        <div className="font-medium">{s.department_name}</div>
                        <div className="text-slate-500">Sem {s.current_semester}</div>
                      </td>
                      <td className="px-5 py-3 text-xs font-medium">{s.attendance_percentage}%</td>
                      <td className="px-5 py-3 text-xs font-medium">{s.midterm_marks}%</td>
                      <td className="px-5 py-3 text-xs font-semibold text-navy-800">
                        {s.current_semester_gpa.toFixed(2)}
                      </td>
                      <td className="px-5 py-3">
                        <RiskBadge risk={s.latest_risk_category} />
                      </td>
                      <td className="px-5 py-3 text-right">
                        <div className="inline-flex items-center gap-1.5">
                          <Link
                            href={`/students/${s.id}`}
                            className="rounded-md px-2 py-1 text-xs font-medium text-navy-700 hover:bg-navy-50"
                          >
                            Profile
                          </Link>
                          {(user?.role === "ADMIN" || user?.role === "TEACHER") && (
                            <button
                              onClick={() => openEditModal(s)}
                              title="Edit student"
                              className="rounded-md p-1.5 text-slate-500 hover:bg-slate-100 hover:text-navy-800"
                            >
                              <Edit2 className="h-3.5 w-3.5" />
                            </button>
                          )}
                          {user?.role === "ADMIN" && (
                            <button
                              onClick={() => handleDeactivate(s)}
                              title="Deactivate student"
                              className="rounded-md p-1.5 text-slate-500 hover:bg-red-50 hover:text-red-600"
                            >
                              <Trash2 className="h-3.5 w-3.5" />
                            </button>
                          )}
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </Card>
      </div>

      {/* Add / Edit Modal */}
      <Modal
        open={modalOpen}
        onClose={() => setModalOpen(false)}
        title={editing ? `Edit ${editing.full_name}` : "Add New Student"}
        subtitle="Saving academic updates automatically recalculates the calibrated AI risk prediction and SHAP factors."
        maxWidth="max-w-2xl"
      >
        <form onSubmit={handleSave} className="space-y-4">
          {formErr && (
            <div className="rounded-lg border border-red-200 bg-red-50 p-3 text-xs text-red-700">{formErr}</div>
          )}
          <div className="grid gap-3 sm:grid-cols-2">
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">Student ID</label>
              <Input
                required
                disabled={Boolean(editing)}
                value={form.student_code}
                onChange={(e) => setForm({ ...form, student_code: e.target.value })}
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">Full Name</label>
              <Input
                required
                value={form.full_name}
                onChange={(e) => setForm({ ...form, full_name: e.target.value })}
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">Email</label>
              <Input
                type="email"
                required
                value={form.email}
                onChange={(e) => setForm({ ...form, email: e.target.value })}
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">Department</label>
              <Select
                className="w-full"
                value={form.department_id}
                onChange={(e) => setForm({ ...form, department_id: e.target.value })}
              >
                {departments.map((d) => (
                  <option key={d.id} value={String(d.id)}>
                    {d.name}
                  </option>
                ))}
              </Select>
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">Degree Program</label>
              <Input
                required
                value={form.degree_program}
                onChange={(e) => setForm({ ...form, degree_program: e.target.value })}
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">Semester (1–12)</label>
              <Input
                type="number"
                min={1}
                max={12}
                required
                value={form.current_semester}
                onChange={(e) => setForm({ ...form, current_semester: e.target.value })}
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">Attendance %</label>
              <Input
                type="number"
                step="0.1"
                min={0}
                max={100}
                required
                value={form.attendance_percentage}
                onChange={(e) => setForm({ ...form, attendance_percentage: e.target.value })}
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">Quiz Average %</label>
              <Input
                type="number"
                step="0.1"
                min={0}
                max={100}
                required
                value={form.quiz_average}
                onChange={(e) => setForm({ ...form, quiz_average: e.target.value })}
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">Assignment Average %</label>
              <Input
                type="number"
                step="0.1"
                min={0}
                max={100}
                required
                value={form.assignment_average}
                onChange={(e) => setForm({ ...form, assignment_average: e.target.value })}
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">Midterm Marks %</label>
              <Input
                type="number"
                step="0.1"
                min={0}
                max={100}
                required
                value={form.midterm_marks}
                onChange={(e) => setForm({ ...form, midterm_marks: e.target.value })}
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">Previous Semester GPA</label>
              <Input
                type="number"
                step="0.01"
                min={0}
                max={4}
                required
                value={form.previous_semester_gpa}
                onChange={(e) => setForm({ ...form, previous_semester_gpa: e.target.value })}
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">Current Semester GPA</label>
              <Input
                type="number"
                step="0.01"
                min={0}
                max={4}
                required
                value={form.current_semester_gpa}
                onChange={(e) => setForm({ ...form, current_semester_gpa: e.target.value })}
              />
            </div>
          </div>

          <div className="flex justify-end gap-2 border-t border-slate-100 pt-4">
            <Button type="button" variant="outline" onClick={() => setModalOpen(false)}>
              Cancel
            </Button>
            <Button type="submit" disabled={saving}>
              {saving ? "Saving & Predicting..." : editing ? "Save Changes" : "Create Student"}
            </Button>
          </div>
        </form>
      </Modal>
    </AppShell>
  );
}

export default function StudentsPage() {
  return (
    <Suspense fallback={<div className="p-8 text-center text-sm text-slate-500">Loading students...</div>}>
      <StudentsContent />
    </Suspense>
  );
}
