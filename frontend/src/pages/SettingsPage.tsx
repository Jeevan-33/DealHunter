import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { Badge, Button, ErrorBox, Section, Spinner } from "../components/ui";
import { useAuth } from "../context/auth";
import { useHealth } from "../hooks";
import { api } from "../services/api";
import type { Preferences } from "../types";
import { specLabel, specValue, when } from "../utils/format";

export default function SettingsPage() {
  const preferences = useQuery({ queryKey: ["preferences"], queryFn: () => api<Preferences>("/api/preferences"), refetchOnWindowFocus: false });
  if (preferences.isLoading) return <Spinner />;
  if (!preferences.data) return <ErrorBox error={preferences.error} />;
  // Re-mount the form whenever the stored values change.
  return <Form key={preferences.dataUpdatedAt} prefs={preferences.data} />;
}

const split = (text: string) => text.split(",").map((x) => x.trim()).filter(Boolean);

function Form({ prefs }: { prefs: Preferences }) {
  const { user } = useAuth();
  const health = useHealth();
  const client = useQueryClient();
  const [brands, setBrands] = useState(prefs.preferred_brands.join(", "));
  const [avoided, setAvoided] = useState(prefs.excluded_brands.join(", "));
  const [sellers, setSellers] = useState(prefs.preferred_sellers.join(", "));
  const [low, setLow] = useState(prefs.budget_min?.toString() ?? "");
  const [high, setHigh] = useState(prefs.budget_max?.toString() ?? "");
  const [importance, setImportance] = useState(prefs.importance);
  const [specs, setSpecs] = useState(prefs.preferred_specs);
  const reload = () => client.invalidateQueries({ queryKey: ["preferences"] });
  const save = useMutation({
    mutationFn: (body: object) => api("/api/preferences", { method: "PUT", body }),
    onSuccess: reload,
  });
  const clear = useMutation({ mutationFn: () => api("/api/preferences", { method: "DELETE" }), onSuccess: reload });
  const forget = useMutation({
    mutationFn: (product_id: number) => api("/api/preferences/feedback", { method: "POST", body: { product_id, sentiment: "clear" } }),
    onSuccess: reload,
  });

  const toggle = (key: "personalization_enabled" | "notifications_enabled", label: string, hint: string) => (
    <label className="flex items-start gap-3 py-2 text-sm">
      <input type="checkbox" className="mt-1" checked={prefs[key]} onChange={(e) => save.mutate({ [key]: e.target.checked })} />
      <span>{label}<span className="block text-xs text-slate-500">{hint}</span></span>
    </label>
  );

  return (
    <div className="mx-auto max-w-3xl space-y-6">
      <h1 className="text-2xl font-bold">Settings</h1>
      <ErrorBox error={save.error ?? clear.error ?? forget.error} />
      <Section title="Privacy and notifications">
        {toggle("personalization_enabled", "Use my preferences in recommendations", "When off, saved preferences are kept but ignored.")}
        {toggle("notifications_enabled", "In-app price alerts", "Create a notification when a watch condition is met.")}
      </Section>
      <Section title="Shopping preferences">
        <form className="space-y-4" onSubmit={(e) => {
          e.preventDefault();
          save.mutate({ preferred_brands: split(brands), excluded_brands: split(avoided), preferred_sellers: split(sellers),
            budget_min: low ? Number(low) : null, budget_max: high ? Number(high) : null, importance, preferred_specs: specs });
        }}>
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
            <label className="text-xs text-slate-400">Preferred brands (comma separated)<input className="field mt-1" value={brands} onChange={(e) => setBrands(e.target.value)} /></label>
            <label className="text-xs text-slate-400">Brands to avoid<input className="field mt-1" value={avoided} onChange={(e) => setAvoided(e.target.value)} /></label>
            <label className="text-xs text-slate-400">Preferred sellers<input className="field mt-1" value={sellers} onChange={(e) => setSellers(e.target.value)} /></label>
            <div className="grid grid-cols-2 gap-3">
              <label className="text-xs text-slate-400">Usual min ₹<input className="field mt-1" type="number" min={0} value={low} onChange={(e) => setLow(e.target.value)} /></label>
              <label className="text-xs text-slate-400">Usual max ₹<input className="field mt-1" type="number" min={0} value={high} onChange={(e) => setHigh(e.target.value)} /></label>
            </div>
          </div>
          <fieldset>
            <legend className="mb-2 text-xs font-semibold uppercase text-slate-400">Importance in scoring</legend>
            <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
              {(["price", "performance", "reliability"] as const).map((k) => (
                <label key={k} className="text-xs capitalize text-slate-400">{k}: {importance[k]}×
                  <input type="range" min={0} max={3} step={0.5} value={importance[k]} className="w-full accent-violet-500" onChange={(e) => setImportance({ ...importance, [k]: Number(e.target.value) })} />
                </label>
              ))}
            </div>
          </fieldset>
          {Object.keys(specs).length > 0 && (
            <div className="flex flex-wrap items-center gap-2 text-xs">
              <span className="text-slate-400">Preferred specifications:</span>
              {Object.entries(specs).map(([k, v]) => (
                <button type="button" key={k} aria-label={`Remove ${specLabel(k)}`} onClick={() => setSpecs(Object.fromEntries(Object.entries(specs).filter(([x]) => x !== k)))}>
                  <Badge tone="violet">{specLabel(k)}{v === true ? "" : `: ${specValue(k, v)}`} ×</Badge>
                </button>
              ))}
            </div>
          )}
          <div className="flex items-center gap-3">
            <Button type="submit" busy={save.isPending}>Save preferences</Button>
            {save.isSuccess && <span role="status" className="text-xs text-emerald-300">Saved</span>}
          </div>
        </form>
      </Section>
      <Section title="Liked and disliked products">
        {[...prefs.liked_products.map((i) => [i, "Liked"] as const), ...prefs.disliked_products.map((i) => [i, "Disliked"] as const)].map(([pid, label]) => (
          <div key={pid} className="flex items-center justify-between py-1 text-sm">
            <span><Badge tone={label === "Liked" ? "good" : "bad"}>{label}</Badge> {prefs.product_titles[pid] ?? `Product ${pid}`}</span>
            <Button variant="ghost" onClick={() => forget.mutate(pid)}>Remove</Button>
          </div>
        ))}
        {!prefs.liked_products.length && !prefs.disliked_products.length && <p className="text-sm text-slate-500">No feedback stored.</p>}
      </Section>
      <Section title="Stored data">
        <p className="mb-3 text-sm text-slate-400">Deletes every saved preference and like/dislike. Searches and watchlist are not affected.</p>
        <Button variant="danger" busy={clear.isPending} onClick={() => window.confirm("Delete all stored preferences?") && clear.mutate()}>Delete stored preferences</Button>
      </Section>
      <Section title="Account">
        <p className="text-sm">{user?.email}</p>
        <p className="text-xs text-slate-500">Member since {when(user?.created_at)}</p>
        {health.data && (
          <p className="mt-2 text-xs text-slate-500">
            Data mode: {health.data.demo_mode ? "demo" : "live"} · database: {health.data.database_engine} · local model: {health.data.llm.available ? health.data.llm.model : "unavailable (rule-based fallback in use)"}
          </p>
        )}
      </Section>
    </div>
  );
}
