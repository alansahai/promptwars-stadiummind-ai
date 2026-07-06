import { cn } from "@/lib/utils";

/** Loading placeholder announced to assistive tech as busy status. */
export function Skeleton({ className }: { className?: string }) {
  return (
    <div
      className={cn("animate-pulseSoft rounded-lg bg-surface-overlay", className)}
      role="status"
      aria-busy="true"
      aria-label="Loading"
    />
  );
}
