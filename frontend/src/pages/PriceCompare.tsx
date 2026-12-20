import { useMutation, useQuery } from "@tanstack/react-query";
import { ExternalLink, ImageUp, Search } from "lucide-react";
import { useState } from "react";
import { Badge, Button, Empty, ErrorBox, Section, buttonClass } from "../components/ui";
import { api } from "../services/api";
import { money } from "../utils/format";

interface Offer { title: string; seller: string; price: number; url: string | null; image_url: string | null }
interface Prices { query: string; close: Offer[]; similar: Offer[]; errors: string[]; retrieved_at: string }
interface Status { search_ready: boolean; vision_ready: boolean; vision_model: string }

/** Shrink to at most 1024px so the local model answers faster; returns base64 JPEG. */
async function toJpeg(file: File): Promise<string> {
  const bitmap = await createImageBitmap(file);
  const scale = Math.min(1, 1024 / Math.max(bitmap.width, bitmap.height));
  const canvas = document.createElement("canvas");
  canvas.width = Math.round(bitmap.width * scale);
  canvas.height = Math.round(bitmap.height * scale);
  const context = canvas.getContext("2d")!;
  context.fillStyle = "#fff";
  context.fillRect(0, 0, canvas.width, canvas.height);
  context.drawImage(bitmap, 0, 0, canvas.width, canvas.height);
  return canvas.toDataURL("image/jpeg", 0.85).split(",")[1];
}

export default function PriceCompare() {
  const [query, setQuery] = useState("");
  const [preview, setPreview] = useState<string | null>(null);
  const status = useQuery({ queryKey: ["compare-status"], queryFn: () => api<Status>("/api/compare/status") });
  const prices = useMutation({
    mutationFn: (text: string) => api<Prices>("/api/compare/prices", { method: "POST", body: { query: text } }),
  });
  const identify = useMutation({
    mutationFn: async (file: File) => {
      const image = await toJpeg(file);
      setPreview(`data:image/jpeg;base64,${image}`);
      return api<{ query: string }>("/api/compare/identify", { method: "POST", body: { image } });
    },
    onSuccess: (result) => { setQuery(result.query); prices.reset(); },
  });
  const data = prices.data;

  return (
    <div className="mx-auto max-w-4xl space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Compare prices</h1>
        <p className="text-sm text-slate-400">Type a product or upload its photo to find the lowest price among the online stores listed on Google Shopping.</p>
      </div>
      {status.data && !status.data.search_ready && (
        <p role="alert" className="rounded-xl border border-amber-500/40 bg-amber-500/10 p-3 text-sm text-amber-200">
          Live price search is not set up. Add SERPER_API_KEY or SERPAPI_API_KEY to backend/.env and restart the backend.
        </p>
      )}
      <form className="card space-y-3 p-4" onSubmit={(e) => { e.preventDefault(); prices.mutate(query.trim()); }}>
        <div className="flex flex-wrap items-center gap-3">
          <label className={`${buttonClass.secondary} cursor-pointer`}>
            <ImageUp className="size-4" aria-hidden />{identify.isPending ? "Reading photo…" : "Upload photo"}
            <input type="file" accept="image/jpeg,image/png,image/webp" className="sr-only" disabled={identify.isPending}
              onChange={(e) => { const file = e.target.files?.[0]; if (file) identify.mutate(file); e.target.value = ""; }} />
          </label>
          {preview && <img src={preview} alt="Uploaded product" className="size-16 rounded-lg bg-white object-contain" />}
          <span className="text-xs text-slate-500">The photo is read on this computer by Ollama.</span>
        </div>
        {status.data && !status.data.vision_ready && (
          <p className="text-xs text-amber-300">Photo reading needs a vision model: ollama pull {status.data.vision_model}</p>
        )}
        <input className="field" aria-label="Product name" value={query} maxLength={200} onChange={(e) => setQuery(e.target.value)}
          placeholder="e.g. HP Victus 15 RTX 4050 16GB, or remote control car" />
        {identify.data && <p className="text-xs text-slate-400">Check the name above and add the brand or model if you know it, then compare.</p>}
        <Button type="submit" busy={prices.isPending} disabled={query.trim().length < 2}><Search className="size-4" />Compare prices</Button>
      </form>
      <ErrorBox error={identify.error ?? prices.error} />
      {data && (
        <>
          {data.errors.map((e) => <ErrorBox key={e} error={e} />)}
          <Offers title="Closest matches, cheapest first" offers={data.close} best />
          {data.similar.length > 0 && <Offers title="Similar items (may be a different model)" offers={data.similar} />}
          <p className="text-xs text-slate-500">Matching uses listing titles. Check the model, delivery charge and price on the store page before buying.</p>
        </>
      )}
    </div>
  );
}

function Offers({ title, offers, best = false }: { title: string; offers: Offer[]; best?: boolean }) {
  return (
    <Section title={title}>
      {offers.length === 0 ? <Empty>No matching offers found. Try a shorter or more exact name.</Empty> : (
        <ul className="divide-y divide-ink-600">
          {offers.map((o, i) => (
            <li key={`${o.seller}-${o.title}-${i}`} className="flex flex-wrap items-center gap-3 py-3">
              {o.image_url && <img src={o.image_url} alt="" loading="lazy" className="size-14 rounded-lg bg-white object-contain" />}
              <div className="min-w-48 flex-1">
                <p className="text-sm">{o.title}</p>
                <p className="text-xs text-slate-400">{o.seller}</p>
              </div>
              {best && i === 0 && <Badge tone="good">Lowest found</Badge>}
              <span className="font-bold">{money(o.price)}</span>
              {o.url && <a className={buttonClass.ghost} href={o.url} target="_blank" rel="noreferrer noopener"><ExternalLink className="size-4" />Open</a>}
            </li>
          ))}
        </ul>
      )}
    </Section>
  );
}
