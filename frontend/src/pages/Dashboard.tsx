import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ArrowRight, Bell, Camera, Eye, History, Search } from "lucide-react";
import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { Badge, Button, Empty, ErrorBox, ScoreRing, Section, Spinner, buttonClass } from "../components/ui";
import { useAuth } from "../context/auth";
import { useNotifications, useWatchlist } from "../hooks";
import { api } from "../services/api";
import type { Page, Search as SearchType, SearchSummary } from "../types";
import { money, when } from "../utils/format";

export default function Dashboard() {
  const { user } = useAuth();
  const navigate = useNavigate();
  const client = useQueryClient();
  const [query, setQuery] = useState("");
  const history = useQuery({ queryKey: ["history"], queryFn: () => api<Page<SearchSummary>>("/api/shopping/history?limit=6") });
  const watchlist = useWatchlist();
  const notifications = useNotifications();
  // "Personalised recommendations": the ranked picks from the latest completed search.
  const latest = history.data?.items.find((s) => s.status === "completed");
  const picks = useQuery({
    queryKey: ["search", latest?.id],
    queryFn: () => api<SearchType>(`/api/shopping/search/${latest!.id}`),
    enabled: !!latest,
  });
  const read = useMutation({
    mutationFn: (id: number) => api(`/api/notifications/${id}/read`, { method: "PATCH" }),
    onSuccess: () => client.invalidateQueries({ queryKey: ["notifications"] }),
  });

  const unread = notifications.data?.items.filter((n) => !n.is_read).length ?? 0;
  const stats = [
    ["Searches", history.data?.total, History], ["Watched products", watchlist.data?.items.length, Eye],
    ["Unread alerts", notifications.data ? unread : undefined, Bell],
    ["Targets met", watchlist.data?.items.filter((w) => w.target_met).length, ArrowRight],
  ] as const;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Welcome, {user?.email.split("@")[0]}</h1>
        <p className="text-sm text-slate-400">What are you shopping for today?</p>
      </div>
      <form className="card flex flex-col gap-2 p-3 sm:flex-row" onSubmit={(e) => { e.preventDefault(); navigate("/search", { state: { query } }); }}>
        <input className="field" aria-label="Shopping request" value={query} onChange={(e) => setQuery(e.target.value)} placeholder="Best smartphone under ₹30,000 with a good camera and battery" />
        <Button type="submit" disabled={query.trim().length < 3}><Search className="size-4" />Search</Button>
        <Link to="/prices" className={buttonClass.secondary}><Camera className="size-4" aria-hidden />Search by photo</Link>
      </form>
      <ErrorBox error={history.error ?? watchlist.error} />
      <dl className="grid grid-cols-2 gap-3 lg:grid-cols-4">
        {stats.map(([label, value, Icon]) => (
          <div key={label} className="card flex items-center justify-between p-4">
            <div><dt className="text-xs text-slate-400">{label}</dt><dd className="text-2xl font-bold">{value ?? "–"}</dd></div>
            <Icon className="size-6 text-violet-300/70" aria-hidden />
          </div>
        ))}
      </dl>

      <Section title="Recommendations from your latest research" action={latest && <Link className="text-xs text-violet-300" to={`/search/${latest.id}`}>Open results</Link>}>
        {picks.isLoading || history.isLoading ? <Spinner /> : picks.data?.results?.ranked?.length ? (
          <ul className="grid grid-cols-1 gap-3 md:grid-cols-3">
            {picks.data.results.ranked.slice(0, 3).map((p) => (
              <li key={p.product_id} className="flex items-center gap-3 rounded-xl border border-ink-600 p-3">
                <ScoreRing score={p.score.total} size={48} />
                <div className="min-w-0">
                  <Link to={`/products/${p.product_id}`} className="block truncate text-sm font-medium hover:text-violet-300">{p.title}</Link>
                  <p className="text-xs text-slate-400">{money(p.price)} {p.badges[0] && <Badge tone="violet">{p.badges[0]}</Badge>}</p>
                </div>
              </li>
            ))}
          </ul>
        ) : <Empty to="/search" cta="Start your first search">No recommendations yet.</Empty>}
      </Section>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <Section title="Recent searches">
          {history.data?.items.length ? (
            <ul className="divide-y divide-ink-700">
              {history.data.items.map((s) => (
                <li key={s.id} className="py-2.5">
                  <Link to={`/search/${s.id}`} className="block truncate text-sm hover:text-violet-300">{s.query}</Link>
                  <p className="text-xs text-slate-500">{when(s.created_at)} · {s.status.replace(/_/g, " ")}{s.top_title ? ` · top: ${s.top_title}` : ""}</p>
                </li>
              ))}
            </ul>
          ) : <Empty>No searches yet.</Empty>}
        </Section>
        <div className="space-y-6">
          <section id="alerts">
            <Section title="Price alerts">
              {notifications.data?.items.length ? (
                <ul className="max-h-64 space-y-2 overflow-auto">
                  {notifications.data.items.map((n) => (
                    <li key={n.id} className={`rounded-lg border p-3 text-sm ${n.is_read ? "border-ink-700 text-slate-500" : "border-violet-500/40 bg-violet-500/10"}`}>
                      {n.message}
                      <div className="mt-1 flex justify-between text-xs text-slate-500">
                        <span>{when(n.created_at)}</span>
                        {!n.is_read && <button type="button" className="text-violet-300" onClick={() => read.mutate(n.id)}>Mark as read</button>}
                      </div>
                    </li>
                  ))}
                </ul>
              ) : <Empty>No alerts yet. Set a target price on a watched product.</Empty>}
            </Section>
          </section>
          <Section title="Watched products" action={<Link className="text-xs text-violet-300" to="/watchlist">Manage</Link>}>
            {watchlist.data?.items.length ? (
              <ul className="space-y-2">
                {watchlist.data.items.slice(0, 5).map((w) => (
                  <li key={w.id} className="flex justify-between gap-3 text-sm">
                    <Link to={`/products/${w.product_id}`} className="truncate hover:text-violet-300">{w.title}</Link>
                    <span className="shrink-0 font-medium">{money(w.current_price)}</span>
                  </li>
                ))}
              </ul>
            ) : <Empty>Nothing watched yet.</Empty>}
          </Section>
        </div>
      </div>
    </div>
  );
}
