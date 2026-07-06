import { describe, expect, it } from "vitest";
import { cn, congestionBadge, congestionColor, formatNumber, formatTime } from "./utils";

describe("cn", () => {
  it("merges class names and drops falsy values", () => {
    expect(cn("a", false && "b", "c")).toBe("a c");
  });

  it("resolves Tailwind conflicts with last-wins semantics", () => {
    expect(cn("p-2", "p-4")).toBe("p-4");
    expect(cn("text-red-500", "text-blue-500")).toBe("text-blue-500");
  });
});

describe("formatNumber", () => {
  it("adds thousands separators", () => {
    expect(formatNumber(87523)).toBe("87,523");
    expect(formatNumber(0)).toBe("0");
  });
});

describe("formatTime", () => {
  it("renders a valid ISO timestamp as HH:MM", () => {
    expect(formatTime("2026-07-06T16:42:35Z")).toMatch(/\d{1,2}:\d{2}/);
  });
});

describe("congestion scales", () => {
  const levels = ["low", "moderate", "high", "critical"] as const;

  it("defines a color for every congestion level", () => {
    for (const level of levels) {
      expect(congestionColor[level]).toMatch(/^hsl\(/);
      expect(congestionBadge[level]).toBeTruthy();
    }
  });

  it("uses distinct colors per level", () => {
    expect(new Set(levels.map((l) => congestionColor[l])).size).toBe(levels.length);
  });
});
