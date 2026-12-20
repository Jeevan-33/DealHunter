"""Search lifecycle and live agent progress (Server-Sent Events)."""
import asyncio
import json

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import StreamingResponse
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..agents.planner import make_plan
from ..config import Settings
from ..database import get_db
from ..models import AgentEvent, ShoppingSearch, User
from ..schemas.api import Page, ParseIn, SearchCreated, SearchIn, SearchOut, SearchSummary
from ..schemas.requirements import ResearchPlan
from ..utils.security import get_current_user, limiter
from ..utils.time import iso
from ..workflows.shopping_graph import AGENT_ORDER, ShoppingWorkflow
from .deps import executor_dep, settings_dep, workflow_dep

router = APIRouter(tags=["shopping"])
FINISHED = {"completed", "failed", "no_results", "needs_clarification"}


def _owned(db: Session, search_id: int, user: User) -> ShoppingSearch:
    search = db.get(ShoppingSearch, search_id)
    # 404 rather than 403 so other users' ids are not revealed.
    if search is None or search.user_id != user.id:
        raise HTTPException(404, "Search not found")
    return search


def _limit(user: User, settings: Settings) -> None:
    limiter.check(f"search:{user.id}", settings.search_rate_limit_per_minute)


@router.post("/api/shopping/parse", response_model=ResearchPlan)
def parse(body: ParseIn, user: User = Depends(get_current_user), settings: Settings = Depends(settings_dep),
          workflow: ShoppingWorkflow = Depends(workflow_dep)):
    """Run only the Planner so the user can edit requirements before research."""
    _limit(user, settings)
    return make_plan(body.query, workflow.llm)


@router.post("/api/shopping/search", response_model=SearchCreated, status_code=202)
def search(body: SearchIn, user: User = Depends(get_current_user), db: Session = Depends(get_db),
           settings: Settings = Depends(settings_dep), workflow: ShoppingWorkflow = Depends(workflow_dep),
           executor=Depends(executor_dep)):
    _limit(user, settings)
    record = ShoppingSearch(user_id=user.id, query=body.query, status="queued")
    db.add(record)
    db.commit()
    args = (record.id, user.id, body.query, body.requirements, body.importance)
    if executor is None:  # synchronous mode (tests)
        status = workflow.run(*args)
    else:
        executor.submit(workflow.run, *args)
        status = "queued"
    return SearchCreated(search_id=record.id, status=status)


@router.get("/api/shopping/history", response_model=Page)
def history(limit: int = Query(20, ge=1, le=100), offset: int = Query(0, ge=0),
            user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    where = ShoppingSearch.user_id == user.id
    total = db.scalar(select(func.count()).select_from(ShoppingSearch).where(where))
    rows = db.scalars(select(ShoppingSearch).where(where)
                      .order_by(ShoppingSearch.created_at.desc(), ShoppingSearch.id.desc())
                      .limit(limit).offset(offset))
    items = []
    for s in rows:
        top = ((s.results or {}).get("ranked") or [None])[0]
        items.append(SearchSummary(id=s.id, query=s.query, status=s.status, created_at=iso(s.created_at),
                                   top_title=top["title"] if top else None,
                                   top_score=top["score"]["total"] if top else None))
    return Page(items=items, total=total, limit=limit, offset=offset)


@router.get("/api/shopping/search/{search_id}", response_model=SearchOut)
def get_search(search_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    s = _owned(db, search_id, user)
    return SearchOut(id=s.id, query=s.query, status=s.status, parsed_requirements=s.parsed_requirements,
                     results=s.results, error=s.error, created_at=iso(s.created_at))


def _event(e: AgentEvent) -> dict:
    return {"id": e.id, "agent": e.agent, "status": e.status, "message": e.message,
            "duration_ms": e.duration_ms, "attempt": e.attempt, "created_at": iso(e.created_at)}


@router.get("/api/agents/status/{search_id}")
def agent_status(search_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    search = _owned(db, search_id, user)
    agents = {name: {"agent": name, "status": "pending", "message": None, "duration_ms": None, "retries": 0}
              for name in AGENT_ORDER}
    for e in db.scalars(select(AgentEvent).where(AgentEvent.shopping_search_id == search_id).order_by(AgentEvent.id)):
        agent = agents.get(e.agent)
        if not agent:
            continue
        if e.status == "retry":
            agent["retries"] += 1
        if e.status in ("running", "completed", "failed"):
            agent["status"] = e.status
            agent["duration_ms"] = e.duration_ms
        agent["message"] = e.message
    if search.status in FINISHED:
        for agent in agents.values():
            if agent["status"] == "pending":
                agent["status"] = "skipped"
    return {"search_id": search_id, "status": search.status, "agents": list(agents.values())}


@router.get("/api/agents/events/{search_id}")
async def agent_events(search_id: int, request: Request, after: int = Query(0, ge=0),
                       user: User = Depends(get_current_user), db: Session = Depends(get_db),
                       workflow: ShoppingWorkflow = Depends(workflow_dep)):
    """SSE stream of real execution events recorded by the workflow."""
    _owned(db, search_id, user)
    db.close()

    def read(last_id: int):
        with workflow.session_factory() as session:
            status = session.get(ShoppingSearch, search_id).status
            rows = session.scalars(select(AgentEvent).where(
                AgentEvent.shopping_search_id == search_id, AgentEvent.id > last_id).order_by(AgentEvent.id))
            return status, [_event(e) for e in rows]

    async def stream():
        last_id, idle = after, 0
        while not await request.is_disconnected():
            status, events = await asyncio.to_thread(read, last_id)
            for event in events:
                last_id = event["id"]
                yield f"id: {last_id}\nevent: agent\ndata: {json.dumps(event)}\n\n"
            finished = status in FINISHED and any(e["agent"] == "workflow" for e in events)
            idle = 0 if events else idle + 1
            if finished or (status in FINISHED and not events) or idle > 750:
                yield f"event: done\ndata: {json.dumps({'status': status})}\n\n"
                return
            if idle and idle % 40 == 0:
                yield ": keep-alive\n\n"
            await asyncio.sleep(0.25)

    return StreamingResponse(stream(), media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})
