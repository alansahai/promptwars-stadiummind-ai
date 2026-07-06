import { congestionColor } from "@/lib/utils";
import type { Congestion } from "@/lib/types";

const LEVELS: { level: Congestion; label: string }[] = [
  { level: "low", label: "Low (<45%)" },
  { level: "moderate", label: "Moderate (45–70%)" },
  { level: "high", label: "High (70–88%)" },
  { level: "critical", label: "Critical (>88%)" },
];

export function MapLegend() {
  return (
    <ul className="flex flex-wrap gap-4 text-xs text-slate-400" aria-label="Congestion legend">
      {LEVELS.map(({ level, label }) => (
        <li key={level} className="flex items-center gap-1.5">
          <span
            className="inline-block h-2.5 w-2.5 rounded-full"
            style={{ backgroundColor: congestionColor[level] }}
            aria-hidden="true"
          />
          {label}
        </li>
      ))}
    </ul>
  );
}
