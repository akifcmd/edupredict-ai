"use client";

import React, { Suspense, useCallback, useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";
import { ClipboardCheck, Plus } from "lucide-react";
import { AppShell } from "@/components/layout/AppShell";
import {
  Button,
  Card,
  EmptyState,
  Input,
  Modal,
  Select,
  Skeleton,
} from "@/components/ui/primitives";
import { useAuth } from "@/hooks/useAuth";
import { api, ApiError } from "@/lib/api";
import { formatDateShort, getInterventionStatusStyle } from "@/lib/utils";
import { Intervention, InterventionStatus, StudentSummary } from "@/types";

const CATEGORIES = [
  "Academic counseling",
  "Additional learning resources",
  "Assignment support",
  "Extra tutoring",
  "Attendance follow-up",
  "Teacher consultation",
];

function InterventionsContent() {
  const { user } = useAuth();
  const params = useSearchParams();
  const [items, setItems] = useState<Intervention[]>([]);
  const [students, setStudents] = useState<StudentSummary[]>([]);
  const [loading, setLoading] = useState(true);
  const [statusFilter, setStatusFilter] = useState("");
  const [catFilter, setCatFilter] = useState("");

  const [createOpen, setCreateOpen] = useState(Boolean(params.get("student_id")));
  const [createForm, setCreateForm] = useState({
    student_id: params.get("student_id") || "",
    prediction_id: params.get("prediction_id") || "",
    category: "Academic counseling",
    title: "",
    description: "",
    due_date: new Date(Date.now() + 14 * 86400000).toISOString().slice(0, 10),
  });

  const [updatingItem, setUpdatingItem] = useState<Intervention | null>(null);
  const [updateForm, setUpdateForm] = useState<{ status: InterventionStatus; progress_notes: string }>({
    status: "IN_PROGRESS",
    progress_notes: "",
  });

  const loadData = useCallback(() => {
    setLoading(true);
    const qs = new URLSearchParams();
    if (statusFilter) qs.set("status", statusFilter);
    if (catFilter) qs.set("category", catFilter);
    api
      .get<Intervention[]>(`/api/interventions?${qs.toString()}`)
      .then(setItems)
      .catch(() => {})
      .finally(() => setLoading(false));
  }, [statusFilter, catFilter]);

  useEffect(() => {
    loadData();
    if (user?.role !== "STUDENT") {
      api.get<StudentSummary[]>("/api/students").then(setStudents).catch(() => {});
    }
  }, [loadData, user]);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await api.post("/api/interventions", {
        student_id: Number(createForm.student_id),
        prediction_id: createForm.prediction_id ? Number(createForm.prediction_id) : null,
        category: createForm.category,
        title: createForm.title,
        description: createForm.description,
        due_date: createForm.due_date,
      });
      setCreateOpen(false);
      setCreateForm({
        student_id: "",
        prediction_id: "",
        category: "Academic counseling",
        title: "",
        description: "",
        due_date: new Date(Date.now() + 14 * 86400000).toISOString().slice(0, 10),
      });
      loadData();
    } catch (err) {
      alert(err instanceof ApiError ? err.message : "Failed to create intervention.");
    }
  };

  const handleUpdate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!updatingItem) return;
    try {
      await api.put(`/api/interventions/${updatingItem.id}`, updateForm);
      setUpdatingItem(null);
      loadData();
    } catch (err) {
      alert(err instanceof ApiError ? err.message : "Failed to update progress.");
    }
  };

  return (
    <AppShell>
      <div className="space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h1 className="text-xl font-bold text-navy-900">Intervention Management</h1>
            <p className="text-xs text-slate-500">
              Coordinate academic support plans, record progress notes, and track completion across faculty advisors.
            </p>
          </div>
          {user?.role !== "STUDENT" && (
            <Button size="sm" onClick={() => setCreateOpen(true)}>
              <Plus className="h-4 w-4" /> New Intervention Plan
            </Button>
          )}
        </div>

        <Card className="grid gap-3 p-4 sm:grid-cols-2 lg:grid-cols-3">
          <Select value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)}>
            <option value="">All Statuses</option>
            <option value="PENDING">Pending</option>
            <option value="IN_PROGRESS">In Progress</option>
            <option value="COMPLETED">Completed</option>
          </Select>
          <Select value={catFilter} onChange={(e) => setCatFilter(e.target.value)}>
            <option value="">All Categories</option>
            {CATEGORIES.map((c) => (
              <option key={c} value={c}>
                {c}
              </option>
            ))}
          </Select>
        </Card>

        {loading ? (
          <div className="space-y-3">
            {[...Array(4)].map((_, i) => (
              <Skeleton key={i} className="h-28" />
            ))}
          </div>
        ) : items.length === 0 ? (
          <EmptyState
            icon={ClipboardCheck}
            title="No interventions found"
            description="Create a new academic support plan for a student or adjust your status/category filters."
          />
        ) : (
          <div className="grid gap-4 lg:grid-cols-2">
            {items.map((iv) => (
              <Card key={iv.id} className="flex flex-col justify-between p-5">
                <div>
                  <div className="flex items-start justify-between gap-2">
                    <div>
                      <span className="text-[11px] font-semibold uppercase tracking-wide text-navy-600">
                        {iv.category}
                      </span>
                      <h3 className="mt-0.5 text-sm font-bold text-navy-900">{iv.title}</h3>
                    </div>
                    <span
                      className={`rounded-full border px-2.5 py-0.5 text-[11px] font-semibold ${getInterventionStatusStyle(
                        iv.status
                      )}`}
                    >
                      {iv.status.replace("_", " ")}
                    </span>
                  </div>

                  <p className="mt-2 text-xs text-slate-600">{iv.description}</p>

                  <div className="mt-3 flex flex-wrap gap-x-4 gap-y-1 text-[11px] text-slate-500">
                    <span>
                      Student: <strong className="text-navy-900">{iv.student_name}</strong> ({iv.student_code})
                    </span>
                    <span>Advisor: {iv.teacher_name}</span>
                    <span>Due: {formatDateShort(iv.due_date)}</span>
                  </div>

                  {iv.updates.length > 0 && (
                    <div className="mt-4 space-y-2 border-t border-slate-100 pt-3">
                      <div className="text-[11px] font-semibold text-slate-500">Progress Timeline</div>
                      {iv.updates.slice(0, 3).map((u) => (
                        <div key={u.id} className="rounded-lg bg-slate-50 px-3 py-2 text-xs">
                          <div className="flex items-center justify-between text-[11px] text-slate-400">
                            <span className="font-semibold text-navy-800">{u.new_status}</span>
                            <span>{formatDateShort(u.created_at)}</span>
                          </div>
                          <p className="mt-0.5 text-slate-700">{u.progress_notes}</p>
                        </div>
                      ))}
                    </div>
                  )}
                </div>

                {user?.role !== "STUDENT" && (
                  <div className="mt-4 flex justify-end border-t border-slate-100 pt-3">
                    <Button
                      variant="secondary"
                      size="sm"
                      onClick={() => {
                        setUpdatingItem(iv);
                        setUpdateForm({ status: iv.status, progress_notes: "" });
                      }}
                    >
                      Update Status & Notes
                    </Button>
                  </div>
                )}
              </Card>
            ))}
          </div>
        )}
      </div>

      {/* Create Modal */}
      <Modal
        open={createOpen}
        onClose={() => setCreateOpen(false)}
        title="Create Academic Intervention"
        subtitle="Support plans help students recover through structured faculty guidance."
      >
        <form onSubmit={handleCreate} className="space-y-4">
          <div>
            <label className="mb-1 block text-xs font-semibold text-slate-700">Student</label>
            <Select
              required
              className="w-full"
              value={createForm.student_id}
              onChange={(e) => setCreateForm({ ...createForm, student_id: e.target.value })}
            >
              <option value="">Select student...</option>
              {students.map((s) => (
                <option key={s.id} value={String(s.id)}>
                  {s.full_name} ({s.student_code}) – {s.latest_risk_category || "N/A"}
                </option>
              ))}
            </Select>
          </div>
          <div>
            <label className="mb-1 block text-xs font-semibold text-slate-700">Category</label>
            <Select
              className="w-full"
              value={createForm.category}
              onChange={(e) => setCreateForm({ ...createForm, category: e.target.value })}
            >
              {CATEGORIES.map((c) => (
                <option key={c} value={c}>
                  {c}
                </option>
              ))}
            </Select>
          </div>
          <div>
            <label className="mb-1 block text-xs font-semibold text-slate-700">Title</label>
            <Input
              required
              value={createForm.title}
              onChange={(e) => setCreateForm({ ...createForm, title: e.target.value })}
            />
          </div>
          <div>
            <label className="mb-1 block text-xs font-semibold text-slate-700">Description</label>
            <textarea
              required
              rows={3}
              value={createForm.description}
              onChange={(e) => setCreateForm({ ...createForm, description: e.target.value })}
              className="w-full rounded-lg border border-slate-200 p-2.5 text-sm"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs font-semibold text-slate-700">Due Date</label>
            <Input
              type="date"
              required
              value={createForm.due_date}
              onChange={(e) => setCreateForm({ ...createForm, due_date: e.target.value })}
            />
          </div>
          <div className="flex justify-end gap-2">
            <Button type="button" variant="outline" onClick={() => setCreateOpen(false)}>
              Cancel
            </Button>
            <Button type="submit">Create Plan</Button>
          </div>
        </form>
      </Modal>

      {/* Update Modal */}
      <Modal
        open={Boolean(updatingItem)}
        onClose={() => setUpdatingItem(null)}
        title={`Update Progress: ${updatingItem?.title || ""}`}
      >
        <form onSubmit={handleUpdate} className="space-y-4">
          <div>
            <label className="mb-1 block text-xs font-semibold text-slate-700">Status</label>
            <Select
              className="w-full"
              value={updateForm.status}
              onChange={(e) =>
                setUpdateForm({ ...updateForm, status: e.target.value as InterventionStatus })
              }
            >
              <option value="PENDING">Pending</option>
              <option value="IN_PROGRESS">In Progress</option>
              <option value="COMPLETED">Completed</option>
            </Select>
          </div>
          <div>
            <label className="mb-1 block text-xs font-semibold text-slate-700">Progress Notes</label>
            <textarea
              required
              rows={3}
              placeholder="Document student attendance, tutoring progress, or outcome..."
              value={updateForm.progress_notes}
              onChange={(e) => setUpdateForm({ ...updateForm, progress_notes: e.target.value })}
              className="w-full rounded-lg border border-slate-200 p-2.5 text-sm"
            />
          </div>
          <div className="flex justify-end gap-2">
            <Button type="button" variant="outline" onClick={() => setUpdatingItem(null)}>
              Cancel
            </Button>
            <Button type="submit">Save Update</Button>
          </div>
        </form>
      </Modal>
    </AppShell>
  );
}

export default function InterventionsPage() {
  return (
    <Suspense fallback={<div className="p-8 text-center text-sm text-slate-500">Loading interventions...</div>}>
      <InterventionsContent />
    </Suspense>
  );
}
