import type { Score } from "../types";
import { COMPONENT_LABELS } from "../utils/format";

export function ScoreBreakdown({ score }: { score: Score }) {
  return (
    <div>
      <ul className="space-y-2.5">
        {Object.entries(score.components).map(([key, part]) => (
          <li key={key} className="text-xs">
            <div className="mb-1 flex justify-between gap-2">
              <span className="text-slate-300">
                {COMPONENT_LABELS[key] ?? key} <span className="text-slate-500">× {(part.weight * 100).toFixed(0)}%</span>
              </span>
              <span className="text-slate-200">
                {part.weight === 0 ? "not used" : part.available ? part.score.toFixed(0) : `${part.score.toFixed(0)} (no evidence)`}
              </span>
            </div>
            <div className="h-1.5 rounded-full bg-ink-700" aria-hidden>
              <div className={`h-1.5 rounded-full ${part.available ? "bg-violet-400" : "bg-slate-600"}`}
                style={{ width: `${part.weight === 0 ? 0 : part.score}%` }} />
            </div>
          </li>
        ))}
      </ul>
      <p className="mt-3 text-xs text-slate-400">
        Total <strong className="text-slate-100">{score.total.toFixed(1)}</strong> / 100 · {score.confidence} confidence.
        Calculated in code from the weighted components above.
      </p>
    </div>
  );
}
