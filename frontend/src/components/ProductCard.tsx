import { Check, ExternalLink, Eye, GitCompare, Minus, ThumbsDown, ThumbsUp } from "lucide-react";
import { Link } from "react-router-dom";
import type { Recommended } from "../types";
import { freshness, money, specLabel, specValue } from "../utils/format";
import { Badge, Button, ProductImage, ScoreRing, buttonClass } from "./ui";

const KEY_SPECS: Record<string, string[]> = {
  laptop: ["processor", "ram_gb", "storage_gb", "gpu", "upgradeable_ram", "battery_hours"],
  smartphone: ["processor", "ram_gb", "storage_gb", "camera_mp", "battery_mah", "refresh_hz"],
  headphones: ["form_factor", "anc", "wireless", "battery_hours", "driver_mm"],
  monitor: ["display_inches", "resolution", "refresh_hz", "panel", "srgb_pct"],
};

export interface CardActions {
  selected: boolean;
  compareDisabled: boolean;
  watched: boolean;
  onCompare: () => void;
  onWatch: () => void;
  onFeedback: (sentiment: "like" | "dislike") => void;
}

export function ProductCard({ item, selected, compareDisabled, watched, onCompare, onWatch, onFeedback }:
  { item: Recommended } & CardActions) {
  const listing = item.best_listing;
  return (
    <article className="card rise flex flex-col gap-3 p-4" aria-label={item.title}>
      <ProductImage url={item.image_url} category={item.category} title={item.title} />
      <div className="flex min-h-6 flex-wrap gap-1.5">
        {item.badges.map((b) => <Badge key={b} tone="violet">{b}</Badge>)}
        {listing?.data_mode === "demo" && <Badge tone="warn">Sample data</Badge>}
      </div>
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <p className="text-xs uppercase tracking-wider text-slate-400">#{item.rank} · {item.brand ?? "Brand unavailable"}</p>
          <h3 className="font-semibold leading-snug"><Link className="hover:text-violet-300" to={`/products/${item.product_id}`}>{item.title}</Link></h3>
        </div>
        <ScoreRing score={item.score.total} />
      </div>
      <div>
        <p className="text-2xl font-bold">{money(item.price, listing?.currency)}</p>
        <p className="text-xs text-slate-400">
          {listing ? `${listing.seller} · observed ${freshness(listing.retrieved_at)} · source: ${listing.provider}` : "No seller listing"}
        </p>
        <p className="text-xs text-slate-400">
          {listing?.rating != null ? `★ ${listing.rating} (${listing.review_count ?? "?"} ratings)` : "Rating unavailable"}
          {" · "}{item.match_percent != null ? `${item.match_percent}% requirement match` : "No requirements to match"}
          {" · "}{item.score.confidence} confidence
        </p>
      </div>
      <dl className="grid grid-cols-2 gap-x-3 gap-y-1 text-xs">
        {(KEY_SPECS[item.category] ?? []).map((key) => (
          <div key={key} className="min-w-0">
            <dt className="text-slate-500">{specLabel(key)}</dt>
            <dd className="truncate text-slate-200" title={specValue(key, item.specs[key])}>{specValue(key, item.specs[key])}</dd>
          </div>
        ))}
      </dl>
      <ul className="space-y-1 text-xs">
        {item.pros.slice(0, 3).map((p) => <li key={p} className="flex gap-1.5 text-emerald-300"><Check className="size-3.5 shrink-0" aria-label="Pro" />{p}</li>)}
        {item.cons.slice(0, 3).map((c) => <li key={c} className="flex gap-1.5 text-amber-300"><Minus className="size-3.5 shrink-0" aria-label="Con" />{c}</li>)}
      </ul>
      <div className="mt-auto space-y-2 pt-2">
        <div className="grid grid-cols-2 gap-2">
          <Button variant="secondary" onClick={onWatch} disabled={watched}><Eye className="size-4" />{watched ? "Watching" : "Add to watchlist"}</Button>
          <Button variant={selected ? "primary" : "secondary"} onClick={onCompare} disabled={compareDisabled && !selected} aria-pressed={selected}>
            <GitCompare className="size-4" />{selected ? "Selected" : "Compare"}
          </Button>
        </div>
        <div className="flex items-center justify-between gap-1">
          {listing?.product_url
            ? <a className={buttonClass.ghost} href={listing.product_url} target="_blank" rel="noreferrer noopener"><ExternalLink className="size-4" />View product</a>
            : <Link className={buttonClass.ghost} to={`/products/${item.product_id}`}>View details</Link>}
          <span className="flex">
            <Button variant="ghost" aria-label={`Like ${item.title}`} onClick={() => onFeedback("like")}><ThumbsUp className="size-4" /></Button>
            <Button variant="ghost" aria-label={`Dislike ${item.title}`} onClick={() => onFeedback("dislike")}><ThumbsDown className="size-4" /></Button>
          </span>
        </div>
      </div>
    </article>
  );
}
