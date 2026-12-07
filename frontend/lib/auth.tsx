"use client";

import { createContext, useContext, useEffect, useState } from "react";
import type { ReactNode } from "react";
import type { Session, User } from "@supabase/supabase-js";

import { getSessionExpiry } from "@/lib/api";
import { supabase } from "@/lib/supabase";

type AuthState = {
  user: User | null;
  session: Session | null;
  /** True until the stored session has been read, so pages do not flash "signed out". */
  loading: boolean;
};

const AuthContext = createContext<AuthState>({ user: null, session: null, loading: false });

export function AuthProvider({ children }: { children: ReactNode }) {
  const [state, setState] = useState<AuthState>({
    user: null,
    session: null,
    loading: supabase !== null,
  });

  useEffect(() => {
    if (!supabase) return;
    const { data } = supabase.auth.onAuthStateChange((_event, session) => {
      setState({ user: session?.user ?? null, session, loading: false });
    });
    return () => data.subscription.unsubscribe();
  }, []);

  const userId = state.user?.id;
  useEffect(() => {
    if (!supabase || !userId) return;
    let cancelled = false;
    let timer: ReturnType<typeof setTimeout> | undefined;
    getSessionExpiry()
      .then((expiresAt) => {
        if (cancelled || expiresAt === null) return;
        const remaining = Math.max(0, expiresAt * 1000 - Date.now());
        timer = setTimeout(() => void supabase?.auth.signOut(), remaining);
      })
      .catch(() => {
        // API unreachable or access refused: the next tool call reports it.
      });
    return () => {
      cancelled = true;
      clearTimeout(timer);
    };
  }, [userId]);

  return <AuthContext.Provider value={state}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthState {
  return useContext(AuthContext);
}
