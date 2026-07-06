import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";
import type { Congestion } from "./types";

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

export const congestionColor: Record<Congestion, string> = {
  low: "hsl(152 60% 42%)",
  moderate: "hsl(45 93% 47%)",
  high: "hsl(25 95% 53%)",
  critical: "hsl(0 84% 60%)",
};

export const congestionBadge: Record<Congestion, string> = {
  low: "bg-pitch/15 text-pitch",
  moderate: "bg-caution/15 text-caution",
  high: "bg-orange-500/15 text-orange-400",
  critical: "bg-danger/15 text-danger",
};

export function formatNumber(n: number): string {
  return new Intl.NumberFormat("en-US").format(n);
}

export function formatTime(iso: string): string {
  return new Date(iso).toLocaleTimeString("en-US", { hour: "2-digit", minute: "2-digit" });
}
