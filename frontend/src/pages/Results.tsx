import { useMutation, useQueryClient } from "@tanstack/react-query";
import { CheckCircle2, GitCompare, Scale, Sparkles } from "lucide-react";
import { useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { AgentProgress } from "../components/AgentProgress";
import { ProductCard } from "../components/ProductCard";
import { ScoreBreakdown } from "../components/ScoreBreakdown";
import { Badge, Button, Empty, ErrorBox, Section, Spinner, buttonClass } from "../components/ui";
import { useAddWatch, useSearchRun, useWatchlist } from "../hooks";
import { api } from "../services/api";
import type { SearchResults } from "../types";
import { money, specLabel, specValue } from "../utils/format";

export default function Results() {
  const id = Number(useParams().id);
  return <ResultsView key={id} id={id} />;
}

function ResultsView({ id }: { id: number }) {
  const { search, events } = useSearchRun(id);
  const [showTrace, setShowTrace] = useState(false);
  if (search.isLoading) return <Spinner />;
  if (!search.data) return <ErrorBox error={search.error} />;
  const { status, results, query, error } = search.data;
  const running = status === "queued" || status === "running";

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="max-w-3xl">
          <h1 className="text-xl font-bold">{running ? "Agents are researching" : "Research results"}</h1>
          <p className="text-sm text-slate-400">“{query}”</p>
        </div>
        <div className="flex gap-2">
          {!running && <Button variant="secondary" onClick={() => setShowTrace(!showTrace)} aria-expanded={showTrace}>{showTrace ? "Hide" : "Show"} agent trace</Button>}
          <Link to="/search" state={{ query }} className={buttonClass.secondary}>Refine search</Link>
        </div>
      </div>
      {(running || showTrace || status === "failed") && (
        <Section title="Agent execution" className="mx-auto max-w-2xl"><AgentProgress events={events} finished={!running} /></Section>
      )}
      {status === "failed" && <ErrorBox error={error ?? "Research failed."} />}
      {status === "needs_clarification" && (
        <Empty to="/search" cta="Update your request">{results?.plan.clarification_questions.join(" ")}</Empty>
      )}
      {results && !running && (status === "completed" || status === "no_results") && <Outcome id={id} results={results} />}
    </div>
  );
}

