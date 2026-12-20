import { useMutation } from "@tanstack/react-query";
import { Rocket, Sparkles } from "lucide-react";
import { useEffect, useState } from "react";
import { useLocation, useNavigate } from "react-router-dom";
import { RequirementsEditor } from "../components/RequirementsEditor";
import { Badge, Button, ErrorBox, Section } from "../components/ui";
import { api } from "../services/api";
import type { Importance, Plan, Requirements } from "../types";

const EXAMPLES = [
  "I need a laptop under ₹75,000 for AI/ML development, programming, and gaming. I want at least 16GB RAM, a dedicated GPU, good battery life, and upgradeable RAM.",
  "Find me the best smartphone under ₹30,000 with a good camera and battery.",
  "Wireless noise cancelling headphones around ₹8,000",
  "QHD monitor under ₹25,000 for coding",
];

export default function SearchPage() {
  const navigate = useNavigate();
  const [query, setQuery] = useState<string>((useLocation().state as { query?: string } | null)?.query ?? sessionStorage.getItem("dealhunter.draft") ?? "");
  const [requirements, setRequirements] = useState<Requirements | null>(null);
  const [importance, setImportance] = useState<Importance | null>(null);

  useEffect(() => sessionStorage.removeItem("dealhunter.draft"), []);

  const parse = useMutation({
    mutationFn: (text: string) => api<Plan>("/api/shopping/parse", { method: "POST", body: { query: text } }),
    onSuccess: (plan) => setRequirements(plan.requirements),
  });
  const research = useMutation({
    mutationFn: () => api<{ search_id: number }>("/api/shopping/search", { method: "POST", body: {
      query, importance,
      // Only send requirements that were edited, so the trace reports their origin truthfully.
      requirements: JSON.stringify(requirements) === JSON.stringify(parse.data?.requirements) ? null : requirements,
    } }),
    onSuccess: ({ search_id }) => navigate(`/search/${search_id}`),
  });

  const changeQuery = (text: string) => {
    setQuery(text);
    setRequirements(null);
    parse.reset();
  };
  const plan = parse.data;

  return (
    <div className="mx-auto max-w-3xl space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Find products</h1>
        <p className="text-sm text-slate-400">Describe what you need in your own words. You can check the requirements before research starts.</p>
      </div>
      <form className="card space-y-3 p-4" onSubmit={(e) => { e.preventDefault(); parse.mutate(query); }}>
        <textarea className="field min-h-28 text-base!" aria-label="What are you looking for?" value={query} maxLength={1000}
          onChange={(e) => changeQuery(e.target.value)} placeholder="e.g. Find me the best smartphone under ₹30,000 with a good camera and battery." />
        <div className="flex flex-wrap gap-2">
          {EXAMPLES.map((e) => (
            <button type="button" key={e} onClick={() => changeQuery(e)} className="max-w-full truncate rounded-full border border-ink-600 px-3 py-1 text-xs text-slate-400 hover:text-violet-200 sm:max-w-72">{e}</button>
          ))}
        </div>
        <Button type="submit" busy={parse.isPending} disabled={query.trim().length < 3}><Sparkles className="size-4" />Analyse request</Button>
      </form>
      <ErrorBox error={parse.error ?? research.error} />

      {plan && requirements && (
        <div className="rise space-y-4">
          <Section title="Extracted requirements" action={<Badge>parsed by {plan.parser}</Badge>}>
            {plan.needs_clarification && !requirements.category && (
              <ul className="mb-4 rounded-xl border border-amber-500/40 bg-amber-500/10 p-3 text-sm text-amber-200" role="alert">
                {plan.clarification_questions.map((q) => <li key={q}>{q}</li>)}
              </ul>
            )}
            {plan.assumptions.map((a) => <p key={a} className="mb-3 text-xs text-slate-400">Assumption: {a}</p>)}
            <RequirementsEditor value={requirements} onChange={setRequirements} importance={importance} onImportance={setImportance} />
          </Section>
          <Section title="Research plan">
            <ol className="list-inside list-decimal space-y-1 text-sm text-slate-400">{plan.steps.map((s) => <li key={s}>{s}</li>)}</ol>
            <Button className="mt-4" busy={research.isPending} disabled={!requirements.category} onClick={() => research.mutate()}>
              <Rocket className="size-4" />Start research
            </Button>
          </Section>
        </div>
      )}
    </div>
  );
}
