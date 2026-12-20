"""FastAPI application factory."""
import logging
from concurrent.futures import ThreadPoolExecutor
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from .api import account, auth, compare, products, shopping
from .config import Settings, get_settings
from .database import SessionLocal, get_db
from .models import ShoppingSearch
from .providers import all_providers
from .scheduler.jobs import start_scheduler
from .workflows.shopping_graph import ShoppingWorkflow

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logging.getLogger("httpx").setLevel(logging.WARNING)  # request URLs can contain API keys
log = logging.getLogger("dealhunter")


def create_app(settings: Settings | None = None, *, workflow: ShoppingWorkflow | None = None,
               background: bool = True) -> FastAPI:
    settings = settings or get_settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        scheduler = None
        if background:
            try:
                # Searches left "running" by a previous process can never finish.
                with SessionLocal() as db:
                    stale = db.scalars(select(ShoppingSearch).where(ShoppingSearch.status.in_(["queued", "running"])))
                    for search in stale:
                        search.status, search.error = "failed", "Interrupted by a server restart."
                    db.commit()
            except Exception:
                log.error("Database not ready. Run 'alembic upgrade head' first.")
            if settings.scheduler_enabled:
                scheduler = start_scheduler(settings)
        log.info("DealHunter started in %s mode", "DEMO" if settings.demo_mode else "LIVE")
        yield
        if scheduler:
            scheduler.shutdown(wait=False)
        if app.state.executor:
            app.state.executor.shutdown(wait=False, cancel_futures=True)

    app = FastAPI(title="DealHunter API", version="1.0.0", lifespan=lifespan)
    app.state.settings = settings
    app.state.workflow = workflow or ShoppingWorkflow(SessionLocal, settings)
    app.state.executor = ThreadPoolExecutor(max_workers=4, thread_name_prefix="agents") if background else None
    app.add_middleware(
        CORSMiddleware, allow_origins=settings.cors_origin_list, allow_methods=["*"],
        allow_headers=["Authorization", "Content-Type"],
    )
    for module in (auth, shopping, compare, products, account):
        app.include_router(module.router)

    @app.get("/api/health", tags=["health"])
    def health(db: Session = Depends(get_db)):
        try:
            db.execute(text("SELECT 1 FROM users LIMIT 1"))
            database = "ok"
        except Exception:
            database = "unavailable"
        return {
            "status": "ok" if database == "ok" else "degraded",
            "database": database,
            "database_engine": db.get_bind().dialect.name,
            "demo_mode": settings.demo_mode,
            "llm": {"available": app.state.workflow.llm.available(), "model": settings.ollama_model},
            "providers": [
                {"name": p.name, "data_mode": p.data_mode, "configured": p.is_configured(),
                 "active": p.is_configured() and (p.data_mode == "demo") == settings.demo_mode}
                for p in all_providers(settings)
            ],
        }

    return app


app = create_app()
