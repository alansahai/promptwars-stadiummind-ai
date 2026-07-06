"use client";

import { useEffect, useRef, useState } from "react";
import { WS_BASE, tokenStore } from "@/lib/api";
import type { LiveSnapshot } from "@/lib/types";

/**
 * Subscribes to the /ws/live telemetry feed with automatic exponential-backoff
 * reconnection. Returns the latest snapshot plus connection status.
 */
export function useLiveFeed() {
  const [snapshot, setSnapshot] = useState<LiveSnapshot | null>(null);
  const [connected, setConnected] = useState(false);
  const retryRef = useRef(0);

  useEffect(() => {
    let socket: WebSocket | null = null;
    let timer: ReturnType<typeof setTimeout>;
    let disposed = false;

    const connect = () => {
      const token = tokenStore.get();
      if (!token || disposed) return;
      socket = new WebSocket(`${WS_BASE}/ws/live?token=${encodeURIComponent(token)}`);
      socket.onopen = () => {
        retryRef.current = 0;
        setConnected(true);
      };
      socket.onmessage = (event) => {
        try {
          const data = JSON.parse(event.data) as LiveSnapshot;
          if (data.type === "snapshot") setSnapshot(data);
        } catch {
          /* ignore malformed frames */
        }
      };
      socket.onclose = () => {
        setConnected(false);
        if (disposed) return;
        const delay = Math.min(1000 * 2 ** retryRef.current, 15000);
        retryRef.current += 1;
        timer = setTimeout(connect, delay);
      };
    };

    connect();
    return () => {
      disposed = true;
      clearTimeout(timer);
      socket?.close();
    };
  }, []);

  return { snapshot, connected };
}
