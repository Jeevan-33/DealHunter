import { CartesianGrid, Legend, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import type { PriceHistory } from "../types";
import { money, when } from "../utils/format";

// Validated for colour-vision deficiency and contrast on the ink-800 surface.
const SERIES = ["#338ced", "#e76624", "#00a888", "#d28e05"];
const day = (t: number) => new Date(t).toLocaleDateString("en-IN", { day: "numeric", month: "short" });

export function PriceChart({ history }: { history: PriceHistory }) {
  // Colour follows the seller (stable listing order), never its price rank.
  const sellers = [...new Map(history.points.map((p) => [p.listing_id, p.seller]))].sort((a, b) => a[0] - b[0]).slice(0, 4);
  const rows = new Map<number, Record<string, number>>();
  for (const p of history.points) {
    const time = new Date(p.observed_at);
    time.setMinutes(0, 0, 0);
    const key = time.getTime();
    rows.set(key, { ...(rows.get(key) ?? { time: key }), [p.listing_id]: p.price });
  }
  const data = [...rows.values()].sort((a, b) => a.time - b.time);

  return (
    <div>
      <div className="h-64">
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={data} margin={{ top: 8, right: 12, bottom: 0, left: 4 }}>
            <CartesianGrid stroke="#dbe1e5" vertical={false} />
            <XAxis dataKey="time" type="number" scale="time" domain={["dataMin", "dataMax"]} tickFormatter={day}
              stroke="#64748b" tickLine={false} fontSize={12} minTickGap={28} />
            <YAxis stroke="#64748b" tickLine={false} axisLine={false} fontSize={12} width={58} domain={["auto", "auto"]}
              tickFormatter={(v: number) => `₹${(v / 1000).toFixed(v < 10000 ? 1 : 0)}k`} />
            <Tooltip contentStyle={{ background: "#ffffff", border: "1px solid #dbe1e5", borderRadius: 10, fontSize: 12 }}
              labelFormatter={(t) => when(new Date(Number(t)).toISOString())} formatter={(v) => money(Number(v))} />
            {sellers.length > 1 && <Legend wrapperStyle={{ fontSize: 12 }} formatter={(v) => <span className="text-slate-300">{v}</span>} />}
            {sellers.map(([id, seller], i) => (
              <Line key={id} dataKey={String(id)} name={seller} stroke={SERIES[i]} strokeWidth={2} dot={false}
                activeDot={{ r: 5 }} connectNulls isAnimationActive={false} />
            ))}
          </LineChart>
        </ResponsiveContainer>
      </div>
      <details className="mt-3 text-xs text-slate-400">
        <summary className="cursor-pointer">View as table ({history.points.length} observations)</summary>
        <div className="mt-2 max-h-56 overflow-auto">
          <table className="w-full">
            <thead><tr className="text-left"><th>Observed</th><th>Seller</th><th>Price</th><th>Source</th></tr></thead>
            <tbody>
              {[...history.points].reverse().map((p, i) => (
                <tr key={i} className="border-t border-ink-700">
                  <td className="py-1">{when(p.observed_at)}</td><td>{p.seller}</td><td>{money(p.price)}</td><td>{p.source}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </details>
    </div>
  );
}