function Outcome({ id, results }: { id: number; results: SearchResults }) {
  const navigate = useNavigate();
  const client = useQueryClient();
  const [selected, setSelected] = useState<number[]>([]);
  const watchlist = useWatchlist();
  const addWatch = useAddWatch();
  const feedback = useMutation({
    mutationFn: (body: { product_id: number; sentiment: string }) => api("/api/preferences/feedback", { method: "POST", body }),
    onSuccess: () => client.invalidateQueries({ queryKey: ["preferences"] }),
  });
  const savePrefs = useMutation({
    mutationFn: () => {
      const r = results.plan.requirements;
      return api("/api/preferences", {
        method: "PUT",
        body: { budget_min: r.budget_min, budget_max: r.budget_max, preferred_specs: r.preferred_specs,
          ...(r.preferred_brands.length ? { preferred_brands: r.preferred_brands } : {}) },
      });
    },
    onSuccess: () => client.invalidateQueries({ queryKey: ["preferences"] }),
  });

  const ranked = results.ranked ?? [];
  const top = ranked[0];
  const duel = results.head_to_head;
  const watched = new Set(watchlist.data?.items.map((w) => w.product_id));
  const toggle = (pid: number) => setSelected((s) => (s.includes(pid) ? s.filter((x) => x !== pid) : [...s, pid].slice(0, 4)));

  return (
    <div className="space-y-6">
      {results.errors.map((e) => <ErrorBox key={e} error={e} />)}
      <ErrorBox error={addWatch.error ?? feedback.error ?? savePrefs.error} />
      {!top && <Empty to="/search" cta="Adjust requirements">No product satisfies every mandatory requirement. See why below.</Empty>}

      {top && (
        <div className="grid grid-cols-1 gap-4 lg:grid-cols-3">
          <Section title="Why this is the recommendation" className="lg:col-span-2"
            action={results.verification?.passed && <Badge tone="good"><CheckCircle2 className="size-3" />{results.verification.checked} options verified</Badge>}>
            <p className="text-lg font-semibold">{top.title} · {money(top.price)}</p>
            <p className="mt-2 text-sm leading-relaxed text-slate-300">{top.explanation}</p>
            {results.ai_summary && (
              <p className="mt-3 rounded-xl border border-violet-500/30 bg-violet-500/10 p-3 text-sm">
                <span className="mb-1 flex items-center gap-1.5 text-xs font-semibold text-violet-200"><Sparkles className="size-3.5" />Local model summary (generated, check against the figures)</span>
                {results.ai_summary}
              </p>
            )}
            <Button variant="ghost" className="mt-3" busy={savePrefs.isPending} disabled={savePrefs.isSuccess} onClick={() => savePrefs.mutate()}>
              {savePrefs.isSuccess ? "Preferences saved" : "Save these requirements as my preferences"}
            </Button>
          </Section>
          <Section title="Score breakdown"><ScoreBreakdown score={top.score} /></Section>
        </div>
      )}

      {duel && (
        <Section title={`${duel.winner.title} vs ${duel.other.title}`} action={<Scale className="size-4 text-violet-300" aria-hidden />}>
          <p className="mb-3 text-sm text-slate-400">Score {duel.winner.score} vs {duel.other.score}</p>
          <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
            <div>
              <h3 className="mb-1.5 text-xs font-semibold uppercase text-emerald-300">In favour of the winner</h3>
              <ul className="space-y-1 text-sm">{duel.reasons.map((r) => <li key={r}>+ {r}</li>)}</ul>
            </div>
            <div>
              <h3 className="mb-1.5 text-xs font-semibold uppercase text-amber-300">Trade-offs</h3>
              <ul className="space-y-1 text-sm">{duel.trade_offs.length ? duel.trade_offs.map((r) => <li key={r}>− {r}</li>) : <li className="text-slate-500">None of note</li>}</ul>
            </div>
          </div>
          <details className="mt-3 text-sm text-slate-400">
            <summary className="cursor-pointer">Specification differences ({duel.spec_differences.length})</summary>
            <table className="mt-2 w-full text-left text-xs">
              <thead><tr><th>Specification</th><th>{duel.winner.title}</th><th>{duel.other.title}</th></tr></thead>
              <tbody>{duel.spec_differences.map((d) => (
                <tr key={d.spec} className="border-t border-ink-700">
                  <td className="py-1">{specLabel(d.spec.replace(/ /g, "_"))}</td>
                  <td>{specValue(d.spec.replace(/ /g, "_"), d.winner)}</td><td>{specValue(d.spec.replace(/ /g, "_"), d.other)}</td>
                </tr>
              ))}</tbody>
            </table>
          </details>
        </Section>
      )}

      {!!results.stretch_options?.length && (
        <Section title="Better performance for a bit more money">
          <ul className="space-y-1 text-sm">
            {results.stretch_options.map((o) => (
              <li key={o.product_id}><Link className="font-medium text-violet-300" to={`/products/${o.product_id}`}>{o.title}</Link> at {money(o.price)}: {o.note}</li>
            ))}
          </ul>
        </Section>
      )}

      {top && (
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-3">
          {ranked.map((item) => (
            <ProductCard key={item.product_id} item={item}
              selected={selected.includes(item.product_id)} compareDisabled={selected.length >= 4}
              watched={watched.has(item.product_id)}
              onCompare={() => toggle(item.product_id)}
              onWatch={() => addWatch.mutate({ product_id: item.product_id })}
              onFeedback={(sentiment) => feedback.mutate({ product_id: item.product_id, sentiment })} />
          ))}
        </div>
      )}
      {feedback.isSuccess && <p role="status" className="text-sm text-emerald-300">Feedback saved. It applies to your next search.</p>}

      {!!results.rejected?.length && (
        <details className="card p-5" open={!top}>
          <summary className="cursor-pointer text-sm font-semibold">Excluded products ({results.rejected.length}) and why</summary>
          <ul className="mt-3 space-y-2 text-sm">
            {results.rejected.map((r) => (
              <li key={r.product_id}>
                <Link className="hover:text-violet-300" to={`/products/${r.product_id}`}>{r.title}</Link>
                <span className="text-slate-500"> · {money(r.price)}</span>
                <p className="text-xs text-amber-300/90">{r.reasons.join("; ")}</p>
              </li>
            ))}
          </ul>
        </details>
      )}

      {selected.length > 0 && (
        <div className="glass sticky bottom-4 z-20 mx-auto flex w-fit items-center gap-3 rounded-2xl px-4 py-3 shadow-2xl">
          <span className="text-sm">{selected.length} of 4 selected</span>
          <Button disabled={selected.length < 2} onClick={() => navigate(`/compare?ids=${selected.join(",")}&search=${id}`)}><GitCompare className="size-4" />Compare</Button>
          <Button variant="ghost" onClick={() => setSelected([])}>Clear</Button>
        </div>
      )}
    </div>
  );
}
