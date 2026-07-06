import { cn } from "@/lib/utils";

export function Skeleton({ className }: { className?: string }) {
  return <div className={cn("animate-pulseSoft rounded-lg bg-surface-overlay", className)} aria-hidden="true" />;
}
