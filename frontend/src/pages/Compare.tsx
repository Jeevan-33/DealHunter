import { useQuery } from "@tanstack/react-query";
import { Link, useSearchParams } from "react-router-dom";
import { ComparisonTable } from "../components/ComparisonTable";
import { Empty, ErrorBox, Spinner } from "../components/ui";
import { api } from "../services/api";
import type { Comparison } from "../types";

export default function Compare() {
  const [params] = useSearchParams();
  const ids = params.get("ids") ?? "";
  const searchId = params.get("search");
  const result = useQuery({
    queryKey: ["compare", ids, searchId],
    queryFn: () => api<Comparison>(`/api/products/compare?ids=${encodeURIComponent(ids)}${searchId ? `&search_id=${Number(searchId)}` : ""}`),
    enabled: ids.includes(","),
  });

  return (
    <div className="space-y-5">
      <div className="flex justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold">Compare products</h1>
          <p className="text-sm text-slate-400">Highlights appear only where every product states a comparable value.</p>
        </div>
        {searchId && <Link className="text-sm text-violet-300" to={`/search/${searchId}`}>Back to results</Link>}
      </div>
      {!ids.includes(",") && <Empty to="/search" cta="Run a search">Select two to four products from your results.</Empty>}
      {result.isLoading && <Spinner />}
      <ErrorBox error={result.error} />
      {result.data && (
        <>
          <ComparisonTable data={result.data} />
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {result.data.products.map((p) => (
              <div key={p.product_id} className="card p-4 text-xs">
                <h2 className="mb-2 text-sm font-semibold">{p.title}</h2>
                {p.pros.map((x) => <p key={x} className="text-emerald-300">+ {x}</p>)}
                {p.cons.map((x) => <p key={x} className="text-amber-300">− {x}</p>)}
              </div>
            ))}
          </div>
        </>
      )}
    </div>
  );
}
