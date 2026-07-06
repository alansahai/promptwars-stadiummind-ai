"use client";

import { motion } from "framer-motion";
import { Activity, AlertTriangle, Flame, Timer, Users, Zap } from "lucide-react";
import { PageHeader } from "@/components/page-header";
import { StadiumMap } from "@/components/stadium-map";
import { MapLegend } from "@/components/map-legend";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Skeleton } from "@/components/ui/skeleton";
import { ErrorBoundary } from "@/components/ui/error-boundary";
import { useLiveFeed } from "@/hooks/useLiveFeed";
import { usePolling } from "@/hooks/usePolling";
import { api } from "@/lib/api";
import { cn, formatNumber, formatTime } from "@/lib/utils";

export default function DashboardPage() {
  const { snapshot, connected } = useLiveFeed();
  // REST fallback keeps the dashboard functional if the WebSocket is blocked.
  const { data: fallback } = usePolling(() => api.dashboard(), snapshot ? 0 : 15000);
  const kpis = snapshot?.kpis ?? fallback?.kpis;
  const alerts = snapshot?.alerts ?? fallback?.alerts ?? [];

  const stats = kpis
    ? [
        { icon: Users, label: "Occupancy", value: formatNumber(kpis.total_occupancy), detail: `${kpis.occupancy_pct}% of ${formatNumber(kpis.stadium_capacity)}` },
        { icon: Timer, label: "Avg queue wait", value: `${kpis.avg_queue_wait_minutes} min`, detail: "across all service points" },
        { icon: Flame, label: "Active incidents", value: String(kpis.active_incidents), detail: `${kpis.critical_zones} critical zones` },
        { icon: Activity, label: "Gate throughput", value: `${kpis.gate_throughput_per_min}/min`, detail: "all gates combined" },
        { icon: Zap, label: "Energy usage", value: `${formatNumber(Math.round(kpis.energy_usage_kwh))} kWh`, detail: "live draw estimate" },
      ]
    : [];

  return (
    <div>
      <PageHeader
        title="Operations Dashboard"
        subtitle="Live command-center view of the entire venue"
        actions={
          <Badge className={cn(connected ? "bg-pitch/15 text-pitch" : "bg-caution/15 text-caution")}>
            <span className={cn("h-1.5 w-1.5 rounded-full", connected ? "bg-pitch animate-pulseSoft" : "bg-caution")} aria-hidden="true" />
            {connected ? "Live telemetry" : "Polling fallback"}
          </Badge>
        }
      />

      <section aria-label="Key performance indicators" className="mb-6 grid grid-cols-2 gap-4 lg:grid-cols-5">
        {kpis
          ? stats.map(({ icon: Icon, label, value, detail }, index) => (
              <motion.div
                key={label}
                initial={{ opacity: 0, y: 12 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: index * 0.06 }}
              >
                <Card className="h-full">
                  <CardContent className="pt-5">
                    <div className="flex items-center gap-2 text-slate-400">
                      <Icon className="h-4 w-4" aria-hidden="true" />
                      <span className="text-xs font-medium uppercase tracking-wider">{label}</span>
                    </div>
                    <p className="mt-2 font-mono text-2xl font-bold">{value}</p>
                    <p className="mt-0.5 text-xs text-slate-500">{detail}</p>
                  </CardContent>
                </Card>
              </motion.div>
            ))
          : Array.from({ length: 5 }).map((_, i) => <Skeleton key={i} className="h-28" />)}
      </section>

      <div className="grid gap-6 xl:grid-cols-3">
        <Card className="xl:col-span-2">
          <CardHeader>
            <CardTitle>Digital Twin — Live Density</CardTitle>
            <MapLegend />
          </CardHeader>
          <CardContent>
            <ErrorBoundary fallbackTitle="Map failed to render">
              {snapshot?.zones ? <StadiumMap zones={snapshot.zones} /> : <Skeleton className="aspect-square w-full" />}
            </ErrorBoundary>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Active Alerts</CardTitle>
            <Badge className="bg-surface-overlay text-slate-400">{alerts.length}</Badge>
          </CardHeader>
          <CardContent>
            {alerts.length === 0 ? (
              <p className="py-8 text-center text-sm text-slate-500">
                No zones above the high-density threshold.
              </p>
            ) : (
              <ul className="space-y-3" aria-live="polite">
                {alerts.map((alert) => (
                  <li
                    key={alert.id}
                    className="flex items-start gap-3 rounded-lg border border-surface-border bg-surface p-3"
                  >
                    <AlertTriangle
                      className={cn("mt-0.5 h-4 w-4 shrink-0", alert.severity === "critical" ? "text-danger" : "text-caution")}
                      aria-hidden="true"
                    />
                    <div className="min-w-0">
                      <p className="text-sm font-medium leading-snug">{alert.title}</p>
                      <p className="mt-0.5 text-xs text-slate-500">
                        Zone {alert.zone_code} · {formatTime(alert.created_at)} ·{" "}
                        <span className={alert.severity === "critical" ? "text-danger" : "text-caution"}>
                          {alert.severity}
                        </span>
                      </p>
                    </div>
                  </li>
                ))}
              </ul>
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
