"use client";

import { useState, type FormEvent } from "react";
import { useRouter } from "next/navigation";
import { motion } from "framer-motion";
import { ShieldCheck, Radar } from "lucide-react";
import { api, tokenStore } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Input, Label } from "@/components/ui/input";

const DEMO_ACCOUNTS = [
  { label: "Operations", email: "operator@stadiummind.ai", password: "StadiumMind!Ops1" },
  { label: "Commander", email: "commander@stadiummind.ai", password: "StadiumMind!Cmd1" },
  { label: "Volunteer", email: "volunteer@stadiummind.ai", password: "StadiumMind!Vol1" },
  { label: "Fan", email: "fan@stadiummind.ai", password: "StadiumMind!Fan1" },
];

export default function LoginPage() {
  const [email, setEmail] = useState("operator@stadiummind.ai");
  const [password, setPassword] = useState("StadiumMind!Ops1");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const router = useRouter();

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();
    setSubmitting(true);
    setError(null);
    try {
      tokenStore.set(await api.login(email, password));
      router.replace("/dashboard");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Login failed");
      setSubmitting(false);
    }
  }

  return (
    <main id="main" className="flex min-h-screen items-center justify-center p-6">
      <motion.div
        initial={{ opacity: 0, y: 16 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.4 }}
        className="w-full max-w-md"
      >
        <div className="mb-8 text-center">
          <div className="mx-auto mb-4 flex h-14 w-14 items-center justify-center rounded-2xl bg-brand/15">
            <Radar className="h-7 w-7 text-brand" aria-hidden="true" />
          </div>
          <h1 className="text-2xl font-bold tracking-tight">StadiumMind AI</h1>
          <p className="mt-1 text-sm text-slate-400">FIFA World Cup 2026 · Smart Stadium Operations</p>
        </div>

        <form
          onSubmit={handleSubmit}
          className="rounded-2xl border border-surface-border bg-surface-raised p-6 shadow-2xl"
          aria-label="Sign in"
        >
          <div className="space-y-4">
            <div>
              <Label htmlFor="email">Email</Label>
              <Input
                id="email"
                type="email"
                autoComplete="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
              />
            </div>
            <div>
              <Label htmlFor="password">Password</Label>
              <Input
                id="password"
                type="password"
                autoComplete="current-password"
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
              />
            </div>
            {error && (
              <p role="alert" className="rounded-lg bg-danger/10 px-3 py-2 text-sm text-danger">
                {error}
              </p>
            )}
            <Button type="submit" size="lg" className="w-full" disabled={submitting}>
              <ShieldCheck className="h-4 w-4" aria-hidden="true" />
              {submitting ? "Signing in…" : "Sign in"}
            </Button>
          </div>
        </form>

        <div className="mt-6">
          <p className="mb-2 text-center text-xs uppercase tracking-wider text-slate-500">Demo roles</p>
          <div className="grid grid-cols-4 gap-2" role="group" aria-label="Demo account shortcuts">
            {DEMO_ACCOUNTS.map((account) => (
              <Button
                key={account.label}
                variant="secondary"
                size="sm"
                onClick={() => {
                  setEmail(account.email);
                  setPassword(account.password);
                }}
              >
                {account.label}
              </Button>
            ))}
          </div>
        </div>
      </motion.div>
    </main>
  );
}
