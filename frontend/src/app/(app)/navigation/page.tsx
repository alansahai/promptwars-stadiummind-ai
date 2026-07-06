"use client";

import { useState, type FormEvent } from "react";
import { motion } from "framer-motion";
import { Accessibility, Bus, Footprints, Route as RouteIcon, Siren, Users } from "lucide-react";
import { PageHeader } from "@/components/page-header";
import { StadiumMap } from "@/components/stadium-map";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input, Label, Select } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import { Skeleton } from "@/components/ui/skeleton";
import { usePolling } from "@/hooks/usePolling";
import { useAuth } from "@/hooks/useAuth";
import { api } from "@/lib/api";
import { cn } from "@/lib/utils";
import type { Evacuation, Route, RouteProfile, Transit } from "@/lib/types";

const PROFILES: { value: RouteProfile; label: string; icon: typeof RouteIcon }[] = [
  { value: "fastest", label: "Fastest", icon: RouteIcon },
  { value: "least_crowded", label: "Least crowded", icon: Users },
  { value: "wheelchair", label: "Wheelchair", icon: Accessibility },
];

export default function NavigationPage() {
  const { user } = useAuth();
  const { data: heatmap } = usePolling(() => api.heatmap(), 10000);
  const [origin, setOrigin] = useState("GA");
  const [destination, setDestination] = useState("S3");
  const [profile, setProfile] = useState<RouteProfile>("fastest");
  const [route, setRoute] = useState<Route | null>(null);
  const [evacuation, setEvacuation] = useState<Evacuation | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [transitOrigin, setTransitOrigin] = useState("");
  const [transit, setTransit] = useState<Transit | null>(null);
  const [transitBusy, setTransitBusy] = useState(false);

  const zones = heatmap?.zones ?? [];
  const canEvacuate = user && user.role !== "fan";

  async function planRoute(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError(null);
    setEvacuation(null);
    try {
      setRoute(await api.route(origin, destination, profile));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Routing failed");
      setRoute(null);
    } finally {
      setBusy(false);
    }
  }

  async function planTransit(event: FormEvent) {
    event.preventDefault();
    setTransitBusy(true);
    try {
      setTransit(await api.transit(transitOrigin));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Transit planning failed");
    } finally {
      setTransitBusy(false);
    }
  }

  async function planEvacuation() {
    setBusy(true);
    setError(null);
    setRoute(null);
    try {
      setEvacuation(await api.evacuation(origin));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Evacuation planning failed");
    } finally {
      setBusy(false);
    }
  }

  const activeSteps = route?.steps ?? evacuation?.routes[0]?.steps;

  return (
    <div>
      <PageHeader
        title="Smart Indoor Navigation"
        subtitle="Crowd-aware routing with accessible and emergency profiles"
      />

      <div className="grid gap-6 xl:grid-cols-3">
        <div className="space-y-6">
          <Card>
            <CardHeader>
              <CardTitle>Plan a Route</CardTitle>
            </CardHeader>
            <CardContent>
              <form onSubmit={planRoute} className="space-y-4">
                <div>
                  <Label htmlFor="origin">From</Label>
                  <Select id="origin" value={origin} onChange={(e) => setOrigin(e.target.value)}>
                    {zones.map((zone) => (
                      <option key={zone.code} value={zone.code}>
                        {zone.code} — {zone.name}
                      </option>
                    ))}
                  </Select>
                </div>
                <div>
                  <Label htmlFor="destination">To</Label>
                  <Select id="destination" value={destination} onChange={(e) => setDestination(e.target.value)}>
                    {zones.map((zone) => (
                      <option key={zone.code} value={zone.code}>
                        {zone.code} — {zone.name}
                      </option>
                    ))}
                  </Select>
                </div>
                <fieldset>
                  <legend className="mb-1.5 text-xs font-medium uppercase tracking-wide text-slate-400">
                    Profile
                  </legend>
                  <div className="grid grid-cols-3 gap-2" role="radiogroup" aria-label="Routing profile">
                    {PROFILES.map(({ value, label, icon: Icon }) => (
                      <button
                        key={value}
                        type="button"
                        role="radio"
                        aria-checked={profile === value}
                        onClick={() => setProfile(value)}
                        className={cn(
                          "flex flex-col items-center gap-1 rounded-lg border p-2.5 text-xs transition-colors",
                          profile === value
                            ? "border-brand bg-brand-soft text-brand"
                            : "border-surface-border text-slate-400 hover:text-slate-200"
                        )}
                      >
                        <Icon className="h-4 w-4" aria-hidden="true" />
                        {label}
                      </button>
                    ))}
                  </div>
                </fieldset>
                <Button type="submit" className="w-full" disabled={busy || zones.length === 0}>
                  <Footprints className="h-4 w-4" aria-hidden="true" />
                  {busy ? "Computing…" : "Get directions"}
                </Button>
                {canEvacuate && (
                  <Button
                    type="button"
                    variant="danger"
                    className="w-full"
                    onClick={planEvacuation}
                    disabled={busy || zones.length === 0}
                  >
                    <Siren className="h-4 w-4" aria-hidden="true" />
                    Emergency evacuation from {origin}
                  </Button>
                )}
                {error && (
                  <p role="alert" className="rounded-lg bg-danger/10 px-3 py-2 text-xs text-danger">
                    {error}
                  </p>
                )}
              </form>
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle>
                <span className="flex items-center gap-2">
                  <Bus className="h-4 w-4" aria-hidden="true" /> Getting to the Stadium
                </span>
              </CardTitle>
            </CardHeader>
            <CardContent>
              <form onSubmit={planTransit} className="flex gap-2">
                <div className="flex-1">
                  <Label htmlFor="transit-origin">Your starting point</Label>
                  <Input
                    id="transit-origin"
                    required
                    minLength={3}
                    maxLength={255}
                    value={transitOrigin}
                    onChange={(e) => setTransitOrigin(e.target.value)}
                    placeholder="e.g. Zócalo, Mexico City"
                  />
                </div>
                <Button type="submit" className="self-end" disabled={transitBusy || transitOrigin.length < 3}>
                  {transitBusy ? "Planning…" : "Plan"}
                </Button>
              </form>
              {transit && (
                <motion.div initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} className="mt-4">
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

          {route && (
            <motion.div initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }}>
              <Card>
                <CardHeader>
                  <CardTitle>Directions</CardTitle>
                  <div className="flex gap-2">
                    <Badge className="bg-brand-soft text-brand">{route.total_distance_m} m</Badge>
                    <Badge className="bg-pitch/15 text-pitch">{route.estimated_minutes} min</Badge>
                  </div>
                </CardHeader>
                <CardContent>
                  {route.advisory && (
                    <p className="mb-3 rounded-lg border border-caution/40 bg-caution/10 p-3 text-xs text-caution">
                      {route.advisory}
                    </p>
                  )}
                  <ol className="space-y-2">
                    {route.steps.map((step, index) => (
                      <li key={`${step.zone_code}-${index}`} className="flex gap-3 text-sm">
                        <span className="flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-brand-soft font-mono text-[10px] text-brand">
                          {index + 1}
                        </span>
                        <span className="text-slate-300">
                          {step.instruction}
                          <span className="ml-1 text-xs text-slate-500">
                            (L{step.level}, {Math.round(step.density * 100)}% busy)
                          </span>
                        </span>
                      </li>
                    ))}
                  </ol>
                </CardContent>
              </Card>
            </motion.div>
          )}

          {evacuation && (
            <motion.div initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }}>
              <Card className="border-danger/40">
                <CardHeader>
                  <CardTitle className="text-danger">Evacuation Plan</CardTitle>
                </CardHeader>
                <CardContent>
                  <p className="mb-3 rounded-lg bg-danger/10 p-3 text-xs leading-relaxed text-slate-200">
                    {evacuation.guidance}
                  </p>
                  <ul className="space-y-2">
                    {evacuation.routes.map((exit, index) => (
                      <li key={index} className="flex items-center justify-between rounded-lg border border-surface-border p-3 text-sm">
                        <span>
                          Exit via <strong>{exit.steps[exit.steps.length - 1]?.zone_name}</strong>
                        </span>
                        <Badge className="bg-danger/15 text-danger">{exit.estimated_minutes} min</Badge>
                      </li>
                    ))}
                  </ul>
                </CardContent>
              </Card>
            </motion.div>
          )}
        </div>

        <Card className="xl:col-span-2">
          <CardHeader>
            <CardTitle>Route Overlay</CardTitle>
            {route && <Badge className="bg-surface-overlay text-slate-400">{route.profile.replace("_", " ")}</Badge>}
          </CardHeader>
          <CardContent>
            {heatmap ? (
              <StadiumMap zones={zones} route={activeSteps} selected={origin} />
            ) : (
              <Skeleton className="aspect-square w-full" />
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
