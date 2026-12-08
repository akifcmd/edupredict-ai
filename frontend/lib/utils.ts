import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";
import { RiskCategory, InterventionStatus } from "@/types";

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

export function getRiskStyle(risk?: RiskCategory | null) {
  switch (risk) {
    case "HIGH":
      return {
        label: "High Risk",
        badgeClass: "bg-red-50 text-red-700 border-red-200 ring-red-600/20",
        dotClass: "bg-red-500",
        barColor: "#EF4444",
      };
    case "MEDIUM":
      return {
        label: "Medium Risk",
        badgeClass: "bg-amber-50 text-amber-700 border-amber-200 ring-amber-600/20",
        dotClass: "bg-amber-500",
        barColor: "#F59E0B",
      };
    case "LOW":
    default:
      return {
        label: "Low Risk",
        badgeClass: "bg-emerald-50 text-emerald-700 border-emerald-200 ring-emerald-600/20",
        dotClass: "bg-emerald-500",
        barColor: "#10B981",
      };
  }
}

export function getInterventionStatusStyle(status: InterventionStatus) {
  switch (status) {
    case "COMPLETED":
      return "bg-emerald-50 text-emerald-700 border-emerald-200";
    case "IN_PROGRESS":
      return "bg-blue-50 text-blue-700 border-blue-200";
    case "PENDING":
    default:
      return "bg-slate-100 text-slate-700 border-slate-200";
  }
}

export function formatPct(val?: number | null, digits = 1): string {
  if (val === undefined || val === null || Number.isNaN(val)) return "—";
  return `${val.toFixed(digits)}%`;
}

export function formatDateShort(iso?: string | null): string {
  if (!iso) return "—";
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return iso;
  return d.toLocaleDateString("en-US", { month: "short", day: "numeric", year: "numeric" });
}
