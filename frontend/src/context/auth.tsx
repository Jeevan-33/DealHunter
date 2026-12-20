import { useQueryClient } from "@tanstack/react-query";
import { createContext, useCallback, useContext, useEffect, useState, type ReactNode } from "react";
import { api, token } from "../services/api";
import type { User } from "../types";

interface AuthValue {
  user: User | null;
  loading: boolean;
  signIn: (mode: "login" | "register", email: string, password: string) => Promise<void>;
  signOut: () => void;
}

const AuthContext = createContext<AuthValue | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const queryClient = useQueryClient();
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(() => !!token.get());

  const signOut = useCallback(() => {
    token.clear();
    setUser(null);
    queryClient.clear(); // never show one account's cached data to another
  }, [queryClient]);

  useEffect(() => {
    if (token.get()) api<User>("/api/auth/me").then(setUser).catch(() => {}).finally(() => setLoading(false));
    window.addEventListener("dealhunter:logout", signOut);
    return () => window.removeEventListener("dealhunter:logout", signOut);
  }, [signOut]);

  const signIn = async (mode: "login" | "register", email: string, password: string) => {
    const result = await api<{ access_token: string; user: User }>(`/api/auth/${mode}`, { method: "POST", body: { email, password } });
    queryClient.clear();
    token.set(result.access_token);
    setUser(result.user);
  };

  return <AuthContext.Provider value={{ user, loading, signIn, signOut }}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthValue {
  const value = useContext(AuthContext);
  if (!value) throw new Error("useAuth must be used inside AuthProvider");
  return value;
}
