"use client";

import { useState } from "react";
import { Languages } from "lucide-react";
import { PageHeader } from "@/components/page-header";
import { ChatPanel } from "@/components/chat-panel";
import { Select } from "@/components/ui/input";
import { api } from "@/lib/api";

const LANGUAGES = [
  { code: "en", label: "English" },
  { code: "es", label: "Español" },
  { code: "fr", label: "Français" },
  { code: "pt", label: "Português" },
  { code: "ar", label: "العربية" },
  { code: "de", label: "Deutsch" },
  { code: "ja", label: "日本語" },
  { code: "hi", label: "हिन्दी" },
];

export default function AssistantPage() {
  const [language, setLanguage] = useState("en");

  return (
    <div>
      <PageHeader
        title="Fan Assistant"
        subtitle="Multilingual concierge for schedules, food, directions, transport and accessibility"
        actions={
          <div className="flex items-center gap-2">
            <Languages className="h-4 w-4 text-slate-400" aria-hidden="true" />
            <Select
              aria-label="Response language"
              className="w-40"
              value={language}
              onChange={(e) => setLanguage(e.target.value)}
            >
              {LANGUAGES.map((lang) => (
                <option key={lang.code} value={lang.code}>
                  {lang.label}
                </option>
              ))}
            </Select>
          </div>
        }
      />

      <ChatPanel
        title="Ask me anything about your matchday"
        placeholder="e.g. Where is the shortest food queue right now?"
        initialSuggestions={[
          "When is the next match?",
          "Shortest food queue?",
          "How do I get home after the game?",
          "Wheelchair accessible facilities",
        ]}
        send={(message, history) => api.fanChat(message, history, language)}
      />
    </div>
  );
}
