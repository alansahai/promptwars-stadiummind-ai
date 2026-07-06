"use client";

import { useCallback, useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { api, tokenStore } from "@/lib/api";
import type { User } from "@/lib/types";

/** Session state hook: loads the profile from the JWT, redirects when absent. */
export function useAuth(required = true) {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);
  const router = useRouter();

  useEffect(() => {
    let cancelled = false;
    if (!tokenStore.get()) {
      setLoading(false);
      if (required) router.replace("/login");
      return;
    }
    api
      .me()
      .then((profile) => {
        if (!cancelled) setUser(profile);
      })
      .catch(() => {
        tokenStore.clear();
        if (required && !cancelled) router.replace("/login");
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [required, router]);

  const logout = useCallback(() => {
    tokenStore.clear();
    router.replace("/login");
  }, [router]);

  return { user, loading, logout };
}
