"""The LangGraph pipeline, execution tracing and the runner."""
import logging
import time
from collections.abc import Callable

from langgraph.graph import END, START, StateGraph
from sqlalchemy.orm import Session

from ..agents import decision_agent
from ..agents.comparator import add_pros_cons, evaluate_candidate
from ..agents.planner import make_plan
from ..agents.preference_agent import load_preferences, preference_score
from ..agents.researcher import research
from ..agents.review_agent import analyze_reviews
from ..agents.trust_agent import assess
from ..config import Settings
from ..models import AgentEvent, Recommendation, ShoppingSearch
from ..providers import ProductProvider, active_providers
from ..schemas.requirements import Importance, Requirements
from ..services.cache import Cache
from ..services.catalog import load_products, product_dict, review_dict, upsert_products
from ..services.llm import LLMService
from ..services.normalize import normalize_and_deduplicate
from .state import ShoppingState

log = logging.getLogger(__name__)

AGENT_ORDER = ["planner", "research", "normalization", "comparison", "review", "trust", "preference",
               "decision", "save"]
WORKFLOW_DEADLINE_SECONDS = 180


class ShoppingWorkflow:
    def __init__(
        self,
        session_factory: Callable[[], Session],
        settings: Settings,
        *,
        providers: list[ProductProvider] | None = None,
        llm: LLMService | None = None,
        cache: Cache | None = None,
    ):
        self.session_factory = session_factory
        self.settings = settings
        self.providers = providers
        self.llm = llm or LLMService(settings)
        self.cache = cache or Cache(settings)
        self.graph = self._build()

    # ---------------------------------------------------------------- tracing
    def emit(self, search_id: int, agent: str, status: str, message: str,
             duration_ms: int | None = None, attempt: int = 1) -> None:
        with self.session_factory() as db:
            db.add(AgentEvent(shopping_search_id=search_id, agent=agent, status=status, message=message[:1000],
                              duration_ms=duration_ms, attempt=attempt))
            db.commit()

    def _traced(self, agent: str, start_message: str, fn):
        def node(state: ShoppingState) -> dict:
            if time.monotonic() > self._deadlines[state["search_id"]]:
                raise TimeoutError("Workflow time limit exceeded")
            self.emit(state["search_id"], agent, "running", start_message)
            began = time.perf_counter()
            report = lambda status, message, attempt=1: self.emit(  # noqa: E731
                state["search_id"], agent, status, message, attempt=attempt)
            try:
                update, summary = fn(state, report)
            except Exception as exc:
                self.emit(state["search_id"], agent, "failed", f"{type(exc).__name__}: could not complete",
                          int((time.perf_counter() - began) * 1000))
                raise
            self.emit(state["search_id"], agent, "completed", summary, int((time.perf_counter() - began) * 1000))
            return update

        return node

    # ---------------------------------------------------------------- nodes
    def _planner(self, state, report):
        plan = make_plan(state["query"], self.llm, state.get("override"))
        plan.requirements.allow_unverified = not self.settings.demo_mode
        with self.session_factory() as db:
            search = db.get(ShoppingSearch, state["search_id"])
            search.parsed_requirements = plan.requirements.model_dump()
            db.commit()
        if plan.needs_clarification:
            return {"plan": plan, "status": "needs_clarification"}, "Needs clarification before research"
        req = plan.requirements
        summary = f"Understood: {req.category}" + (f", budget up to {req.budget_max:,.0f}" if req.budget_max else "")
        return {"plan": plan}, f"{summary} ({plan.parser})"

    def _research(self, state, report):
        providers = self.providers if self.providers is not None else active_providers(self.settings)
        listings, errors = research(
            providers, state["plan"].requirements, cache=self.cache,
            max_retries=self.settings.provider_max_retries, report=report,
        )
        update = {"raw_listings": listings, "errors": state.get("errors", []) + errors}
        if not listings:
            update["status"] = "failed" if errors else "no_results"
        return update, f"Collected {len(listings)} listings from {len(providers)} provider(s)"

    def _normalization(self, state, report):
        normalized = normalize_and_deduplicate(state["raw_listings"])
        with self.session_factory() as db:
            ids = upsert_products(db, normalized)
        notes = {pid: n.inconsistencies for pid, n in zip(ids, normalized)}
        merged = len(state["raw_listings"]) - len(normalized)
        return ({"normalized": normalized, "product_ids": ids, "inconsistencies": notes},
                f"{len(normalized)} unique products ({merged} duplicate/extra listings merged)")

    def _comparison(self, state, report):
        req = state["plan"].requirements
        current = {n.external_id for n in state["normalized"]}
        candidates = []
        with self.session_factory() as db:
            for product in load_products(db, state["product_ids"]):
                data = product_dict(product)
                # Only listings seen by an active data mode take part.
                mode = "demo" if self.settings.demo_mode else "live"
                data["listings"] = [x for x in data["listings"] if x["data_mode"] == mode]
                data["reviews"] = [review_dict(r) for r in product.reviews if r.data_mode == mode]
                data["inconsistencies"] = state["inconsistencies"].get(product.id, [])
                if product.external_product_id in current:
                    candidates.append(evaluate_candidate(data, req))
        add_pros_cons(candidates, req)
        eligible = sum(c["eligible"] for c in candidates)
        return ({"candidates": candidates},
                f"{eligible} of {len(candidates)} products meet every hard requirement")

    def _review(self, state, report):
        candidates = state["candidates"]
        for c in candidates:
            c["review"] = analyze_reviews(c["reviews"], c["listings"])
        weak = sum(not c["review"]["sufficient"] for c in candidates)
        return {"candidates": candidates}, f"Reviews analysed; {weak} product(s) have insufficient review evidence"

    def _trust(self, state, report):
        candidates = state["candidates"]
        for c in candidates:
            c["trust"] = assess(c)
        flagged = sum(bool([w for w in c["trust"]["warnings"] if not w.startswith("Demo data")]) for c in candidates)
        return {"candidates": candidates}, f"Reliability evidence checked; {flagged} product(s) carry warnings"

    def _preference(self, state, report):
        with self.session_factory() as db:
            prefs = load_preferences(db, state["user_id"])
        candidates = state["candidates"]
        for c in candidates:
            c["preference_score"], c["preference_notes"] = preference_score(c, prefs, state["plan"].requirements)
        enabled = prefs["personalization_enabled"]
        used = sum(c["preference_score"] is not None for c in candidates)
        message = ("Personalisation is disabled" if not enabled
                   else f"Preferences applied to {used} product(s)" if used else "No saved preferences apply")
        return {"candidates": candidates, "preferences": prefs}, message

    def _decision(self, state, report):
        prefs = state["preferences"]
        importance = state.get("importance")
        if importance is None:
            saved = prefs["importance"] if prefs["personalization_enabled"] else {}
            importance = Importance(**saved)
        decision = decision_agent.decide(state["candidates"], state["plan"].requirements, importance, self.llm)
        decision["importance"] = importance.model_dump()
        ranked = decision["ranked"]
        message = (f"Recommending {ranked[0]['title']} ({ranked[0]['score']['total']:.1f}/100), verified"
                   if ranked else "No product satisfies every requirement")
        return {"decision": decision}, message

    def _save(self, state, report):
        status = state.get("status", "running")
        plan = state["plan"]
        decision = state.get("decision") or {}
        if status == "running":
            status = "completed" if decision.get("ranked") else "no_results"
        for group in ("ranked",):
            for c in decision.get(group, []):
                c.pop("attributes", None)
        result = {
            "plan": plan.model_dump(),
            "data_mode": "demo" if self.settings.demo_mode else "live",
            "llm_used": self.llm.available(),
            "errors": state.get("errors", []),
            **decision,
        }
        with self.session_factory() as db:
            search = db.get(ShoppingSearch, state["search_id"])
            search.results, search.status = result, status
            search.error = "; ".join(state.get("errors", [])) or None
            for c in decision.get("ranked", []):
                db.add(Recommendation(
                    user_id=state["user_id"], shopping_search_id=search.id, product_id=c["product_id"],
                    score=c["score"]["total"], score_breakdown=c["score"], explanation=c["explanation"]))
            db.commit()
        return {"result": result, "status": status}, f"Saved {len(decision.get('ranked', []))} recommendation(s)"

    # ---------------------------------------------------------------- graph
    def _build(self):
        self._deadlines: dict[int, float] = {}
        graph = StateGraph(ShoppingState)
        nodes = [
            ("planner", "Reading your request", self._planner),
            ("research", "Searching product providers", self._research),
            ("normalization", "Normalising and de-duplicating", self._normalization),
            ("comparison", "Comparing specifications", self._comparison),
            ("review", "Analysing review evidence", self._review),
            ("trust", "Checking source reliability", self._trust),
            ("preference", "Applying your preferences", self._preference),
            ("decision", "Scoring, ranking and verifying", self._decision),
            ("save", "Saving results", self._save),
        ]
        # Node names get a suffix so they never collide with state keys.
        for name, message, fn in nodes:
            graph.add_node(f"{name}_node", self._traced(name, message, fn))
        graph.add_edge(START, "planner_node")
        graph.add_conditional_edges(
            "planner_node",
            lambda s: "save_node" if s.get("status") == "needs_clarification" else "research_node",
            ["save_node", "research_node"],
        )
        graph.add_conditional_edges(
            "research_node",
            lambda s: "save_node" if s.get("status") in ("failed", "no_results") else "normalization_node",
            ["save_node", "normalization_node"],
        )
        order = ["normalization", "comparison", "review", "trust", "preference", "decision", "save"]
        for a, b in zip(order, order[1:]):
            graph.add_edge(f"{a}_node", f"{b}_node")
        graph.add_edge("save_node", END)
        return graph.compile()

    def run(self, search_id: int, user_id: int, query: str, override: Requirements | None = None,
            importance: Importance | None = None) -> str:
        self._deadlines[search_id] = time.monotonic() + WORKFLOW_DEADLINE_SECONDS
        try:
            with self.session_factory() as db:
                db.get(ShoppingSearch, search_id).status = "running"
                db.commit()
            final = self.graph.invoke(
                {"search_id": search_id, "user_id": user_id, "query": query, "override": override,
                 "importance": importance, "status": "running", "errors": []},
                {"recursion_limit": self.settings.agent_max_steps},
            )
            status = final.get("status", "completed")
            self.emit(search_id, "workflow", status, f"Workflow finished: {status.replace('_', ' ')}")
            return status
        except Exception as exc:
            log.exception("Workflow failed for search %s", search_id)
            message = str(exc) if isinstance(exc, TimeoutError) else "The research workflow failed. Please retry."
            with self.session_factory() as db:
                search = db.get(ShoppingSearch, search_id)
                if search:
                    search.status, search.error = "failed", message
                    db.commit()
            self.emit(search_id, "workflow", "failed", message)
            return "failed"
        finally:
            self._deadlines.pop(search_id, None)
