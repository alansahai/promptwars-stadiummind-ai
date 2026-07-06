"use client";

import { useEffect, useRef, useState, type FormEvent } from "react";
import { motion } from "framer-motion";
import { Send, Sparkles } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { cn } from "@/lib/utils";
import type { ChatResponse } from "@/lib/types";

interface Message {
  role: "user" | "assistant";
  content: string;
  grounded_on?: string[];
}

interface ChatPanelProps {
  title: string;
  placeholder: string;
  initialSuggestions: string[];
  send: (message: string, history: { role: string; content: string }[]) => Promise<ChatResponse>;
}

/** Reusable conversational panel used by both the Fan Assistant and Volunteer Copilot. */
export function ChatPanel({ title, placeholder, initialSuggestions, send }: ChatPanelProps) {
  const [messages, setMessages] = useState<Message[]>([]);
  const [suggestions, setSuggestions] = useState(initialSuggestions);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const scrollRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight, behavior: "smooth" });
  }, [messages, busy]);

  async function submit(text: string) {
    if (!text.trim() || busy) return;
    setError(null);
    setBusy(true);
    setInput("");
    const history = messages.map((m) => ({ role: m.role, content: m.content }));
    setMessages((prev) => [...prev, { role: "user", content: text }]);
    try {
      const response = await send(text, history);
      setMessages((prev) => [
        ...prev,
        { role: "assistant", content: response.reply, grounded_on: response.grounded_on },
      ]);
      if (response.suggestions.length) setSuggestions(response.suggestions);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Message failed to send");
    } finally {
      setBusy(false);
    }
  }

  function handleSubmit(event: FormEvent) {
    event.preventDefault();
    void submit(input);
  }

  return (
    <div className="flex h-[calc(100vh-13rem)] flex-col rounded-xl border border-surface-border bg-surface-raised">
      <div
        ref={scrollRef}
        className="flex-1 space-y-4 overflow-y-auto p-5"
        role="log"
        aria-label={`${title} conversation`}
        aria-live="polite"
      >
        {messages.length === 0 && (
          <div className="flex h-full flex-col items-center justify-center text-center">
            <Sparkles className="mb-3 h-8 w-8 text-brand" aria-hidden="true" />
            <p className="text-sm font-medium text-slate-300">{title}</p>
            <p className="mt-1 max-w-sm text-xs text-slate-500">
              Grounded in live stadium telemetry — occupancy, queues and incidents update in real time.
            </p>
          </div>
        )}
        {messages.map((message, index) => (
          <motion.div
            key={index}
            initial={{ opacity: 0, y: 8 }}
            animate={{ opacity: 1, y: 0 }}
            className={cn("flex", message.role === "user" ? "justify-end" : "justify-start")}
          >
            <div
              className={cn(
                "max-w-[80%] whitespace-pre-wrap rounded-2xl px-4 py-2.5 text-sm leading-relaxed",
                message.role === "user"
                  ? "rounded-br-sm bg-brand text-white"
                  : "rounded-bl-sm border border-surface-border bg-surface-overlay text-slate-200"
              )}
            >
              {message.content}
              {message.grounded_on && message.grounded_on.length > 0 && (
                <p className="mt-2 border-t border-surface-border pt-1.5 text-[10px] uppercase tracking-wide text-slate-500">
                  Grounded on: {message.grounded_on.join(" · ")}
                </p>
              )}
            </div>
          </motion.div>
        ))}
        {busy && (
          <div className="flex justify-start" aria-label="Assistant is typing">
            <div className="animate-pulseSoft rounded-2xl rounded-bl-sm border border-surface-border bg-surface-overlay px-4 py-2.5 text-sm text-slate-400">
              Thinking…
            </div>
          </div>
        )}
      </div>

      {error && (
        <p role="alert" className="mx-5 mb-2 rounded-lg bg-danger/10 px-3 py-2 text-xs text-danger">
          {error}
        </p>
      )}

      <div className="border-t border-surface-border p-4">
        <div className="mb-3 flex flex-wrap gap-2">
          {suggestions.map((suggestion) => (
            <button
              key={suggestion}
              onClick={() => void submit(suggestion)}
              className="rounded-full border border-surface-border px-3 py-1 text-xs text-slate-400 transition-colors hover:border-brand hover:text-brand"
            >
              {suggestion}
            </button>
          ))}
        </div>
        <form onSubmit={handleSubmit} className="flex gap-2">
          <Input
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder={placeholder}
            aria-label={placeholder}
            maxLength={4000}
          />
          <Button type="submit" disabled={busy || !input.trim()} aria-label="Send message">
            <Send className="h-4 w-4" aria-hidden="true" />
          </Button>
        </form>
      </div>
    </div>
  );
}
