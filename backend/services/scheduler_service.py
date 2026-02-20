"""
APScheduler-based background scheduler.

Manages scheduled search jobs — one per preference with schedule_type set.
Jobs are loaded from the DB at startup, and updated live when preferences change.
"""

import asyncio
import logging
from datetime import datetime, timezone

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger

logger = logging.getLogger(__name__)

scheduler = AsyncIOScheduler(timezone="Asia/Jerusalem")

# Injected at startup via init_scheduler()
_run_search_fn = None


def init_scheduler(run_search_fn):
    """
    Call this once at app startup, passing the async run_search coroutine function.
    Signature: async run_search_fn(preference_id: int, triggered_by: str)
    """
    global _run_search_fn
    _run_search_fn = run_search_fn


async def _job_wrapper(preference_id: int):
    """Wrapper so APScheduler can call async search logic."""
    if _run_search_fn is None:
        logger.error("Scheduler: run_search_fn not initialized")
        return
    try:
        logger.info(f"Scheduler: running search for preference {preference_id}")
        await _run_search_fn(preference_id=preference_id, triggered_by="schedule")
    except Exception as e:
        logger.error(f"Scheduler: error in job for preference {preference_id}: {e}")


def _job_id(preference_id: int) -> str:
    return f"pref_{preference_id}"


def schedule_preference(preference: object):
    """Add or replace the scheduler job for a preference model instance."""
    job_id = _job_id(preference.id)

    # Remove old job if exists
    if scheduler.get_job(job_id):
        scheduler.remove_job(job_id)

    if not preference.is_active or not preference.schedule_type:
        return

    if preference.schedule_type == "interval":
        minutes = preference.schedule_interval_min or 60
        trigger = IntervalTrigger(minutes=minutes)
        logger.info(f"Scheduling preference {preference.id} every {minutes} min")
    elif preference.schedule_type == "cron":
        cron_expr = preference.schedule_cron or "0 9 * * *"
        parts = cron_expr.split()
        if len(parts) == 5:
            trigger = CronTrigger(
                minute=parts[0],
                hour=parts[1],
                day=parts[2],
                month=parts[3],
                day_of_week=parts[4],
                timezone="Asia/Jerusalem",
            )
        else:
            logger.error(f"Invalid cron expression for preference {preference.id}: {cron_expr}")
            return
        logger.info(f"Scheduling preference {preference.id} with cron: {cron_expr}")
    else:
        return

    scheduler.add_job(
        _job_wrapper,
        trigger=trigger,
        id=job_id,
        args=[preference.id],
        replace_existing=True,
        misfire_grace_time=300,  # 5 min grace period
    )


def unschedule_preference(preference_id: int):
    """Remove the scheduled job for a preference."""
    job_id = _job_id(preference_id)
    if scheduler.get_job(job_id):
        scheduler.remove_job(job_id)
        logger.info(f"Removed schedule for preference {preference_id}")


def load_all_preferences(db_session):
    """Load all active scheduled preferences from DB and register jobs."""
    from models import Preference
    prefs = db_session.query(Preference).filter(
        Preference.is_active == True,
        Preference.schedule_type.isnot(None),
    ).all()
    for pref in prefs:
        schedule_preference(pref)
    logger.info(f"Loaded {len(prefs)} scheduled preferences.")
