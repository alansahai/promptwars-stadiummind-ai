"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  Activity,
  Bot,
  Contrast,
  Flame,
  HeartHandshake,
  LogOut,
  Map,
  Radar,
  Sparkles,
} from "lucide-react";
import { useAuth } from "@/hooks/useAuth";
import { cn } from "@/lib/utils";
import type { Role } from "@/lib/types";

const NAV_ITEMS: { href: string; label: string; icon: typeof Activity; minRole: Role[] }[] = [
  { href: "/dashboard", label: "Operations", icon: Activity, minRole: ["operator", "commander", "admin"] },
  { href: "/crowd", label: "Crowd Intelligence", icon: Radar, minRole: ["fan", "volunteer", "operator", "commander", "admin"] },
  { href: "/navigation", label: "Navigation", icon: Map, minRole: ["fan", "volunteer", "operator", "commander", "admin"] },
  { href: "/incidents", label: "Command Center", icon: Flame, minRole: ["volunteer", "operator", "commander", "admin"] },
  { href: "/assistant", label: "Fan Assistant", icon: Bot, minRole: ["fan", "volunteer", "operator", "commander", "admin"] },
  { href: "/volunteer", label: "Volunteer Copilot", icon: HeartHandshake, minRole: ["volunteer", "operator", "commander", "admin"] },
  { href: "/insights", label: "AI Insights", icon: Sparkles, minRole: ["operator", "commander", "admin"] },
];

export default function AppLayout({ children }: { children: React.ReactNode }) {
  const { user, loading, logout } = useAuth();
  const pathname = usePathname();

  if (loading || !user) {
    return (
      <div className="flex min-h-screen items-center justify-center" role="status" aria-label="Loading">
        <Radar className="h-8 w-8 animate-pulseSoft text-brand" aria-hidden="true" />
      </div>
    );
  }

  const visibleItems = NAV_ITEMS.filter((item) => item.minRole.includes(user.role));

  return (
    <div className="flex min-h-screen">
      <nav
        aria-label="Primary"
        className="fixed inset-y-0 left-0 z-40 flex w-60 flex-col border-r border-surface-border bg-surface-raised"
      >
        <div className="flex items-center gap-3 px-5 py-5">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-brand/15">
            <Radar className="h-5 w-5 text-brand" aria-hidden="true" />
          </div>
          <div>
            <p className="text-sm font-bold leading-tight">StadiumMind AI</p>
            <p className="text-[10px] uppercase tracking-widest text-slate-500">World Cup 2026</p>
          </div>
        </div>

        <ul className="flex-1 space-y-1 px-3 py-2">
          {visibleItems.map(({ href, label, icon: Icon }) => {
            const active = pathname.startsWith(href);
            return (
              <li key={href}>
                <Link
                  href={href}
                  aria-current={active ? "page" : undefined}
                  className={cn(
                    "flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition-colors",
                    active
                      ? "bg-brand/15 text-brand"
                      : "text-slate-400 hover:bg-surface-overlay hover:text-slate-200"
                  )}
                >
                  <Icon className="h-4 w-4 shrink-0" aria-hidden="true" />
                  {label}
                </Link>
              </li>
            );
          })}
        </ul>

        <div className="border-t border-surface-border p-4">
          <p className="truncate text-sm font-medium">{user.full_name}</p>
          <p className="text-xs capitalize text-slate-500">{user.role}</p>
          <div className="mt-3 flex gap-2">
            <button
              onClick={() => document.documentElement.classList.toggle("high-contrast")}
              className="flex h-8 flex-1 items-center justify-center gap-1.5 rounded-lg border border-surface-border text-xs text-slate-400 hover:text-slate-200"
              aria-label="Toggle high contrast mode"
            >
              <Contrast className="h-3.5 w-3.5" aria-hidden="true" /> Contrast
            </button>
            <button
              onClick={logout}
              className="flex h-8 flex-1 items-center justify-center gap-1.5 rounded-lg border border-surface-border text-xs text-slate-400 hover:text-danger"
            >
              <LogOut className="h-3.5 w-3.5" aria-hidden="true" /> Sign out
            </button>
          </div>
        </div>
      </nav>

      <main id="main" className="ml-60 min-h-screen flex-1 p-6 lg:p-8">
        {children}
      </main>
    </div>
  );
}
