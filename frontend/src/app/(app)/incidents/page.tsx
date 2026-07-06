"use client";

import { useState, type FormEvent } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { CheckCircle2, ChevronRight, Clock, Plus, Siren } from "lucide-react";
import { PageHeader } from "@/components/page-header";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input, Label, Select, Textarea } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import { Skeleton } from "@/components/ui/skeleton";
import { usePolling } from "@/hooks/usePolling";
import { useAuth } from "@/hooks/useAuth";
import { api } from "@/lib/api";
import { cn, formatTime } from "@/lib/utils";
import type { Incident, IncidentSeverity, IncidentType } from "@/lib/types";

const SEVERITY_STYLES: Record<string, string> = {
  low: "bg-pitch/15 text-pitch",
  medium: "bg-caution/15 text-caution",
  high: "bg-orange-500/15 text-orange-400",
  critical: "bg-danger/15 text-danger",
};

const STATUS_STYLES: Record<string, string> = {
  reported: "bg-danger/15 text-danger",
  dispatched: "bg-caution/15 text-caution",
  in_progress: "bg-brand-soft text-brand",
  resolved: "bg-pitch/15 text-pitch",
};

const NEXT_STATUS: Record<string, string> = {
  reported: "dispatched",
  dispatched: "in_progress",
  in_progress: "resolved",
};

const TYPES: IncidentType[] = ["fire", "medical", "security", "lost_child", "crowd_surge", "infrastructure"];
const SEVERITIES: IncidentSeverity[] = ["low", "medium", "high", "critical"];

