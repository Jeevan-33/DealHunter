import { X } from "lucide-react";
import type { Importance, Requirements, SpecValue } from "../types";
import { specLabel, specValue } from "../utils/format";

const CATEGORIES = ["laptop", "smartphone", "headphones", "monitor"];
const ADDABLE: Record<string, [string, SpecValue][]> = {
  laptop: [["ram_gb_min", 16], ["storage_gb_min", 512], ["dedicated_gpu", true], ["upgradeable_ram", true]],
  smartphone: [["ram_gb_min", 8], ["storage_gb_min", 128], ["five_g", true], ["ois", true]],
  headphones: [["anc", true], ["wireless", true], ["microphone", true]],
  monitor: [["refresh_hz_min", 144], ["display_inches_min", 27], ["height_adjustable", true], ["usb_c", true]],
};

interface Props {
  value: Requirements;
  onChange: (next: Requirements) => void;
  importance: Importance | null;
  onImportance: (next: Importance | null) => void;
}

function SpecList({ title, specs, move, moveLabel, onChange }: {
  title: string; specs: Record<string, SpecValue>; moveLabel: string;
  move: (key: string) => void; onChange: (next: Record<string, SpecValue>) => void;
}) {
  const remove = (key: string) => onChange(Object.fromEntries(Object.entries(specs).filter(([k]) => k !== key)));
  return (
    <fieldset>
      <legend className="mb-2 text-xs font-semibold uppercase tracking-wider text-slate-400">{title}</legend>
      {Object.keys(specs).length === 0 && <p className="text-xs text-slate-500">None</p>}
      <ul className="space-y-1.5">
        {Object.entries(specs).map(([key, v]) => (
          <li key={key} className="flex items-center gap-2 text-sm">
            <span className="flex-1">{specLabel(key)}</span>
            {typeof v === "number"
              ? <input aria-label={specLabel(key)} type="number" className="field w-24!" value={v} min={0}
                  onChange={(e) => onChange({ ...specs, [key]: Number(e.target.value) })} />
              : <span className="text-slate-400">{specValue(key, v)}</span>}
            <button type="button" className="text-xs text-violet-300 hover:text-violet-200" onClick={() => move(key)}>{moveLabel}</button>
            <button type="button" aria-label={`Remove ${specLabel(key)}`} onClick={() => remove(key)}><X className="size-4 text-slate-500 hover:text-rose-300" /></button>
          </li>
        ))}
      </ul>
    </fieldset>
  );
}

export function RequirementsEditor({ value, onChange, importance, onImportance }: Props) {
  const set = (patch: Partial<Requirements>) => onChange({ ...value, ...patch });
  const number = (raw: string) => (raw === "" ? null : Math.max(0, Number(raw)));
  const transfer = (key: string, from: "mandatory_specs" | "preferred_specs") => {
    const to = from === "mandatory_specs" ? "preferred_specs" : "mandatory_specs";
    const { [key]: moved, ...rest } = value[from];
    set({ [from]: rest, [to]: { ...value[to], [key]: moved } });
  };
  const addable = (ADDABLE[value.category ?? ""] ?? []).filter(([k]) => !(k in value.mandatory_specs) && !(k in value.preferred_specs));

  return (
    <div className="space-y-5">
      <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
        <label className="text-xs text-slate-400">Category
          <select className="field mt-1 capitalize" value={value.category ?? ""}
            onChange={(e) => set({ category: e.target.value || null, mandatory_specs: {}, preferred_specs: {} })}>
            <option value="">Choose…</option>
            {CATEGORIES.map((c) => <option key={c} value={c}>{c}</option>)}
          </select>
        </label>
        <label className="text-xs text-slate-400">Minimum budget (₹)
          <input type="number" className="field mt-1" value={value.budget_min ?? ""} placeholder="Any" onChange={(e) => set({ budget_min: number(e.target.value) })} />
        </label>
        <label className="text-xs text-slate-400">Maximum budget (₹)
          <input type="number" className="field mt-1" value={value.budget_max ?? ""} placeholder="Any" onChange={(e) => set({ budget_max: number(e.target.value) })} />
        </label>
      </div>
      <label className="flex items-center gap-2 text-sm text-slate-300">
        <input type="checkbox" checked={value.allow_over_budget} onChange={(e) => set({ allow_over_budget: e.target.checked })} />
        Allow exceptions up to 10% over budget
      </label>
      <div className="grid grid-cols-1 gap-5 md:grid-cols-2">
        <SpecList title="Mandatory" specs={value.mandatory_specs} moveLabel="make preferred"
          move={(k) => transfer(k, "mandatory_specs")} onChange={(s) => set({ mandatory_specs: s })} />
        <SpecList title="Preferred" specs={value.preferred_specs} moveLabel="make mandatory"
          move={(k) => transfer(k, "preferred_specs")} onChange={(s) => set({ preferred_specs: s })} />
      </div>
      {addable.length > 0 && (
        <div className="flex flex-wrap gap-2 text-xs">
          {addable.map(([key, v]) => (
            <button type="button" key={key} className="rounded-full border border-dashed border-ink-600 px-3 py-1 text-slate-400 hover:border-violet-400 hover:text-violet-200"
              onClick={() => set({ mandatory_specs: { ...value.mandatory_specs, [key]: v } })}>+ {specLabel(key)}</button>
          ))}
        </div>
      )}
      {(value.use_cases.length > 0 || value.preferred_brands.length > 0 || value.excluded_brands.length > 0) && (
        <p className="text-xs text-slate-400">
          {value.use_cases.length > 0 && <>Use cases: {value.use_cases.join(", ")}. </>}
          {value.preferred_brands.length > 0 && <>Preferred brands: {value.preferred_brands.join(", ")}. </>}
          {value.excluded_brands.length > 0 && <>Excluded brands: {value.excluded_brands.join(", ")}.</>}
        </p>
      )}
      <fieldset>
        <legend className="mb-2 text-xs font-semibold uppercase tracking-wider text-slate-400">What matters most</legend>
        <label className="mb-2 flex items-center gap-2 text-sm text-slate-300">
          <input type="checkbox" checked={importance !== null}
            onChange={(e) => onImportance(e.target.checked ? { price: 1, performance: 1, reliability: 1 } : null)} />
          Override my saved weighting for this search
        </label>
        {importance && (
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
            {(["price", "performance", "reliability"] as const).map((k) => (
              <label key={k} className="text-xs capitalize text-slate-400">{k}: {importance[k]}×
                <input type="range" min={0} max={3} step={0.5} value={importance[k]} className="w-full accent-violet-500"
                  onChange={(e) => onImportance({ ...importance, [k]: Number(e.target.value) })} />
              </label>
            ))}
          </div>
        )}
      </fieldset>
    </div>
  );
}
