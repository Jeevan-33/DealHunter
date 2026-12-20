import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useEffect, useState } from "react";
import { api, streamAgentEvents } from "../services/api";
import type { AgentEvent, Health, Notification, Page, Search, Watchlist } from "../types";

export const useHealth = () => useQuery({ queryKey: ["health"], queryFn: () => api<Health>("/api/health"), staleTime: 60_000 });
export const useWatchlist = () => useQuery({ queryKey: ["watchlist"], queryFn: () => api<Watchlist>("/api/watchlist") });
export const useNotifications = () =>
  useQuery({ queryKey: ["notifications"], queryFn: () => api<Page<Notification>>("/api/notifications"), refetchInterval: 30_000 });

export function useAddWatch() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (body: { product_id: number; target_price?: number | null }) => api("/api/watchlist", { method: "POST", body }),
    onSuccess: () => {
      client.invalidateQueries({ queryKey: ["watchlist"] });
      client.invalidateQueries({ queryKey: ["notifications"] });
      client.invalidateQueries({ queryKey: ["product"] });
    },
  });
}

/** Live agent events over SSE, plus the search record (polled as a fallback). */
export function useSearchRun(searchId: number) {
  const [events, setEvents] = useState<AgentEvent[]>([]);
  const client = useQueryClient();
  const search = useQuery({
    queryKey: ["search", searchId],
    queryFn: () => api<Search>(`/api/shopping/search/${searchId}`),
    refetchInterval: (q) => (["queued", "running"].includes(q.state.data?.status ?? "queued") && !q.state.error ? 2000 : false),
  });

  useEffect(() => {
    const abort = new AbortController();
    setEvents([]);
    streamAgentEvents(searchId, (event) => setEvents((all) => (all.some((e) => e.id === event.id) ? all : [...all, event])), abort.signal)
      .then(() => {
        client.invalidateQueries({ queryKey: ["search", searchId] });
        client.invalidateQueries({ queryKey: ["history"] });
      })
      .catch(() => { /* polling above still delivers the result */ });
    return () => abort.abort();
  }, [searchId, client]);

  return { search, events };
}
