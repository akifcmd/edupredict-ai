"use client";

import React, { useEffect, useState } from "react";
import { RefreshCw, Save, UserPlus } from "lucide-react";
import { AppShell } from "@/components/layout/AppShell";
import { Button, Card, CardHeader, Input, Modal, Select } from "@/components/ui/primitives";
import { useAuth } from "@/hooks/useAuth";
import { api, ApiError } from "@/lib/api";
import { Department, Teacher } from "@/types";

export default function SettingsPage() {
  const { user } = useAuth();
  const [settings, setSettings] = useState({
    university_name: "",
    active_academic_year: "2026-2027",
    high_risk_threshold: "0.55",
    medium_risk_threshold: "0.30",
    active_model_version: "",
    active_model_algorithm: "",
    is_synthetic_demo: true,
  });
  const [teachers, setTeachers] = useState<Teacher[]>([]);
  const [departments, setDepartments] = useState<Department[]>([]);
  const [saving, setSaving] = useState(false);
  const [retraining, setRetraining] = useState(false);
  const [datasetFile, setDatasetFile] = useState<File | null>(null);
  const [msg, setMsg] = useState<string | null>(null);

  const [teacherModal, setTeacherModal] = useState(false);
  const [teacherForm, setTeacherForm] = useState({
    full_name: "",
    email: "",
    password: "Teacher@12345",
    employee_code: "",
    department_id: "1",
    title: "Assistant Professor",
    specialization: "",
  });

  const loadAll = () => {
    api
      .get<typeof settings>("/api/settings")
      .then((s) =>
        setSettings({
          ...s,
          high_risk_threshold: String(s.high_risk_threshold),
          medium_risk_threshold: String(s.medium_risk_threshold),
        })
      )
      .catch(() => {});

    if (user?.role === "ADMIN" || user?.role === "TEACHER") {
      api.get<Teacher[]>("/api/teachers").then(setTeachers).catch(() => {});
      api.get<Department[]>("/api/departments").then(setDepartments).catch(() => {});
    }
  };

  useEffect(() => {
    if (user) loadAll();
  }, [user]);

  const handleSaveSettings = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setMsg(null);
    try {
      await api.put("/api/settings", {
        university_name: settings.university_name,
        active_academic_year: settings.active_academic_year,
        high_risk_threshold: Number(settings.high_risk_threshold),
        medium_risk_threshold: Number(settings.medium_risk_threshold),
      });
      setMsg("Academic and threshold settings saved.");
    } catch (err) {
      alert(err instanceof ApiError ? err.message : "Failed to save settings.");
    } finally {
      setSaving(false);
    }
  };

  const handleRetrain = async () => {
    setRetraining(true);
    setMsg(null);
    try {
      const fd = new FormData();
      if (datasetFile) {
        fd.append("dataset_file", datasetFile);
        fd.append("dataset_label", `Authorized Dataset (${datasetFile.name})`);
      }
      const res = await api.post<{ message: string }>("/api/ml/retrain", fd);
      setMsg(res.message);
      setDatasetFile(null);
      loadAll();
    } catch (err) {
      alert(err instanceof ApiError ? err.message : "Retraining failed.");
    } finally {
      setRetraining(false);
    }
  };

  const handleCreateTeacher = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await api.post("/api/teachers", {
        ...teacherForm,
        department_id: Number(teacherForm.department_id),
      });
      setTeacherModal(false);
      loadAll();
    } catch (err) {
      alert(err instanceof ApiError ? err.message : "Failed to add teacher.");
    }
  };

  return (
    <AppShell>
      <div className="space-y-6">
        <div>
          <h1 className="text-xl font-bold text-navy-900">Settings & Configuration</h1>
          <p className="text-xs text-slate-500">
            Manage institutional parameters, risk classification thresholds, faculty advisors, and ML training data.
          </p>
        </div>

        {msg && (
          <div className="rounded-xl border border-emerald-200 bg-emerald-50 p-4 text-xs font-medium text-emerald-800">
            {msg}
          </div>
        )}

        <Card className="p-5">
          <div className="text-xs font-semibold uppercase tracking-wide text-slate-400">Signed-In Profile</div>
          <div className="mt-2 flex flex-wrap items-center justify-between gap-2">
            <div>
              <div className="text-sm font-bold text-navy-900">{user?.full_name}</div>
              <div className="text-xs text-slate-500">{user?.email}</div>
            </div>
            <span className="rounded-full bg-navy-50 px-3 py-1 text-xs font-semibold text-navy-800">
              Role: {user?.role}
            </span>
          </div>
        </Card>

        {user?.role === "ADMIN" && (
          <>
            <Card>
              <CardHeader
                title="Academic & Risk Threshold Settings"
                subtitle="Configure calibrated probability cutoffs used for early-warning classification"
              />
              <form onSubmit={handleSaveSettings} className="grid gap-4 p-5 sm:grid-cols-2">
                <div>
                  <label className="mb-1 block text-xs font-semibold text-slate-700">University Name</label>
                  <Input
                    value={settings.university_name}
                    onChange={(e) => setSettings({ ...settings, university_name: e.target.value })}
                  />
                </div>
                <div>
                  <label className="mb-1 block text-xs font-semibold text-slate-700">Active Academic Year</label>
                  <Input
                    value={settings.active_academic_year}
                    onChange={(e) => setSettings({ ...settings, active_academic_year: e.target.value })}
                  />
                </div>
                <div>
                  <label className="mb-1 block text-xs font-semibold text-slate-700">
                    High Risk Threshold (0.30 – 0.90)
                  </label>
                  <Input
                    type="number"
                    step="0.01"
                    min={0.3}
                    max={0.9}
                    value={settings.high_risk_threshold}
                    onChange={(e) => setSettings({ ...settings, high_risk_threshold: e.target.value })}
                  />
                </div>
                <div>
                  <label className="mb-1 block text-xs font-semibold text-slate-700">
                    Medium Risk Threshold (0.10 – 0.60)
                  </label>
                  <Input
                    type="number"
                    step="0.01"
                    min={0.1}
                    max={0.6}
                    value={settings.medium_risk_threshold}
                    onChange={(e) => setSettings({ ...settings, medium_risk_threshold: e.target.value })}
                  />
                </div>
                <div className="sm:col-span-2 flex justify-end">
                  <Button type="submit" disabled={saving}>
                    <Save className="h-4 w-4" /> {saving ? "Saving..." : "Save Configuration"}
                  </Button>
                </div>
              </form>
            </Card>

            <Card>
              <CardHeader
                title="Machine Learning Model Governance"
                subtitle={`Active: ${settings.active_model_algorithm || "N/A"} (${settings.active_model_version || "N/A"})`}
              />
              <div className="space-y-4 p-5">
                <div className="rounded-lg border border-slate-200 bg-slate-50 p-3 text-xs text-slate-700">
                  Status:{" "}
                  <strong>
                    {settings.is_synthetic_demo
                      ? "Synthetic Demonstration Model (not validated on real university records)"
                      : "Authorized Institutional Dataset Model"}
                  </strong>
                </div>
                <div className="flex flex-wrap items-center gap-3">
                  <input
                    type="file"
                    accept=".csv"
                    onChange={(e) => setDatasetFile(e.target.files?.[0] || null)}
                    className="text-xs text-slate-600"
                  />
                  <Button onClick={handleRetrain} disabled={retraining} variant="secondary" size="sm">
                    <RefreshCw className={`h-3.5 w-3.5 ${retraining ? "animate-spin" : ""}`} />
                    {retraining
                      ? "Training & Selecting Model..."
                      : datasetFile
                      ? "Train on Uploaded Dataset"
                      : "Retrain Synthetic Demo Pipeline"}
                  </Button>
                </div>
              </div>
            </Card>

            <Card>
              <CardHeader
                title="Faculty & Teacher Management"
                subtitle="Authorized teachers and academic advisors"
                action={
                  <Button size="sm" onClick={() => setTeacherModal(true)}>
                    <UserPlus className="h-3.5 w-3.5" /> Add Teacher
                  </Button>
                }
              />
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead className="border-b border-slate-100 bg-slate-50 uppercase text-slate-500">
                    <tr>
                      <th className="px-5 py-3">Faculty Member</th>
                      <th className="px-5 py-3">Code</th>
                      <th className="px-5 py-3">Department</th>
                      <th className="px-5 py-3">Title</th>
                      <th className="px-5 py-3">Assigned Students</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {teachers.map((t) => (
                      <tr key={t.id}>
                        <td className="px-5 py-3">
                          <div className="font-semibold text-navy-900">{t.full_name}</div>
                          <div className="text-slate-500">{t.email}</div>
                        </td>
                        <td className="px-5 py-3">{t.employee_code}</td>
                        <td className="px-5 py-3">{t.department_name}</td>
                        <td className="px-5 py-3">{t.title}</td>
                        <td className="px-5 py-3 font-semibold">{t.assigned_student_count}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </Card>
          </>
        )}
      </div>

      <Modal open={teacherModal} onClose={() => setTeacherModal(false)} title="Register Faculty Teacher">
        <form onSubmit={handleCreateTeacher} className="space-y-3">
          <div>
            <label className="mb-1 block text-xs font-semibold text-slate-700">Full Name</label>
            <Input
              required
              value={teacherForm.full_name}
              onChange={(e) => setTeacherForm({ ...teacherForm, full_name: e.target.value })}
            />
          </div>
          <div>
            <label className="mb-1 block text-xs font-semibold text-slate-700">Email</label>
            <Input
              type="email"
              required
              value={teacherForm.email}
              onChange={(e) => setTeacherForm({ ...teacherForm, email: e.target.value })}
            />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">Employee Code</label>
              <Input
                required
                placeholder="FAC-104"
                value={teacherForm.employee_code}
                onChange={(e) => setTeacherForm({ ...teacherForm, employee_code: e.target.value })}
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">Department</label>
              <Select
                className="w-full"
                value={teacherForm.department_id}
                onChange={(e) => setTeacherForm({ ...teacherForm, department_id: e.target.value })}
              >
                {departments.map((d) => (
                  <option key={d.id} value={String(d.id)}>
                    {d.name}
                  </option>
                ))}
              </Select>
            </div>
          </div>
          <div>
            <label className="mb-1 block text-xs font-semibold text-slate-700">Initial Password</label>
            <Input
              type="password"
              required
              minLength={8}
              value={teacherForm.password}
              onChange={(e) => setTeacherForm({ ...teacherForm, password: e.target.value })}
            />
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <Button type="button" variant="outline" onClick={() => setTeacherModal(false)}>
              Cancel
            </Button>
            <Button type="submit">Add Teacher</Button>
          </div>
        </form>
      </Modal>
    </AppShell>
  );
}
