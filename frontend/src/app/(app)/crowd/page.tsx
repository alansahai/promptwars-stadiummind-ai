"use client";

import { useCallback, useState } from "react";
import { motion } from "framer-motion";
import { TrendingDown, TrendingUp, Minus } from "lucide-react";
import { PageHeader } from "@/components/page-header";
import { StadiumMap } from "@/components/stadium-map";
import { MapLegend } from "@/components/map-legend";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Skeleton } from "@/components/ui/skeleton";
import { ErrorBoundary } from "@/components/ui/error-boundary";
import { usePolling } from "@/hooks/usePolling";
import { api } from "@/lib/api";
import { congestionBadge, congestionColor, formatNumber } from "@/lib/utils";
import type { ZoneForecast } from "@/lib/types";

const TREND_ICONS = { rising: TrendingUp, falling: TrendingDown, stable: Minus };

export default function CrowdPage() {
  const { data: heatmap } = usePolling(() => api.heatmap(), 8000);
  const { data: queues } = usePolling(() => api.queues(), 15000);
  const [forecast, setForecast] = useState<ZoneForecast | null>(null);
  const [forecastLoading, setForecastLoading] = useState(false);
  const [selected, setSelected] = useState<string | null>(null);

  const loadForecast = useCallback(async (code: string) => {
    setSelected(code);
    setForecastLoading(true);
    try {
      setForecast(await api.forecast(code));
    } catch {
      setForecast(null);
    } finally {
      setForecastLoading(false);
    }
  }, []);

  return (
    <div>
      <PageHeader
        title="Crowd Intelligence"
        subtitle="AI congestion prediction, live heatmap and queue analytics — click a zone for its forecast"
      />

      <div className="grid gap-6 xl:grid-cols-3">
        <Card className="xl:col-span-2">
          <CardHeader>
            <CardTitle>Live Density Heatmap</CardTitle>
            <MapLegend />
          </CardHeader>
          <CardContent>
            <ErrorBoundary fallbackTitle="Heatmap failed to render">
              {heatmap ? (
                <StadiumMap zones={heatmap.zones} selected={selected} onSelect={loadForecast} />
              ) : (
                <Skeleton className="aspect-square w-full" />
              )}
            </ErrorBoundary>
          </CardContent>
        </Card>

        <div className="space-y-6">
          <Card>
            <CardHeader>
              <CardTitle>AI Congestion Forecast</CardTitle>
              {forecast && <Badge className="bg-brand-soft text-brand">{forecast.zone_code}</Badge>}
            </CardHeader>
            <CardContent>
              {forecastLoading ? (
                <Skeleton className="h-48" />
              ) : forecast ? (
                <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }}>
                  <p className="text-sm font-semibold">{forecast.zone_name}</p>
                  <p className="text-xs text-slate-500">
                    Current: {Math.round(forecast.current_density * 100)}% of capacity
                  </p>
                  <div className="mt-4 flex items-end gap-2" role="img" aria-label="Density forecast chart">
                    {forecast.forecast.map((point) => (
                      <div key={point.minutes_ahead} className="flex flex-1 flex-col items-center gap-1">
                        <div className="flex h-24 w-full items-end rounded bg-surface">
                          <motion.div
                            initial={{ height: 0 }}
                            animate={{ height: `${point.predicted_density * 100}%` }}
                            transition={{ duration: 0.5 }}
                            className="w-full rounded"
                            style={{ backgroundColor: congestionColor[point.congestion] }}
                          />
                        </div>
                        <span className="text-[10px] text-slate-500">+{point.minutes_ahead}m</span>
                      </div>
                    ))}
                  </div>
                  {forecast.explanation && (
                    <p className="mt-4 rounded-lg border border-brand/30 bg-brand-soft p-3 text-xs leading-relaxed text-slate-300">
                      <span className="font-semibold text-brand">Gemini analysis: </span>
                      {forecast.explanation}
                    </p>
                  )}
                </motion.div>
              ) : (
                <p className="py-10 text-center text-sm text-slate-500">
                  Select a zone on the map to generate an explainable AI forecast.
                </p>
              )}
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle>Queue Wait Times</CardTitle>
            </CardHeader>
            <CardContent>
              {queues ? (
                <ul className="space-y-2.5">
                  {queues.slice(0, 6).map((queue) => {
                    const Trend = TREND_ICONS.stable;
                    return (
                      <li key={queue.zone_code} className="flex items-center justify-between gap-3">
                        <div className="min-w-0">
                          <p className="truncate text-sm">{queue.zone_name}</p>
                          <p className="text-xs text-slate-500">
                            {formatNumber(queue.queue_length)} in queue · {queue.service_rate_per_min}/min service
                          </p>
                        </div>
                        <Badge className={congestionBadge[queue.congestion]}>
                          <Trend className="h-3 w-3" aria-hidden="true" />
                          {Math.round(queue.estimated_wait_minutes)} min
                        </Badge>
                      </li>
                    );
                  })}
                </ul>
              ) : (
                <Skeleton className="h-40" />
              )}
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  );
}
