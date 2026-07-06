"use client";

import { motion } from "framer-motion";
import { CheckCircle2, Clock } from "lucide-react";
import { formatTime } from "@/lib/utils";
import type { Incident } from "@/lib/types";

/** Read-only view of an incident's AI-generated response plan and decision timeline. */
export function IncidentPlan({ incident }: { incident: Incident }) {
  return (
    <motion.div key={incident.id} initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="space-y-5">
      <div>
        <p className="text-sm font-semibold">{incident.title}</p>
        <p className="mt-1 text-xs leading-relaxed text-slate-400">{incident.description}</p>
      </div>

      <section aria-label="Risk analysis">
        <h3 className="mb-1.5 text-xs font-semibold uppercase tracking-wider text-danger">Risk analysis</h3>
        <p className="rounded-lg border border-danger/30 bg-danger/5 p-3 text-xs leading-relaxed text-slate-300">
          {incident.ai_plan.risk_analysis}
        </p>
      </section>

      <section aria-label="Response checklist">
        <h3 className="mb-1.5 text-xs font-semibold uppercase tracking-wider text-slate-400">
          Checklist · est. {incident.ai_plan.estimated_resolution_minutes} min to resolve
        </h3>
        <ol className="space-y-1.5">
          {incident.ai_plan.checklist.map((item, index) => (
            <li key={index} className="flex gap-2 text-sm text-slate-300">
              <CheckCircle2 className="mt-0.5 h-3.5 w-3.5 shrink-0 text-brand" aria-hidden="true" />
              {item}
            </li>
          ))}
        </ol>
      </section>

      <section aria-label="Dispatch recommendations">
        <h3 className="mb-1.5 text-xs font-semibold uppercase tracking-wider text-slate-400">Dispatch</h3>
        <ul className="space-y-2">
          {incident.ai_plan.dispatch.map((dispatch, index) => (
            <li key={index} className="rounded-lg border border-surface-border p-2.5 text-xs">
              <span className="font-semibold text-slate-200">
                {dispatch.count}× {dispatch.unit}
              </span>{" "}
              → stage at {dispatch.staging_zone}
              <p className="mt-0.5 text-slate-500">{dispatch.rationale}</p>
            </li>
          ))}
        </ul>
      </section>

      <section aria-label="Decision timeline">
        <h3 className="mb-1.5 text-xs font-semibold uppercase tracking-wider text-slate-400">
          Decision timeline
        </h3>
        <ol className="relative ml-2 space-y-3 border-l border-surface-border pl-4">
          {incident.timeline.map((event, index) => (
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
  );
}
