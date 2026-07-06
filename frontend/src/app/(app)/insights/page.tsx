"use client";

import { motion } from "framer-motion";
import { AlertOctagon, Lightbulb, ListChecks, RefreshCw, Sparkles } from "lucide-react";
import { PageHeader } from "@/components/page-header";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { usePolling } from "@/hooks/usePolling";
import { api } from "@/lib/api";
import { formatTime } from "@/lib/utils";

export default function InsightsPage() {
  const { data, loading, refresh } = usePolling(() => api.insights(), 60000);

  return (
    <div>
      <PageHeader
        title="AI Insights"
        subtitle="Gemini-generated executive summaries, risks and recommended actions"
        actions={
          <Button variant="secondary" onClick={() => void refresh()} disabled={loading}>
            <RefreshCw className="h-4 w-4" aria-hidden="true" /> Regenerate
          </Button>
        }
      />

      {!data ? (
        <div className="grid gap-6 lg:grid-cols-3">
          <Skeleton className="h-48 lg:col-span-3" />
          <Skeleton className="h-64" />
          <Skeleton className="h-64" />
          <Skeleton className="h-64" />
        </div>
      ) : (
        <div className="grid gap-6 lg:grid-cols-3">
          <motion.div initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }} className="lg:col-span-3">
            <Card className="border-brand/30 bg-gradient-to-br from-brand-soft to-transparent">
              <CardHeader>
                <CardTitle>
                  <span className="flex items-center gap-2 text-brand">
                    <Sparkles className="h-4 w-4" aria-hidden="true" /> Executive Summary
                  </span>
                </CardTitle>
                <span className="text-xs text-slate-500">Generated {formatTime(data.generated_at)}</span>
              </CardHeader>
              <CardContent>
                <p className="text-base leading-relaxed text-slate-200">{data.executive_summary}</p>
              </CardContent>
            </Card>
          </motion.div>

          {[
            { title: "Current Risks", icon: AlertOctagon, items: data.current_risks, accent: "text-danger" },
            { title: "Recommended Actions", icon: ListChecks, items: data.recommended_actions, accent: "text-pitch" },
            { title: "Operational Insights", icon: Lightbulb, items: data.operational_insights, accent: "text-caution" },
          ].map(({ title, icon: Icon, items, accent }, cardIndex) => (
            <motion.div
              key={title}
              initial={{ opacity: 0, y: 12 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.1 + cardIndex * 0.08 }}
            >
              <Card className="h-full">
                <CardHeader>
                  <CardTitle>
                    <span className={`flex items-center gap-2 ${accent}`}>
                      <Icon className="h-4 w-4" aria-hidden="true" /> {title}
                    </span>
                  </CardTitle>
                </CardHeader>
                <CardContent>
                  <ul className="space-y-2.5">
                    {items.map((item, index) => (
                      <li key={index} className="flex gap-2.5 text-sm leading-relaxed text-slate-300">
                        <span className={`mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-current ${accent}`} aria-hidden="true" />
                        {item}
                      </li>
                    ))}
                  </ul>
                </CardContent>
              </Card>
            </motion.div>
          ))}
        </div>
      )}
    </div>
  );
}