export default function IncidentsPage() {
  const { user } = useAuth();
  const { data, refresh, loading } = usePolling(() => api.incidents(1), 12000);
  const [selected, setSelected] = useState<Incident | null>(null);
  const [showForm, setShowForm] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [form, setForm] = useState({
    incident_type: "medical" as IncidentType,
    severity: "medium" as IncidentSeverity,
    title: "",
    description: "",
    zone_code: "C1",
  });

  const canCommand = user && ["commander", "admin"].includes(user.role);

  async function submit(event: FormEvent) {
    event.preventDefault();
    setSubmitting(true);
    try {
      const incident = await api.createIncident(form);
      setSelected(incident);
      setShowForm(false);
      setForm((f) => ({ ...f, title: "", description: "" }));
      await refresh();
    } finally {
      setSubmitting(false);
    }
  }

  async function advance(incident: Incident) {
    const next = NEXT_STATUS[incident.status];
    if (!next) return;
    const updated = await api.updateIncidentStatus(incident.id, next, `Advanced from command center`);
    setSelected(updated);
    await refresh();
  }

  return (
    <div>
      <PageHeader
        title="Emergency Command Center"
        subtitle="AI-generated response plans, dispatch recommendations and decision timelines"
        actions={
          <Button onClick={() => setShowForm((v) => !v)}>
            <Plus className="h-4 w-4" aria-hidden="true" /> Report incident
          </Button>
        }
      />

      <AnimatePresence>
        {showForm && (
          <motion.div
            initial={{ opacity: 0, height: 0 }}
            animate={{ opacity: 1, height: "auto" }}
            exit={{ opacity: 0, height: 0 }}
            className="overflow-hidden"
          >
            <Card className="mb-6">
              <CardContent className="pt-5">
                <form onSubmit={submit} className="grid gap-4 md:grid-cols-2">
                  <div>
                    <Label htmlFor="type">Type</Label>
                    <Select
                      id="type"
                      value={form.incident_type}
                      onChange={(e) => setForm({ ...form, incident_type: e.target.value as IncidentType })}
                    >
                      {TYPES.map((t) => (
                        <option key={t} value={t}>
                          {t.replace("_", " ")}
                        </option>
                      ))}
                    </Select>
                  </div>
                  <div>
                    <Label htmlFor="severity">Severity</Label>
                    <Select
                      id="severity"
                      value={form.severity}
                      onChange={(e) => setForm({ ...form, severity: e.target.value as IncidentSeverity })}
                    >
                      {SEVERITIES.map((s) => (
                        <option key={s} value={s}>
                          {s}
                        </option>
                      ))}
                    </Select>
                  </div>
                  <div>
                    <Label htmlFor="title">Title</Label>
                    <Input
                      id="title"
                      required
                      minLength={4}
                      value={form.title}
                      onChange={(e) => setForm({ ...form, title: e.target.value })}
                      placeholder="Short factual headline"
                    />
                  </div>
                  <div>
                    <Label htmlFor="zone">Zone code</Label>
                    <Input
                      id="zone"
                      required
                      value={form.zone_code}
                      onChange={(e) => setForm({ ...form, zone_code: e.target.value.toUpperCase() })}
                      placeholder="e.g. C1"
                    />
                  </div>
                  <div className="md:col-span-2">
                    <Label htmlFor="description">Description</Label>
                    <Textarea
                      id="description"
                      required
                      minLength={4}
                      rows={3}
                      value={form.description}
                      onChange={(e) => setForm({ ...form, description: e.target.value })}
                      placeholder="What is happening, who is affected, exact location details"
                    />
                  </div>
                  <div className="md:col-span-2">
                    <Button type="submit" disabled={submitting}>
                      <Siren className="h-4 w-4" aria-hidden="true" />
                      {submitting ? "Generating AI response plan…" : "Submit & generate AI plan"}
                    </Button>
                  </div>
                </form>
              </CardContent>
            </Card>
          </motion.div>
        )}
      </AnimatePresence>

      <div className="grid gap-6 xl:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle>Incident Log</CardTitle>
            <Badge className="bg-surface-overlay text-slate-400">{data?.total ?? 0} total</Badge>
          </CardHeader>
          <CardContent>
            {loading && !data ? (
              <Skeleton className="h-64" />
            ) : data && data.items.length > 0 ? (
              <ul className="space-y-2">
                {data.items.map((incident) => (
                  <li key={incident.id}>
                    <button
                      onClick={() => setSelected(incident)}
                      className={cn(
                        "flex w-full items-center gap-3 rounded-lg border p-3 text-left transition-colors",
                        selected?.id === incident.id
                          ? "border-brand bg-brand-soft"
                          : "border-surface-border hover:bg-surface-overlay"
                      )}
                    >
                      <div className="min-w-0 flex-1">
                        <p className="truncate text-sm font-medium">{incident.title}</p>
                        <p className="text-xs text-slate-500">
                          {incident.incident_type.replace("_", " ")} · Zone {incident.zone_code} ·{" "}
                          {formatTime(incident.created_at)}
                        </p>
                      </div>
                      <Badge className={SEVERITY_STYLES[incident.severity]}>{incident.severity}</Badge>
                      <Badge className={STATUS_STYLES[incident.status]}>
                        {incident.status.replace("_", " ")}
                      </Badge>
                      <ChevronRight className="h-4 w-4 shrink-0 text-slate-500" aria-hidden="true" />
                    </button>
                  </li>
                ))}
              </ul>
            ) : (
              <p className="py-10 text-center text-sm text-slate-500">
                No incidents logged. The venue is quiet.
              </p>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>AI Response Plan</CardTitle>
            {selected && canCommand && NEXT_STATUS[selected.status] && (
              <Button size="sm" variant="secondary" onClick={() => void advance(selected)}>
                Mark {NEXT_STATUS[selected.status].replace("_", " ")}
              </Button>
            )}
          </CardHeader>
          <CardContent>
            {selected ? (
              <motion.div key={selected.id} initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="space-y-5">
                <div>
                  <p className="text-sm font-semibold">{selected.title}</p>
                  <p className="mt-1 text-xs leading-relaxed text-slate-400">{selected.description}</p>
                </div>

                <section aria-label="Risk analysis">
                  <h3 className="mb-1.5 text-xs font-semibold uppercase tracking-wider text-danger">
                    Risk analysis
                  </h3>
                  <p className="rounded-lg border border-danger/30 bg-danger/5 p-3 text-xs leading-relaxed text-slate-300">
                    {selected.ai_plan.risk_analysis}
                  </p>
                </section>

                <section aria-label="Response checklist">
                  <h3 className="mb-1.5 text-xs font-semibold uppercase tracking-wider text-slate-400">
                    Checklist · est. {selected.ai_plan.estimated_resolution_minutes} min to resolve
                  </h3>
                  <ol className="space-y-1.5">
                    {selected.ai_plan.checklist.map((item, index) => (
                      <li key={index} className="flex gap-2 text-sm text-slate-300">
                        <CheckCircle2 className="mt-0.5 h-3.5 w-3.5 shrink-0 text-brand" aria-hidden="true" />
                        {item}
                      </li>
                    ))}
                  </ol>
                </section>

                <section aria-label="Dispatch recommendations">
                  <h3 className="mb-1.5 text-xs font-semibold uppercase tracking-wider text-slate-400">
                    Dispatch
                  </h3>
                  <ul className="space-y-2">
                    {selected.ai_plan.dispatch.map((d, index) => (
                      <li key={index} className="rounded-lg border border-surface-border p-2.5 text-xs">
                        <span className="font-semibold text-slate-200">
                          {d.count}× {d.unit}
                        </span>{" "}
                        → stage at {d.staging_zone}
                        <p className="mt-0.5 text-slate-500">{d.rationale}</p>
                      </li>
                    ))}
                  </ul>
                </section>

                <section aria-label="Decision timeline">
                  <h3 className="mb-1.5 text-xs font-semibold uppercase tracking-wider text-slate-400">
                    Decision timeline
                  </h3>
                  <ol className="relative ml-2 space-y-3 border-l border-surface-border pl-4">
                    {selected.timeline.map((event, index) => (
                      <li key={index} className="text-xs">
                        <span className="absolute -left-[5px] mt-0.5 h-2.5 w-2.5 rounded-full bg-brand" aria-hidden="true" />
                        <p className="text-slate-300">{event.event}</p>
                        <p className="mt-0.5 flex items-center gap-1 text-slate-500">
                          <Clock className="h-3 w-3" aria-hidden="true" />
                          {formatTime(event.at)} · {event.actor}
                        </p>
                      </li>
                    ))}
                  </ol>
                </section>
              </motion.div>
            ) : (
              <p className="py-10 text-center text-sm text-slate-500">
                Select an incident to view its AI-generated response plan.
              </p>
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
