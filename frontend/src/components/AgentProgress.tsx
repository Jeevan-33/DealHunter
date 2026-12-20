import { CheckCircle2, Circle, Loader2, MinusCircle, XCircle } from "lucide-react";
import type { AgentEvent } from "../types";

const AGENTS: [string, string][] = [
  ["planner", "Planner"], ["research", "Product research"], ["normalization", "Normalisation"],
  ["comparison", "Comparison"], ["review", "Review intelligence"], ["trust", "Trust & reliability"],
  ["preference", "Preferences"], ["decision", "Decision & verification"], ["save", "Save results"],
];

export function AgentProgress({ events, finished }: { events: AgentEvent[]; finished: boolean }) {
  return (
    <ol className="space-y-1" aria-label="Agent progress" aria-live="polite">
      {AGENTS.map(([key, label]) => {
        const mine = events.filter((e) => e.agent === key);
        const state = [...mine].reverse().find((e) => ["running", "completed", "failed"].includes(e.status));
        const status = state?.status ?? (finished ? "skipped" : "pending");
        const Icon = { completed: CheckCircle2, running: Loader2, failed: XCircle, skipped: MinusCircle, pending: Circle }[status] ?? Circle;
        const colour = { completed: "text-emerald-400", running: "text-violet-300 animate-spin", failed: "text-rose-400", skipped: "text-slate-600", pending: "text-slate-600" }[status];
        return (
          <li key={key} data-status={status} className={`flex gap-3 rounded-lg px-3 py-2 ${status === "running" ? "bg-violet-500/10" : ""}`}>
            <Icon className={`mt-0.5 size-4 shrink-0 ${colour}`} aria-label={status} />
            <div className="min-w-0 flex-1">
              <div className="flex justify-between gap-2 text-sm">
                <span className={status === "pending" || status === "skipped" ? "text-slate-500" : "font-medium"}>{label}</span>
                <span className="text-xs text-slate-500">{state?.duration_ms != null ? `${(state.duration_ms / 1000).toFixed(2)} s` : status}</span>
              </div>
              {mine.map((e) => (
                <p key={e.id} className={`text-xs ${e.status === "retry" || e.status === "warning" ? "text-amber-300" : e.status === "failed" ? "text-rose-300" : "text-slate-400"} ${e.status === "running" && status !== "running" ? "hidden" : ""}`}>
                  {e.message}{e.attempt > 1 ? ` (attempt ${e.attempt})` : ""}
                </p>
              ))}
            </div>
          </li>
        );
      })}
    </ol>
  );
}
