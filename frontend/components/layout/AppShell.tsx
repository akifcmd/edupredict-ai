"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import {
  BarChart3,
  Bell,
  BrainCircuit,
  ClipboardCheck,
  FileText,
  GraduationCap,
  LayoutDashboard,
  LogOut,
  Menu,
  Search,
  Settings,
  Users,
  X,
} from "lucide-react";
import { useAuth } from "@/hooks/useAuth";
import { api } from "@/lib/api";
import { cn } from "@/lib/utils";
import { NotificationItem } from "@/types";

export function AppShell({ children }: { children: React.ReactNode }) {
  const { user, loading, academicYear, setAcademicYear, logout } = useAuth();
  const pathname = usePathname();
  const router = useRouter();
  const [mobileOpen, setMobileOpen] = useState(false);
  const [searchTerm, setSearchTerm] = useState("");
  const [notifOpen, setNotifOpen] = useState(false);
  const [notifications, setNotifications] = useState<NotificationItem[]>([]);

  useEffect(() => {
    if (!loading && !user) {
      router.replace("/login");
    }
  }, [loading, user, router]);

  useEffect(() => {
    if (!user) return;
    api
      .get<NotificationItem[]>("/api/notifications")
      .then(setNotifications)
      .catch(() => {});
  }, [user, pathname]);

  if (loading || !user) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-slate-50">
        <div className="flex flex-col items-center gap-3">
          <div className="h-9 w-9 animate-spin rounded-full border-4 border-navy-200 border-t-navy-800" />
          <p className="text-sm font-medium text-navy-800">Loading EduPredict AI...</p>
        </div>
      </div>
    );
  }

  const navItems =
    user.role === "STUDENT"
      ? [
          { href: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
          ...(user.student_id
            ? [{ href: `/students/${user.student_id}`, label: "My Profile", icon: Users }]
            : []),
          { href: "/interventions", label: "Support Plans", icon: ClipboardCheck },
          { href: "/settings", label: "Settings", icon: Settings },
        ]
      : [
          { href: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
          { href: "/students", label: "Students", icon: Users },
          { href: "/predictions", label: "AI Predictions", icon: BrainCircuit },
          { href: "/analytics", label: "Analytics", icon: BarChart3 },
          { href: "/interventions", label: "Interventions", icon: ClipboardCheck },
          { href: "/reports", label: "Reports", icon: FileText },
          { href: "/settings", label: "Settings", icon: Settings },
        ];

  const unreadCount = notifications.filter((n) => !n.is_read).length;

  const handleMarkRead = async (id: number, linkUrl?: string | null) => {
    try {
      await api.patch(`/api/notifications/${id}/read`);
      setNotifications((prev) => prev.map((n) => (n.id === id ? { ...n, is_read: true } : n)));
    } catch {
      // ignore
    }
    setNotifOpen(false);
    if (linkUrl) router.push(linkUrl);
  };

  const handleSearch = (e: React.FormEvent) => {
    e.preventDefault();
    if (!searchTerm.trim() || user.role === "STUDENT") return;
    router.push(`/students?search=${encodeURIComponent(searchTerm.trim())}`);
  };

  const SidebarContent = () => (
    <div className="flex h-full flex-col bg-gradient-to-b from-navy-900 via-navy-800 to-navy-900 text-white">
      <div className="flex items-center gap-3 border-b border-white/10 px-5 py-5">
        <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-white/10 ring-1 ring-white/20">
          <GraduationCap className="h-5 w-5 text-sky-300" />
        </div>
        <div>
          <div className="text-sm font-bold tracking-tight text-white">EduPredict AI</div>
          <div className="text-[11px] text-sky-200/80">Early Warning System</div>
        </div>
      </div>

      <nav className="flex-1 space-y-1 px-3 py-4" aria-label="Primary Navigation">
        {navItems.map((item) => {
          const active = pathname === item.href || (item.href !== "/dashboard" && pathname.startsWith(item.href));
          const Icon = item.icon;
          return (
            <Link
              key={item.href}
              href={item.href}
              onClick={() => setMobileOpen(false)}
              className={cn(
                "flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition-colors",
                active
                  ? "bg-white/15 text-white shadow-sm ring-1 ring-white/15"
                  : "text-slate-300 hover:bg-white/10 hover:text-white"
              )}
            >
              <Icon className={cn("h-4 w-4", active ? "text-sky-300" : "text-slate-400")} />
              {item.label}
            </Link>
          );
        })}
      </nav>

      <div className="border-t border-white/10 p-4">
        <div className="rounded-xl bg-white/5 p-3 text-xs text-slate-300 ring-1 ring-white/10">
          <div className="font-semibold text-white">Decision-Support Notice</div>
          <p className="mt-1 text-[11px] leading-relaxed text-slate-300/90">
            AI risk predictions assist faculty advising and never impose automated academic penalties.
          </p>
        </div>
      </div>
    </div>
  );

  return (
    <div className="flex min-h-screen bg-slate-50">
      {/* Desktop Sidebar */}
      <aside className="hidden w-64 shrink-0 lg:block">
        <div className="sticky top-0 h-screen">
          <SidebarContent />
        </div>
      </aside>

      {/* Mobile Drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <div className="fixed inset-0 bg-navy-900/60" onClick={() => setMobileOpen(false)} />
          <div className="relative z-10 w-64">
            <button
              onClick={() => setMobileOpen(false)}
              aria-label="Close navigation menu"
              className="absolute right-3 top-4 rounded-lg p-1 text-slate-300 hover:bg-white/10"
            >
              <X className="h-5 w-5" />
            </button>
            <SidebarContent />
          </div>
        </div>
      )}

      {/* Main Content Area */}
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-30 flex h-16 items-center justify-between gap-3 border-b border-slate-200/80 bg-white/95 px-4 backdrop-blur-sm sm:px-6">
          <div className="flex items-center gap-3">
            <button
              onClick={() => setMobileOpen(true)}
              aria-label="Open navigation menu"
              className="rounded-lg p-2 text-slate-600 hover:bg-slate-100 lg:hidden"
            >
              <Menu className="h-5 w-5" />
            </button>

            {user.role !== "STUDENT" && (
              <form onSubmit={handleSearch} className="relative hidden sm:block sm:w-64 md:w-80">
                <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
                <input
                  type="search"
                  value={searchTerm}
                  onChange={(e) => setSearchTerm(e.target.value)}
                  placeholder="Search students by name or ID..."
                  className="h-9 w-full rounded-lg border border-slate-200 bg-slate-50 pl-9 pr-3 text-sm text-slate-800 placeholder:text-slate-400 focus:border-navy-500 focus:bg-white focus:outline-none focus:ring-2 focus:ring-navy-500/20"
                />
              </form>
            )}
          </div>

          <div className="flex items-center gap-2 sm:gap-3">
            {/* Academic Year Selector */}
            <select
              aria-label="Academic Year"
              value={academicYear}
              onChange={(e) => setAcademicYear(e.target.value)}
              className="h-9 rounded-lg border border-slate-200 bg-slate-50 px-2.5 text-xs font-medium text-navy-900 focus:border-navy-500 focus:outline-none"
            >
              <option value="2026-2027">AY 2026-2027</option>
              <option value="2025-2026">AY 2025-2026</option>
              <option value="2024-2025">AY 2024-2025</option>
            </select>

            {/* Notifications */}
            <div className="relative">
              <button
                onClick={() => setNotifOpen((v) => !v)}
                aria-label="Notifications"
                className="relative rounded-lg border border-slate-200 bg-white p-2 text-slate-600 hover:bg-slate-50"
              >
                <Bell className="h-4 w-4" />
                {unreadCount > 0 && (
                  <span className="absolute -right-1 -top-1 flex h-4 min-w-4 items-center justify-center rounded-full bg-red-600 px-1 text-[10px] font-bold text-white">
                    {unreadCount}
                  </span>
                )}
              </button>

              {notifOpen && (
                <div className="absolute right-0 mt-2 w-80 rounded-xl border border-slate-200 bg-white shadow-elevated">
                  <div className="border-b border-slate-100 px-4 py-3">
                    <div className="text-xs font-semibold text-navy-900">Notifications</div>
                  </div>
                  <div className="max-h-72 divide-y divide-slate-100 overflow-y-auto">
                    {notifications.length === 0 ? (
                      <div className="px-4 py-6 text-center text-xs text-slate-500">
                        No notifications yet.
                      </div>
                    ) : (
                      notifications.map((n) => (
                        <button
                          key={n.id}
                          onClick={() => handleMarkRead(n.id, n.link_url)}
                          className={cn(
                            "w-full px-4 py-3 text-left transition-colors hover:bg-slate-50",
                            !n.is_read && "bg-navy-50/40"
                          )}
                        >
                          <div className="flex items-center justify-between gap-2">
                            <span className="text-xs font-semibold text-navy-900">{n.title}</span>
                            {!n.is_read && <span className="h-2 w-2 rounded-full bg-navy-600" />}
                          </div>
                          <p className="mt-1 text-xs text-slate-600">{n.message}</p>
                        </button>
                      ))
                    )}
                  </div>
                </div>
              )}
            </div>

            {/* User Profile */}
            <div className="hidden items-center gap-2.5 rounded-lg border border-slate-200 bg-slate-50 px-3 py-1.5 md:flex">
              <div className="flex h-7 w-7 items-center justify-center rounded-full bg-navy-800 text-xs font-bold text-white">
                {user.full_name.slice(0, 1).toUpperCase()}
              </div>
              <div className="leading-tight">
                <div className="text-xs font-semibold text-navy-900">{user.full_name}</div>
                <div className="text-[10px] font-medium uppercase tracking-wide text-navy-600">
                  {user.role}
                </div>
              </div>
            </div>

            <button
              onClick={logout}
              title="Sign out"
              aria-label="Logout"
              className="inline-flex h-9 items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 text-xs font-medium text-slate-700 hover:bg-red-50 hover:text-red-700 hover:border-red-200 transition-colors"
            >
              <LogOut className="h-3.5 w-3.5" />
              <span className="hidden sm:inline">Logout</span>
            </button>
          </div>
        </header>

        <main className="flex-1 p-4 sm:p-6 lg:p-8">{children}</main>
      </div>
    </div>
  );
}
