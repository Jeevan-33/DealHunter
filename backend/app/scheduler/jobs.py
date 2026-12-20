"""Periodic price checks. Runs only while the API process is running."""
import logging

from apscheduler.schedulers.background import BackgroundScheduler

from ..config import Settings
from ..database import SessionLocal
from ..services.pricing import run_price_check

log = logging.getLogger(__name__)


def start_scheduler(settings: Settings) -> BackgroundScheduler:
    def job():
        with SessionLocal() as db:
            log.info("Price check: %s", run_price_check(db, settings))

    scheduler = BackgroundScheduler(timezone="UTC")
    scheduler.add_job(job, "interval", minutes=max(15, settings.price_check_interval_minutes),
                      id="price-check", max_instances=1, coalesce=True)
    scheduler.start()
    return scheduler
