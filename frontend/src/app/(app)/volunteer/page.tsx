"use client";

import { useState, type FormEvent } from "react";
import { motion } from "framer-motion";
import { ClipboardList, Languages, Megaphone } from "lucide-react";
import { PageHeader } from "@/components/page-header";
import { ChatPanel } from "@/components/chat-panel";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input, Label, Select, Textarea } from "@/components/ui/input";
import { api } from "@/lib/api";

interface ActionPlan {
  steps: string[];
  escalate_to: string | null;
  talking_points: string[];
}

export default function VolunteerPage() {
  const [situation, setSituation] = useState("");
  const [zone, setZone] = useState("");
  const [plan, setPlan] = useState<ActionPlan | null>(null);
  const [planBusy, setPlanBusy] = useState(false);

  const [translateText, setTranslateText] = useState("");
  const [targetLang, setTargetLang] = useState("es");
  const [translated, setTranslated] = useState<string | null>(null);
  const [translateBusy, setTranslateBusy] = useState(false);

  async function generatePlan(event: FormEvent) {
    event.preventDefault();
    setPlanBusy(true);
    try {
      setPlan(await api.actionPlan(situation, zone || undefined));
    } finally {
      setPlanBusy(false);
    }
  }

  async function translate(event: FormEvent) {
    event.preventDefault();
    setTranslateBusy(true);
    try {
      const result = await api.translate(translateText, targetLang);
      setTranslated(result.translated);
    } finally {
      setTranslateBusy(false);
    }
  }

  return (
    <div>
      <PageHeader
        title="Volunteer AI Copilot"
        subtitle="Incident guidance, action plans and instant translation for on-the-ground teams"
      />

      <div className="grid gap-6 xl:grid-cols-2">
        <ChatPanel
          title="Your operational copilot"
          placeholder="Describe the situation you're facing…"
          initialSuggestions={[
            "Lost child protocol",
            "Fan needs medical help",
            "Crowd building at Gate B",
            "How do I report a hazard?",
          ]}
          send={(message, history) => api.volunteerChat(message, history)}
        />

        <div className="space-y-6">
          <Card>
            <CardHeader>
              <CardTitle>
                <span className="flex items-center gap-2">
                  <ClipboardList className="h-4 w-4" aria-hidden="true" /> AI Action Plan
                </span>
              </CardTitle>
            </CardHeader>
            <CardContent>
              <form onSubmit={generatePlan} className="space-y-3">
                <div>
                  <Label htmlFor="situation">Situation</Label>
                  <Textarea
                    id="situation"
                    required
                    minLength={4}
                    rows={2}
                    value={situation}
                    onChange={(e) => setSituation(e.target.value)}
                    placeholder="e.g. Two fans arguing loudly near the North Food Court"
                  />
                </div>
                <div>
                  <Label htmlFor="plan-zone">Zone code (optional)</Label>
                  <Input
                    id="plan-zone"
                    value={zone}
                    onChange={(e) => setZone(e.target.value.toUpperCase())}
                    placeholder="e.g. F1"
                    maxLength={16}
                  />
                </div>
                <Button type="submit" disabled={planBusy || situation.length < 4}>
                  {planBusy ? "Generating…" : "Generate action plan"}
                </Button>
              </form>

              {plan && (
                <motion.div initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} className="mt-4 space-y-3">
                  <ol className="space-y-1.5">
                    {plan.steps.map((step, index) => (
                      <li key={index} className="flex gap-2 text-sm text-slate-300">
                        <span className="flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-brand-soft font-mono text-[10px] text-brand">
                          {index + 1}
                        </span>
                        {step}
                      </li>
                    ))}
                  </ol>
                  {plan.escalate_to && (
                    <p className="rounded-lg border border-caution/40 bg-caution/10 p-2.5 text-xs text-caution">
                      Escalate to: {plan.escalate_to}
                    </p>
                  )}
                  {plan.talking_points.length > 0 && (
                    <div className="rounded-lg border border-surface-border p-3">
                      <p className="mb-1 flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wide text-slate-400">
                        <Megaphone className="h-3.5 w-3.5" aria-hidden="true" /> Say to fans
                      </p>
                      {plan.talking_points.map((point, index) => (
                        <p key={index} className="text-sm italic text-slate-300">
                          “{point}”
                        </p>
                      ))}
                    </div>
                  )}
                </motion.div>
              )}
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle>
                <span className="flex items-center gap-2">
                  <Languages className="h-4 w-4" aria-hidden="true" /> Instant Translation
                </span>
              </CardTitle>
            </CardHeader>
            <CardContent>
              <form onSubmit={translate} className="space-y-3">
                <div>
                  <Label htmlFor="translate-text">Message</Label>
                  <Textarea
                    id="translate-text"
                    required
                    rows={2}
                    value={translateText}
                    onChange={(e) => setTranslateText(e.target.value)}
                    placeholder="e.g. Please move calmly toward Gate C"
                  />
                </div>
                <div className="flex items-end gap-3">
                  <div className="flex-1">
                    <Label htmlFor="target-lang">Translate to</Label>
                    <Select id="target-lang" value={targetLang} onChange={(e) => setTargetLang(e.target.value)}>
                      <option value="es">Spanish</option>
                      <option value="fr">French</option>
                      <option value="pt">Portuguese</option>
                      <option value="ar">Arabic</option>
                      <option value="de">German</option>
                      <option value="ja">Japanese</option>
                      <option value="hi">Hindi</option>
                      <option value="en">English</option>
                    </Select>
                  </div>
                  <Button type="submit" disabled={translateBusy || !translateText.trim()}>
                    {translateBusy ? "Translating…" : "Translate"}
                  </Button>
                </div>
              </form>
              {translated && (
                <p
                  className="mt-3 rounded-lg border border-brand/30 bg-brand-soft p-3 text-sm text-slate-200"
                  aria-live="polite"
                >
                  {translated}
                </p>
              )}
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  );
}
