import { ArrowRight, Camera, Headphones, Laptop, Monitor, Search, ShieldCheck, Smartphone, Tag, ToyBrick } from "lucide-react";
import { useState, type FormEvent } from "react";
import { Link, useNavigate } from "react-router-dom";
import { DemoBanner, Logo, buttonClass } from "../components/ui";
import { useAuth } from "../context/auth";
import { useHealth } from "../hooks";

const CATEGORIES = [
  [Laptop, "Laptops", "Best laptop under 75k with 16GB RAM"],
  [Smartphone, "Phones", "Best smartphone under 30,000 with a good camera"],
  [Headphones, "Headphones", "Noise cancelling headphones around 8,000"],
  [Monitor, "Monitors", "QHD monitor under 25,000 for coding"],
] as const;

const STEPS = [
  [Search, "Tell us what you want", "Type it the way you would say it, such as “laptop under 75k for coding”."],
  [ShieldCheck, "We check the listings", "Real shop listings are compared, and accessories and used items are filtered out."],
  [Tag, "Pick the best price", "See the options side by side and open the store that suits you."],
] as const;

export default function Landing() {
  const { user } = useAuth();
  const health = useHealth();
  const navigate = useNavigate();
  const [query, setQuery] = useState("");

  const start = (text: string) => {
    // Kept so the search is still filled in after signing up or logging in.
    if (text.trim()) sessionStorage.setItem("dealhunter.draft", text.trim());
    navigate(user ? "/search" : "/register", user ? { state: { query: text.trim() } } : { state: { from: "/search" } });
  };
  const submit = (event: FormEvent) => { event.preventDefault(); start(query); };

  return (
    <>
      {health.data?.demo_mode && <DemoBanner />}
      <header className="bg-navy text-white">
        <div className="mx-auto flex max-w-6xl items-center justify-between gap-4 px-4 py-4">
          <Logo />
          <nav className="hidden gap-8 text-sm text-white/80 md:flex" aria-label="Page">
            <a href="#categories" className="hover:text-white">Categories</a>
            <a href="#how" className="hover:text-white">How it works</a>
            <Link to={user ? "/prices" : "/register"} className="hover:text-white">Compare prices</Link>
          </nav>
          <Link to={user ? "/dashboard" : "/login"} className="rounded-full bg-white px-5 py-2 text-sm font-medium text-navy hover:bg-leaf">
            {user ? "Dashboard" : "Log in"}
          </Link>
        </div>
      </header>

      <main>
        <section className="bg-linear-to-br from-white to-ink-700">
          <div className="rise mx-auto grid max-w-6xl grid-cols-1 items-center gap-10 px-4 py-16 lg:grid-cols-[1.15fr_1fr] lg:py-24">
            <div>
              <p className="inline-block rounded-full bg-ink-600/70 px-4 py-1.5 text-sm text-slate-300">Smart price finder</p>
              <h1 className="mt-5 text-4xl font-extrabold leading-tight tracking-tight sm:text-6xl">
                Find the right product at the <span className="accent-text">best price</span>
              </h1>
              <p className="mt-5 max-w-xl text-lg text-slate-400">
                Search in plain words, or upload a photo and compare what different online stores charge for it.
              </p>
              <form onSubmit={submit} className="card mt-8 flex max-w-xl flex-col gap-2 p-2 sm:flex-row sm:rounded-full">
                <input className="min-w-0 flex-1 rounded-full bg-transparent px-5 py-3 text-sm outline-none focus-visible:outline-2"
                  aria-label="What do you want to buy?" value={query} onChange={(e) => setQuery(e.target.value)} placeholder="What do you want to buy?" />
                <button type="submit" className={buttonClass.primary}><Search className="size-4" aria-hidden />Search</button>
              </form>
              <div className="mt-4 flex flex-wrap items-center gap-3">
                <Link to={user ? "/prices" : "/register"} state={user ? undefined : { from: "/prices" }} className={buttonClass.secondary}>
                  <Camera className="size-4" aria-hidden />Search by photo
                </Link>
                <span className="text-xs text-slate-500">Free to use</span>
              </div>
            </div>

            <div className="card hidden p-5 lg:block" aria-label="Example price comparison">
              <div className="flex items-center gap-3">
                <span className="grid size-14 place-items-center rounded-2xl bg-ink-700"><ToyBrick className="size-7 text-violet-300" aria-hidden /></span>
                <div><p className="font-semibold">Remote control car</p><p className="text-xs text-slate-500">Illustration, not live prices</p></div>
              </div>
              <ul className="mt-4 space-y-2">
                {[["Store A", "₹899", true], ["Store B", "₹1,049", false], ["Store C", "₹1,199", false]].map(([store, price, best]) => (
                  <li key={String(store)} className={`flex items-center justify-between rounded-2xl border px-4 py-3 text-sm ${best ? "border-violet-500 bg-violet-500/10" : "border-ink-600"}`}>
                    <span>{store}{best && <span className="ml-2 rounded-full bg-violet-600 px-2 py-0.5 text-[11px] text-white">Lowest</span>}</span>
                    <span className="font-bold">{price}</span>
                  </li>
                ))}
              </ul>
            </div>
          </div>
        </section>

        <section id="categories" className="mx-auto max-w-6xl px-4 py-16">
          <h2 className="text-3xl font-bold">Explore by <span className="accent-text">category</span></h2>
          <p className="mt-2 text-sm text-slate-400">Tap one to start with a ready-made search.</p>
          <div className="mt-6 grid grid-cols-2 gap-4 lg:grid-cols-4">
            {CATEGORIES.map(([Icon, name, example]) => (
              <button key={name} type="button" onClick={() => start(example)} className="card group p-6 text-left hover:-translate-y-1 hover:border-violet-500">
                <Icon className="size-8 text-violet-300" aria-hidden />
                <span className="mt-4 flex items-center justify-between font-semibold">{name}<ArrowRight className="size-4 text-slate-500 group-hover:text-violet-300" aria-hidden /></span>
                <span className="mt-1 block text-xs text-slate-500">{example}</span>
              </button>
            ))}
          </div>
        </section>

        <section id="how" className="bg-white py-16">
          <div className="mx-auto max-w-6xl px-4">
            <h2 className="text-center text-3xl font-bold">How it <span className="accent-text">works</span></h2>
            <ol className="mt-8 grid grid-cols-1 gap-4 md:grid-cols-3">
              {STEPS.map(([Icon, title, text], i) => (
                <li key={title} className="card p-6">
                  <span className="grid size-12 place-items-center rounded-full bg-navy text-white"><Icon className="size-5" aria-hidden /></span>
                  <h3 className="mt-4 font-semibold">{i + 1}. {title}</h3>
                  <p className="mt-1.5 text-sm text-slate-400">{text}</p>
                </li>
              ))}
            </ol>
          </div>
        </section>
      </main>
      <footer className="bg-navy px-4 py-8 text-center text-xs text-white/70">
        DealHunter · Recommendations are decision support, not a guarantee. Always confirm price and warranty with the seller.
      </footer>
    </>
  );
}
