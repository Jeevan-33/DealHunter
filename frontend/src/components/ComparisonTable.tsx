import { Link } from "react-router-dom";
import type { Comparison } from "../types";
import { money } from "../utils/format";

export function ComparisonTable({ data }: { data: Comparison }) {
  if (!data.comparable) return <p role="alert" className="text-sm text-amber-300">{data.reason}</p>;
  return (
    <div className="card overflow-x-auto">
      <table className="w-full min-w-[640px] text-sm">
        <thead>
          <tr className="border-b border-ink-600">
            <th scope="col" className="p-3 text-left font-medium text-slate-400">Feature</th>
            {data.products.map((p) => (
              <th scope="col" key={p.product_id} className="p-3 text-left font-semibold">
                <Link className="hover:text-violet-300" to={`/products/${p.product_id}`}>{p.title}</Link>
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {data.rows.map((row) => (
            <tr key={row.label} className="border-b border-ink-700 last:border-0">
              <th scope="row" className="p-3 text-left font-medium text-slate-400">{row.label}</th>
              {row.values.map((value, i) => {
                const best = row.best.includes(i);
                const text = value === null ? "Unavailable" : row.label === "Price" ? money(Number(value)) : String(value);
                return (
                  <td key={i} data-best={best || undefined}
                    className={`p-3 ${best ? "bg-emerald-500/10 font-semibold text-emerald-300" : value === null ? "text-slate-500" : ""}`}>
                    {text}{best && <span className="ml-1" aria-label="best in row">▲</span>}
                  </td>
                );
              })}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
