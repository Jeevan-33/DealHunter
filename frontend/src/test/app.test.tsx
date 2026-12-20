import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import type { ReactNode } from "react";
import { MemoryRouter, Route, Routes, useLocation } from "react-router-dom";
import { describe, expect, it, vi } from "vitest";
import { AgentProgress } from "../components/AgentProgress";
import { ComparisonTable } from "../components/ComparisonTable";
import { AuthProvider } from "../context/auth";
import Auth from "../pages/Auth";
import Results from "../pages/Results";
import SearchPage from "../pages/SearchPage";

const json = (body: unknown, status = 200) => new Response(JSON.stringify(body), { status, headers: { "Content-Type": "application/json" } });

/** Routes "METHOD /path" to canned responses and records every call. */
function mockApi(routes: Record<string, () => Response>) {
  const calls: { key: string; body: any }[] = [];
  vi.stubGlobal("fetch", vi.fn(async (url: string, init?: RequestInit) => {
    const key = `${init?.method ?? "GET"} ${url.split("?")[0]}`;
    calls.push({ key, body: init?.body ? JSON.parse(String(init.body)) : undefined });
    return routes[key]?.() ?? json({ detail: `unmocked ${key}` }, 404);
  }));
  return calls;
}

const Where = () => <p data-testid="where">{useLocation().pathname + useLocation().search}</p>;

function show(ui: ReactNode, path: string, at: string) {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={client}>
      <MemoryRouter initialEntries={[at]}>
        <AuthProvider>
          <Routes><Route path={path} element={ui} /><Route path="*" element={<Where />} /></Routes>
        </AuthProvider>
      </MemoryRouter>
    </QueryClientProvider>,
  );
}

const requirements = {
  category: "laptop", budget_min: null, budget_max: 75000, currency: "INR", allow_over_budget: false,
  mandatory_specs: { ram_gb_min: 16 }, preferred_specs: { good_battery: true }, excluded_features: [],
  excluded_brands: [], preferred_brands: [], use_cases: ["coding"], priorities: [],
};

describe("search", () => {
  it("shows extracted requirements, lets the user edit them, then starts research", async () => {
    const calls = mockApi({
      "POST /api/shopping/parse": () => json({ requirements, steps: ["Search providers"], needs_clarification: false, clarification_questions: [], assumptions: [], parser: "rules" }),
      "POST /api/shopping/search": () => json({ search_id: 7, status: "queued" }, 202),
    });
    const user = userEvent.setup();
    show(<SearchPage />, "/search", "/search");
    await user.type(screen.getByLabelText("What are you looking for?"), "laptop under 75000");
    await user.click(screen.getByRole("button", { name: /analyse request/i }));
    const budget = await screen.findByLabelText("Maximum budget (₹)");
    expect(budget).toHaveValue(75000);
    await user.clear(budget);
    await user.type(budget, "60000");
    await user.click(screen.getByRole("button", { name: /start research/i }));
    expect(await screen.findByTestId("where")).toHaveTextContent("/search/7");
    expect(calls.at(-1)!.body.requirements.budget_max).toBe(60000);
  });
});

describe("results and comparison", () => {
  const item = (id: number, title: string) => ({
    product_id: id, title, brand: "Kestrel", category: "laptop", image_url: null, specs: { ram_gb: 16 }, listings: [],
    best_listing: null, price: 70000, pros: [], cons: [], badges: id === 1 ? ["Best Overall"] : [], rank: id,
    match_percent: 100, explanation: `Why ${title}`, score: { total: 70, confidence: "high", confidence_value: 1, components: {} },
  });

  it("selects two products and opens the comparison page", async () => {
    mockApi({
      "GET /api/shopping/search/3": () => json({ id: 3, query: "laptop", status: "completed", error: null,
        results: { plan: { requirements }, errors: [], ranked: [item(1, "Alpha"), item(2, "Beta")], rejected: [] } }),
      "GET /api/watchlist": () => json({ items: [], monitoring: { note: "" } }),
      "GET /api/agents/events/3": () => new Response('event: done\ndata: {"status":"completed"}\n\n'),
    });
    const user = userEvent.setup();
    show(<Results />, "/search/:id", "/search/3");
    const compare = await screen.findAllByRole("button", { name: "Compare" });
    await user.click(compare[0]);
    const floating = screen.getByText("1 of 4 selected").parentElement!;
    expect(floating.querySelector("button")).toBeDisabled();
    await user.click(screen.getByRole("button", { name: "Compare", pressed: false }));
    await user.click(screen.getByText("2 of 4 selected").parentElement!.querySelector("button")!);
    expect(await screen.findByTestId("where")).toHaveTextContent("/compare?ids=1,2&search=3");
  });

  it("highlights only the best cells and marks missing values", () => {
    render(
      <MemoryRouter>
        <ComparisonTable data={{ comparable: true, products: [1, 2].map((id) => ({ product_id: id, title: `P${id}`, brand: null, score: null, pros: [], cons: [], price: null })),
          rows: [{ label: "RAM", values: ["32 GB", "16 GB"], best: [0] }, { label: "GPU", values: ["RTX", null], best: [] }] }} />
      </MemoryRouter>,
    );
    expect(screen.getByText("32 GB").closest("td")).toHaveAttribute("data-best");
    expect(screen.getByText("16 GB").closest("td")).not.toHaveAttribute("data-best");
    expect(screen.getByText("Unavailable")).toBeInTheDocument();
  });
});

describe("agent progress", () => {
  const event = (id: number, agent: string, status: string, message = "m") => ({ id, agent, status, message, duration_ms: status === "completed" ? 20 : null, attempt: 1, created_at: "" });

  it("reflects backend events rather than a timer", () => {
    render(<AgentProgress finished={false} events={[event(1, "planner", "running"), event(2, "planner", "completed", "Understood"), event(3, "research", "running", "Searching")]} />);
    const rows = screen.getAllByRole("listitem");
    expect(rows[0]).toHaveAttribute("data-status", "completed");
    expect(rows[1]).toHaveAttribute("data-status", "running");
    expect(rows[2]).toHaveAttribute("data-status", "pending");
  });
});

describe("authentication form", () => {
  it("validates before calling the server and shows server errors", async () => {
    const calls = mockApi({ "POST /api/auth/login": () => json({ detail: "Incorrect email or password" }, 401) });
    const user = userEvent.setup();
    show(<Auth mode="login" />, "/login", "/login");
    await user.click(screen.getByRole("button", { name: "Log in" }));
    expect(screen.getByRole("alert")).toHaveTextContent("valid email");
    expect(calls).toHaveLength(0);
    await user.type(screen.getByLabelText("Email"), "a@b.com");
    await user.type(screen.getByLabelText("Password"), "wrong");
    await user.click(screen.getByRole("button", { name: "Log in" }));
    await waitFor(() => expect(screen.getByRole("alert")).toHaveTextContent("Incorrect email or password"));
  });
});
