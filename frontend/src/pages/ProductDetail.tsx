import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Eye, EyeOff, ExternalLink, TrendingDown } from "lucide-react";
import { useState } from "react";
import { Link, useParams } from "react-router-dom";
import { PriceChart } from "../components/PriceChart";
import { ScoreBreakdown } from "../components/ScoreBreakdown";
import { Badge, Button, Empty, ErrorBox, ProductImage, ScoreRing, Section, Spinner } from "../components/ui";
import { useAddWatch } from "../hooks";
import { api } from "../services/api";
import type { PriceHistory, ProductDetail as Detail } from "../types";
import { money, specLabel, specValue, when } from "../utils/format";

export default function ProductDetail() {
  const id = Number(useParams().id);
  const client = useQueryClient();
  const [target, setTarget] = useState("");
  const product = useQuery({ queryKey: ["product", id], queryFn: () => api<Detail>(`/api/products/${id}`) });
  const history = useQuery({ queryKey: ["price-history", id], queryFn: () => api<PriceHistory>(`/api/products/${id}/price-history`) });
  const add = useAddWatch();
  const refresh = () => ["product", "price-history", "watchlist", "notifications"].forEach((k) => client.invalidateQueries({ queryKey: [k] }));
  const remove = useMutation({ mutationFn: (watchId: number) => api(`/api/watchlist/${watchId}`, { method: "DELETE" }), onSuccess: refresh });
  const simulate = useMutation({
    mutationFn: () => api(`/api/products/${id}/simulate-price-drop`, { method: "POST", body: { percent: 10 } }),
    onSuccess: refresh,
  });

  if (product.isLoading) return <Spinner />;
  if (!product.data) return <ErrorBox error={product.error} />;
  const p = product.data;
  const { review, trust, recommendation } = p;

  return (
    <div className="space-y-6">
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-[280px_1fr]">
        <ProductImage url={p.image_url} category={p.category} title={p.title} />
        <div>
          <p className="text-xs uppercase tracking-wider text-slate-400">{p.brand ?? "Brand unavailable"} · {p.category}</p>
          <h1 className="text-2xl font-bold">{p.title}</h1>
          <p className="mt-1 text-sm text-slate-400">{p.description}</p>
          <p className="mt-3 text-3xl font-bold">{money(p.price)}</p>
          <p className="text-xs text-slate-400">
            {p.best_listing ? `${p.best_listing.seller} · observed ${when(p.best_listing.retrieved_at)}` : "No in-stock listing"}
            {p.data_mode === "demo" && <> · <Badge tone="warn">Sample data</Badge></>}
          </p>
          <div className="mt-4 flex flex-wrap items-center gap-2">
            {p.watchlist_id ? (
              <Button variant="secondary" busy={remove.isPending} onClick={() => remove.mutate(p.watchlist_id!)}><EyeOff className="size-4" />Remove from watchlist</Button>
            ) : (
              <form className="flex flex-wrap gap-2" onSubmit={(e) => { e.preventDefault(); add.mutate({ product_id: id, target_price: target ? Number(target) : null }); }}>
                <input className="field w-44!" type="number" min={1} aria-label="Target price" placeholder="Target price (optional)" value={target} onChange={(e) => setTarget(e.target.value)} />
                <Button type="submit" busy={add.isPending}><Eye className="size-4" />Watch</Button>
              </form>
            )}
            {p.can_simulate && (
              <Button variant="secondary" busy={simulate.isPending} onClick={() => simulate.mutate()} title="Demo only: lowers the sample price to demonstrate alerts">
                <TrendingDown className="size-4" />Simulate 10% price drop (demo)
              </Button>
            )}
          </div>
          <div className="mt-3"><ErrorBox error={add.error ?? remove.error ?? simulate.error} /></div>
        </div>
      </div>

      <Section title="Price history" action={history.data?.simulated && <Badge tone="warn">Simulated history</Badge>}>
        {history.data?.points.length ? (
          <>
            {history.data.stats && (
              <p className="mb-3 text-xs text-slate-400">
                Lowest recorded {money(history.data.stats.lowest_recorded)} · highest {money(history.data.stats.highest_recorded)} ·
                change since first record {history.data.stats.change_from_first_pct}% · last updated {when(history.data.last_updated)}
              </p>
            )}
            <PriceChart history={history.data} />
          </>
        ) : <Empty>No price observations recorded yet.</Empty>}
      </Section>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <Section title="AI recommendation" action={recommendation && <ScoreRing score={recommendation.score} size={44} />}>
          {recommendation ? (
            <>
              <p className="mb-4 text-sm leading-relaxed">{recommendation.explanation}</p>
              <ScoreBreakdown score={recommendation.score_breakdown} />
              <p className="mt-2 text-xs text-slate-500">From your search <Link className="text-violet-300" to={`/search/${recommendation.search_id}`}>“{recommendation.query}”</Link></p>
            </>
          ) : <Empty to="/search" cta="Run a search">This product has not been ranked in any of your searches.</Empty>}
        </Section>
        <Section title="Advantages and disadvantages">
          <div className="grid grid-cols-2 gap-3 text-sm">
            <ul className="space-y-1 text-emerald-300">{p.pros.map((x) => <li key={x}>+ {x}</li>)}</ul>
            <ul className="space-y-1 text-amber-300">{p.cons.map((x) => <li key={x}>− {x}</li>)}</ul>
          </div>
        </Section>

        <Section title="Full specifications">
          <dl className="text-sm">
            {Object.entries(p.specs).map(([k, v]) => (
              <div key={k} className="flex justify-between gap-4 border-b border-ink-700 py-1.5"><dt className="text-slate-400">{specLabel(k)}</dt><dd className="text-right">{specValue(k, v)}</dd></div>
            ))}
          </dl>
          {p.missing_specs.length > 0 && <p className="mt-3 text-xs text-amber-300">Not stated by the source: {p.missing_specs.join(", ")}</p>}
        </Section>
        <Section title="Seller listings">
          <ul className="space-y-2 text-sm">
            {p.listings.map((x) => (
              <li key={x.id} className="rounded-xl border border-ink-600 p-3">
                <div className="flex justify-between gap-3"><span className="font-medium">{x.seller}</span><span className="font-bold">{money(x.price, x.currency)}</span></div>
                <p className="text-xs text-slate-400">
                  {x.availability.replace(/_/g, " ")} · warranty {x.warranty_months ? `${x.warranty_months} months` : "unavailable"} · {x.rating ? `★ ${x.rating} (${x.review_count ?? "?"})` : "no rating"} · {x.provider} · {when(x.retrieved_at)}
                </p>
                {x.product_url && <a className="mt-1 inline-flex items-center gap-1 text-xs text-violet-300" href={x.product_url} target="_blank" rel="noreferrer noopener"><ExternalLink className="size-3" />View product</a>}
              </li>
            ))}
          </ul>
        </Section>

        <Section title="Review analysis" action={review.source_data.is_demo && <Badge tone="warn">Demonstration reviews</Badge>}>
          {review.message && <p className="mb-3 text-sm text-amber-300">{review.message}</p>}
          <p className="text-xs text-slate-400">
            Source data: {review.source_data.rating != null ? `★ ${review.source_data.rating} from ${review.source_data.review_count} ratings` : "no aggregate rating"};
            {" "}{review.source_data.reviews_analyzed} review texts analysed.
          </p>
          {review.sufficient && (
            <div className="mt-3 text-sm">
              <p className="mb-2 text-xs text-slate-500">Interpretation: {review.interpretation.method}</p>
              {(["positives", "complaints"] as const).map((kind) => (
                <div key={kind} className="mb-3">
                  <h3 className="text-xs font-semibold uppercase text-slate-400">{kind === "positives" ? "Common positives" : "Complaints"}</h3>
                  {review.interpretation[kind].length === 0 && <p className="text-slate-500">None detected</p>}
                  {review.interpretation[kind].map((t) => (
                    <p key={t.aspect}><span className="font-medium capitalize">{t.aspect}</span> ({t.mentions}): <span className="text-slate-400">“{t.example}”</span></p>
                  ))}
                </div>
              ))}
              {review.interpretation.reliability_concerns.map((c) => <p key={c} className="text-amber-300">⚠ {c}</p>)}
            </div>
          )}
        </Section>
        <Section title="Trust evidence" action={<Badge tone={trust.score >= 75 ? "good" : trust.score >= 50 ? "warn" : "bad"}>Evidence score {trust.score}</Badge>}>
          <ul className="space-y-1.5 text-sm">
            {trust.indicators.map((i) => (
              <li key={i.name} className="flex justify-between gap-3">
                <span>{i.name}<span className="block text-xs text-slate-500">{i.detail}</span></span>
                <Badge tone={i.status === "ok" ? "good" : i.status === "warn" ? "warn" : "bad"}>{i.status}</Badge>
              </li>
            ))}
          </ul>
          {trust.warnings.map((w) => <p key={w} className="mt-2 text-xs text-amber-300">⚠ {w}</p>)}
          {trust.missing.length > 0 && <p className="mt-2 text-xs text-slate-400">Missing: {trust.missing.join(", ")}</p>}
          <p className="mt-3 text-xs italic text-slate-500">{trust.disclaimer}</p>
        </Section>
      </div>
    </div>
  );
}
