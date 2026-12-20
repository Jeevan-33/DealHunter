import { AlertTriangle, FlaskConical, Headphones, Laptop, Loader2, Monitor, Package, Smartphone } from "lucide-react";
import type { ButtonHTMLAttributes, ReactNode } from "react";
import { Link } from "react-router-dom";

const BUTTON = "inline-flex items-center justify-center gap-2 rounded-full px-5 py-2.5 text-sm font-medium disabled:opacity-50 disabled:cursor-not-allowed";
export const buttonClass = {
  primary: `${BUTTON} bg-navy text-white hover:bg-navy-light`,
  secondary: `${BUTTON} border border-navy bg-white text-navy hover:bg-ink-700`,
  ghost: `${BUTTON} text-slate-300 hover:bg-ink-700`,
  danger: `${BUTTON} border border-rose-900 text-rose-300 hover:bg-rose-950/60`,
};

export function Button({ variant = "primary", busy, children, className = "", ...props }:
  ButtonHTMLAttributes<HTMLButtonElement> & { variant?: keyof typeof buttonClass; busy?: boolean }) {
  return (
    <button type="button" {...props} disabled={props.disabled || busy} className={`${buttonClass[variant]} ${className}`}>
      {busy && <Loader2 className="size-4 animate-spin" aria-hidden />}
      {children}
    </button>
  );
}

const TONES = {
  neutral: "border-ink-600 bg-ink-700 text-slate-300",
  violet: "border-violet-500/40 bg-violet-500/15 text-violet-200",
  good: "border-emerald-500/40 bg-emerald-500/10 text-emerald-300",
  warn: "border-amber-500/40 bg-amber-500/10 text-amber-300",
  bad: "border-rose-500/40 bg-rose-500/10 text-rose-300",
};
export function Badge({ tone = "neutral", children }: { tone?: keyof typeof TONES; children: ReactNode }) {
  return <span className={`inline-flex items-center gap-1 rounded-full border px-2.5 py-0.5 text-xs font-medium ${TONES[tone]}`}>{children}</span>;
}

export function Section({ title, action, children, className = "" }:
  { title: string; action?: ReactNode; children: ReactNode; className?: string }) {
  return (
    <section className={`card p-5 ${className}`}>
      <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
        <h2 className="text-sm font-semibold tracking-wide text-slate-100">{title}</h2>
        {action}
      </div>
      {children}
    </section>
  );
}

export const Spinner = ({ label = "Loading" }: { label?: string }) => (
  <div role="status" className="flex items-center justify-center gap-2 py-16 text-sm text-slate-400">
    <Loader2 className="size-5 animate-spin" aria-hidden /> {label}…
  </div>
);

export const ErrorBox = ({ error }: { error: unknown }) =>
  error ? (
    <div role="alert" className="flex items-start gap-2 rounded-xl border border-rose-500/40 bg-rose-500/10 px-4 py-3 text-sm text-rose-200">
      <AlertTriangle className="mt-0.5 size-4 shrink-0" aria-hidden />
      {error instanceof Error ? error.message : String(error)}
    </div>
  ) : null;

export const Empty = ({ children, to, cta }: { children: ReactNode; to?: string; cta?: string }) => (
  <div className="rounded-xl border border-dashed border-ink-600 px-4 py-8 text-center text-sm text-slate-400">
    <p>{children}</p>
    {to && <Link to={to} className="mt-2 inline-block font-medium text-violet-300 hover:text-violet-200">{cta}</Link>}
  </div>
);

export const DemoBanner = () => (
  <div className="flex items-center justify-center gap-2 border-b border-amber-500/30 bg-amber-500/10 px-4 py-1.5 text-center text-xs font-medium text-amber-200">
    <FlaskConical className="size-3.5 shrink-0" aria-hidden />
    DEMO MODE: products, prices, sellers, reviews and price history are fictional sample data, not live marketplace data.
  </div>
);

export const Logo = () => (
  <span className="flex items-center gap-2 text-lg font-bold tracking-tight">
    <img src="/logo.svg" alt="" className="size-8" /> Deal<span className="-ml-2 text-violet-400">Hunter</span>
  </span>
);

const ICONS = { laptop: Laptop, smartphone: Smartphone, headphones: Headphones, monitor: Monitor } as const;

export function ProductImage({ url, category, title }: { url: string | null; category: string; title: string }) {
  const Icon = ICONS[category as keyof typeof ICONS] ?? Package;
  return (
    <div className="grid h-36 place-items-center overflow-hidden rounded-xl bg-linear-to-br from-violet-500/15 via-ink-700 to-ink-700">
      {url ? <img src={url} alt={title} loading="lazy" className="h-full w-full bg-white object-contain" />
        : <Icon className="size-16 text-violet-200/70" strokeWidth={1.2} role="img" aria-label={`${category} illustration`} />}
    </div>
  );
}

export function ScoreRing({ score, size = 56, label = "Deal score" }: { score: number; size?: number; label?: string }) {
  const radius = size / 2 - 4;
  const length = 2 * Math.PI * radius;
  return (
    <div className="relative grid shrink-0 place-items-center" style={{ width: size, height: size }} role="img" aria-label={`${label} ${score} out of 100`}>
      <svg width={size} height={size} className="absolute -rotate-90" aria-hidden>
        <circle cx={size / 2} cy={size / 2} r={radius} fill="none" stroke="var(--color-ink-600)" strokeWidth={4} />
        <circle cx={size / 2} cy={size / 2} r={radius} fill="none" stroke="#6d9a3f" strokeWidth={4} strokeLinecap="round"
          strokeDasharray={length} strokeDashoffset={length * (1 - score / 100)} />
      </svg>
      <span className="text-sm font-bold">{Math.round(score)}</span>
    </div>
  );
}
