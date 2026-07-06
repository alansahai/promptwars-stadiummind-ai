"use client";

import { memo } from "react";
import { motion } from "framer-motion";
import type { RouteStep, ZoneDensity } from "@/lib/types";
import { congestionColor } from "@/lib/utils";

interface StadiumMapProps {
  zones: ZoneDensity[];
  route?: RouteStep[];
  selected?: string | null;
  onSelect?: (code: string) => void;
}

/**
 * Interactive digital-twin floor plan. Zones are positioned on normalized
 * 0-100 coordinates from the backend; radius scales with capacity and fill
 * encodes live congestion. A route overlay draws the active path.
 */
export const StadiumMap = memo(function StadiumMap({ zones, route, selected, onSelect }: StadiumMapProps) {
  return (
    <svg
      viewBox="0 0 100 100"
      role="img"
      aria-label="Stadium floor plan with live crowd density"
      className="h-auto w-full rounded-xl border border-surface-border bg-surface"
    >
      {/* Pitch */}
      <rect x="36" y="40" width="28" height="20" rx="2" fill="hsl(152 60% 22%)" stroke="hsl(152 60% 35%)" strokeWidth="0.4" />
      <circle cx="50" cy="50" r="3.5" fill="none" stroke="hsl(152 60% 35%)" strokeWidth="0.3" />
      <line x1="50" y1="40" x2="50" y2="60" stroke="hsl(152 60% 35%)" strokeWidth="0.3" />

      {/* Stadium bowl outline */}
      <ellipse cx="50" cy="50" rx="42" ry="40" fill="none" stroke="hsl(220 26% 18%)" strokeWidth="0.5" />

      {/* Route overlay */}
      {route && route.length > 1 && (
        <motion.polyline
          initial={{ pathLength: 0 }}
          animate={{ pathLength: 1 }}
          transition={{ duration: 1.2, ease: "easeInOut" }}
          points={route.map((s) => `${s.x},${s.y}`).join(" ")}
          fill="none"
          stroke="hsl(217 91% 60%)"
          strokeWidth="1"
          strokeLinecap="round"
          strokeLinejoin="round"
          strokeDasharray="2 1.2"
        />
      )}

      {/* Zones */}
      {zones.map((zone) => {
        const radius = 1.6 + Math.min(zone.capacity / 18000, 1) * 2.6;
        const isSelected = selected === zone.code;
        const onRoute = route?.some((s) => s.zone_code === zone.code);
        return (
          <g key={zone.code}>
            <motion.circle
              cx={zone.x}
              cy={zone.y}
              r={radius}
              fill={congestionColor[zone.congestion]}
              fillOpacity={0.75}
              stroke={isSelected || onRoute ? "white" : "hsl(222 40% 9%)"}
              strokeWidth={isSelected || onRoute ? 0.6 : 0.3}
              className={onSelect ? "cursor-pointer" : undefined}
              onClick={() => onSelect?.(zone.code)}
              whileHover={onSelect ? { scale: 1.25 } : undefined}
              role={onSelect ? "button" : undefined}
              aria-label={`${zone.name}: ${Math.round(zone.density * 100)}% full, ${zone.congestion} congestion`}
              tabIndex={onSelect ? 0 : undefined}
              onKeyDown={(e) => {
                if (onSelect && (e.key === "Enter" || e.key === " ")) onSelect(zone.code);
              }}
            />
            <text
              x={zone.x}
              y={zone.y + radius + 2.2}
              textAnchor="middle"
              fontSize="1.9"
              fill="hsl(215 20% 65%)"
              className="pointer-events-none select-none"
            >
              {zone.code}
            </text>
          </g>
        );
      })}
    </svg>
  );
});
