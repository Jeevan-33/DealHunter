import { useMutation, useQueryClient } from "@tanstack/react-query";
import { RefreshCw, Trash2 } from "lucide-react";
import { useState } from "react";
import { Link } from "react-router-dom";
import { Badge, Button, Empty, ErrorBox, Spinner } from "../components/ui";
import { useWatchlist } from "../hooks";
import { api } from "../services/api";
import type { WatchItem } from "../types";
import { money, when } from "../utils/format";

export default function WatchlistPage() {
  const watchlist = useWatchlist();
  const client = useQueryClient();
  const refresh = () => ["watchlist", "notifications", "product"].forEach((k) => client.invalidateQueries({ queryKey: [k] }));
  const check = useMutation({
    mutationFn: () => api<{ notifications_created: number; watches_checked: number }>("/api/watchlist/check", { method: "POST" }),
    onSuccess: refresh,
  });
  if (watchlist.isLoading) return <Spinner />;
  return (
    <div className="space-y-5">
      <div className="flex flex-wrap justify-between gap-3">
        <h1 className="text-2xl font-bold">Watchlist</h1>
        <Button variant="secondary" busy={check.isPending} onClick={() => check.mutate()}><RefreshCw className="size-4" />Check alerts now</Button>
      </div>
      {watchlist.data && <p className="rounded-xl border border-ink-600 bg-ink-800 px-4 py-3 text-xs text-slate-400">{watchlist.data.monitoring.note}</p>}
      <ErrorBox error={watchlist.error ?? check.error} />
      {check.data && <p role="status" className="text-sm text-emerald-300">Checked {check.data.watches_checked} products, {check.data.notifications_created} new alert(s).</p>}
      {watchlist.data?.items.length === 0 && <Empty to="/search" cta="Find products">You are not watching any products yet.</Empty>}
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        {watchlist.data?.items.map((item) => <WatchCard key={item.id} item={item} onChange={refresh} />)}
      </div>
    </div>
  );
}

function WatchCard({ item, onChange }: { item: WatchItem; onChange: () => void }) {
  const [target, setTarget] = useState(item.target_price?.toString() ?? "");
  const [drop, setDrop] = useState(item.percent_drop?.toString() ?? "");
  const [enabled, setEnabled] = useState(item.alert_enabled);
  const save = useMutation({
    mutationFn: () => api(`/api/watchlist/${item.id}/alert`, {
      method: "PUT",
      body: { target_price: target ? Number(target) : null, percent_drop: drop ? Number(drop) : null, alert_enabled: enabled },
    }),
    onSuccess: onChange,
  });
  const remove = useMutation({ mutationFn: () => api(`/api/watchlist/${item.id}`, { method: "DELETE" }), onSuccess: onChange });

  return (
    <article className="card p-4" aria-label={item.title}>
      <div className="flex justify-between gap-3">
        <div>
          <Link to={`/products/${item.product_id}`} className="font-semibold hover:text-violet-300">{item.title}</Link>
          <p className="text-xs text-slate-500">{item.seller ?? "No current seller"} · last observed {when(item.observed_at)}</p>
        </div>
        <Button variant="ghost" aria-label={`Remove ${item.title}`} busy={remove.isPending} onClick={() => remove.mutate()}><Trash2 className="size-4" /></Button>
      </div>
      <div className="mt-2 flex flex-wrap items-center gap-2">
        <span className="text-2xl font-bold">{money(item.current_price)}</span>
        {item.change_pct !== null && <Badge tone={item.change_pct < 0 ? "good" : item.change_pct > 0 ? "bad" : "neutral"}>{item.change_pct > 0 ? "+" : ""}{item.change_pct}% since added</Badge>}
        {item.target_met && <Badge tone="good">Target reached</Badge>}
        {item.data_mode === "demo" && <Badge tone="warn">Sample price</Badge>}
      </div>
      <form className="mt-3 flex flex-wrap items-end gap-3" onSubmit={(e) => { e.preventDefault(); save.mutate(); }}>
        <label className="text-xs text-slate-400">Target price (₹)<input className="field mt-1 w-36!" type="number" min={1} value={target} onChange={(e) => setTarget(e.target.value)} /></label>
        <label className="text-xs text-slate-400">Drop alert (%)<input className="field mt-1 w-28!" type="number" min={1} max={99} value={drop} onChange={(e) => setDrop(e.target.value)} /></label>
        <label className="flex items-center gap-1.5 pb-2 text-xs text-slate-300"><input type="checkbox" checked={enabled} onChange={(e) => setEnabled(e.target.checked)} />Alerts on</label>
        <Button type="submit" variant="secondary" busy={save.isPending}>Save alert</Button>
        {save.isSuccess && <span role="status" className="pb-2 text-xs text-emerald-300">Saved</span>}
      </form>
      <div className="mt-2"><ErrorBox error={save.error ?? remove.error} /></div>
    </article>
  );
}
