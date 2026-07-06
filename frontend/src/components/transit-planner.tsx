"use client";

import { useState, type FormEvent } from "react";
import { motion } from "framer-motion";
import { Bus } from "lucide-react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input, Label } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import { api } from "@/lib/api";
import type { Transit } from "@/lib/types";

/** City-to-stadium journey planner backed by the Google Maps Directions API. */
export function TransitPlanner() {
  const [origin, setOrigin] = useState("");
  const [transit, setTransit] = useState<Transit | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function plan(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError(null);
    try {
      setTransit(await api.transit(origin));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Transit planning failed");
    } finally {
      setBusy(false);
    }
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle>
          <span className="flex items-center gap-2">
            <Bus className="h-4 w-4" aria-hidden="true" /> Getting to the Stadium
          </span>
        </CardTitle>
      </CardHeader>
      <CardContent>
        <form onSubmit={plan} className="flex gap-2">
          <div className="flex-1">
            <Label htmlFor="transit-origin">Your starting point</Label>
            <Input
              id="transit-origin"
              required
              minLength={3}
              maxLength={255}
              value={origin}
              onChange={(e) => setOrigin(e.target.value)}
              placeholder="e.g. Zócalo, Mexico City"
              aria-describedby={error ? "transit-error" : undefined}
            />
          </div>
          <Button type="submit" className="self-end" disabled={busy || origin.length < 3}>
            {busy ? "Planning…" : "Plan"}
          </Button>
        </form>
        {error && (
          <p id="transit-error" role="alert" className="mt-2 rounded-lg bg-danger/10 px-3 py-2 text-xs text-danger">
            {error}
          </p>
        )}
        {transit && (
          <motion.div
            initial={{ opacity: 0, y: 8 }}
            animate={{ opacity: 1, y: 0 }}
            className="mt-4"
            aria-live="polite"
          >
            <div className="mb-2 flex items-center justify-between">
              <Badge className="bg-pitch/15 text-pitch">~{transit.total_duration_min} min journey</Badge>
              <span className="text-[10px] uppercase tracking-wide text-slate-500">
                {transit.source === "google_maps" ? "Google Maps live" : "Matchday transit guide"}
              </span>
            </div>
            <ol className="space-y-2">
              {transit.steps.map((step, index) => (
                <li key={index} className="flex gap-3 text-sm">
                  <span className="flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-brand-soft font-mono text-[10px] text-brand">
                    {index + 1}
                  </span>
                  <span className="text-slate-300">
                    {step.instruction}
                    <span className="ml-1 text-xs text-slate-500">({step.duration_min} min)</span>
                  </span>
                </li>
              ))}
            </ol>
          </motion.div>
        )}
      </CardContent>
    </Card>
  );
}
