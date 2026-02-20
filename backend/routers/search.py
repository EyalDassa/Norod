import logging
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session

from database import get_db
from models import Preference, SearchRun
from schemas import SearchRequest, SearchRunResponse
from services import brightdata_mcp, yad2_scraper, deduplication, telegram_service
from config import settings as app_settings

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/search", tags=["search"])


async def run_search(preference_id: int, triggered_by: str = "manual", send_telegram: bool = False):
    """
    Core search logic. Called by the API endpoint (live) and the scheduler (scheduled).
    Creates a SearchRun record, scrapes yad2, deduplicates, stores results.
    """
    from database import SessionLocal
    db = SessionLocal()
    try:
        pref = db.query(Preference).filter(Preference.id == preference_id).first()
        if not pref:
            logger.error(f"run_search: preference {preference_id} not found")
            return None

        run = SearchRun(
            preference_id=preference_id,
            triggered_by=triggered_by,
            status="running",
        )
        db.add(run)
        db.commit()
        db.refresh(run)
        run_id = run.id

        try:
            # Get current settings (may have been updated via UI)
            from routers.settings import get_effective_settings
            eff = get_effective_settings(db)

            mcp_client = brightdata_mcp.get_mcp_client(
                api_token=eff["brightdata_api_token"],
                web_unlocker_zone=eff["brightdata_web_unlocker_zone"],
            )

            pref_dict = {
                "cities": pref.cities or [],
                "neighborhoods": pref.neighborhoods or [],
                "min_price": pref.min_price,
                "max_price": pref.max_price,
                "min_rooms": pref.min_rooms,
                "max_rooms": pref.max_rooms,
                "min_size": pref.min_size,
                "max_size": pref.max_size,
                "has_parking": pref.has_parking,
                "has_elevator": pref.has_elevator,
                "pet_friendly": pref.pet_friendly,
                "min_floor": pref.min_floor,
            }

            apartments = await yad2_scraper.scrape_apartments(mcp_client, pref_dict)
            new_apts, changed_apts, existing_apts = deduplication.process_results(db, preference_id, apartments)

            all_results = new_apts + changed_apts + existing_apts

            run.total_found = len(apartments)
            run.new_count = len(new_apts)
            run.changed_count = len(changed_apts)
            run.status = "done"
            run.completed_at = datetime.now(timezone.utc)
            run.results = all_results
            db.commit()

            # Send Telegram notification for new + changed (or all scheduled)
            notify_apts = new_apts + changed_apts
            if notify_apts and (send_telegram or triggered_by == "schedule"):
                bot_token = eff["telegram_bot_token"]
                chat_id = eff["telegram_chat_id"]
                if bot_token and chat_id:
                    await telegram_service.send_apartments(
                        bot_token=bot_token,
                        chat_id=chat_id,
                        apartments=notify_apts,
                        preference_name=pref.name,
                        run_summary={
                            "new_count": len(new_apts),
                            "changed_count": len(changed_apts),
                            "preference_name": pref.name,
                        },
                    )

            return run_id

        except Exception as e:
            logger.exception(f"Search failed for preference {preference_id}: {e}")
            run.status = "error"
            run.error_message = str(e)
            run.completed_at = datetime.now(timezone.utc)
            db.commit()
            return run_id

    finally:
        db.close()


@router.post("/{preference_id}", response_model=SearchRunResponse)
async def start_search(
    preference_id: int,
    body: SearchRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    """Start a live search for a preference. Returns immediately with a run ID to poll."""
    pref = db.query(Preference).filter(Preference.id == preference_id).first()
    if not pref:
        raise HTTPException(status_code=404, detail="Preference not found")

    # Create the run record immediately so the client can poll it
    run = SearchRun(
        preference_id=preference_id,
        triggered_by="manual",
        status="running",
    )
    db.add(run)
    db.commit()
    db.refresh(run)
    run_id = run.id

    # Run the actual search in the background
    background_tasks.add_task(
        _run_search_background,
        run_id=run_id,
        preference_id=preference_id,
        send_telegram=body.send_telegram,
    )

    return run


async def _run_search_background(run_id: int, preference_id: int, send_telegram: bool):
    """Background task that updates the existing SearchRun record."""
    from database import SessionLocal
    db = SessionLocal()
    try:
        run = db.query(SearchRun).filter(SearchRun.id == run_id).first()
        pref = db.query(Preference).filter(Preference.id == preference_id).first()
        if not run or not pref:
            return

        try:
            from routers.settings import get_effective_settings
            eff = get_effective_settings(db)

            mcp_client = brightdata_mcp.get_mcp_client(
                api_token=eff["brightdata_api_token"],
                web_unlocker_zone=eff["brightdata_web_unlocker_zone"],
            )

            pref_dict = {
                "cities": pref.cities or [],
                "neighborhoods": pref.neighborhoods or [],
                "min_price": pref.min_price,
                "max_price": pref.max_price,
                "min_rooms": pref.min_rooms,
                "max_rooms": pref.max_rooms,
                "min_size": pref.min_size,
                "max_size": pref.max_size,
                "has_parking": pref.has_parking,
                "has_elevator": pref.has_elevator,
                "pet_friendly": pref.pet_friendly,
                "min_floor": pref.min_floor,
            }

            apartments = await yad2_scraper.scrape_apartments(mcp_client, pref_dict)
            new_apts, changed_apts, existing_apts = deduplication.process_results(db, preference_id, apartments)
            all_results = new_apts + changed_apts + existing_apts

            run.total_found = len(apartments)
            run.new_count = len(new_apts)
            run.changed_count = len(changed_apts)
            run.status = "done"
            run.completed_at = datetime.now(timezone.utc)
            run.results = all_results
            db.commit()

            notify_apts = new_apts + changed_apts
            if notify_apts and send_telegram:
                bot_token = eff["telegram_bot_token"]
                chat_id = eff["telegram_chat_id"]
                if bot_token and chat_id:
                    await telegram_service.send_apartments(
                        bot_token=bot_token,
                        chat_id=chat_id,
                        apartments=notify_apts,
                        preference_name=pref.name,
                        run_summary={
                            "new_count": len(new_apts),
                            "changed_count": len(changed_apts),
                            "preference_name": pref.name,
                        },
                    )

        except Exception as e:
            logger.exception(f"Background search failed: {e}")
            run.status = "error"
            run.error_message = str(e)
            run.completed_at = datetime.now(timezone.utc)
            db.commit()
    finally:
        db.close()


@router.get("/run/{run_id}", response_model=SearchRunResponse)
def get_search_run(run_id: int, db: Session = Depends(get_db)):
    """Poll for the status and results of a search run."""
    run = db.query(SearchRun).filter(SearchRun.id == run_id).first()
    if not run:
        raise HTTPException(status_code=404, detail="Search run not found")

    response = SearchRunResponse.model_validate(run)
    if run.preference:
        response.preference_name = run.preference.name
    return response


@router.get("/history/all", response_model=list[SearchRunResponse])
def get_search_history(limit: int = 50, db: Session = Depends(get_db)):
    """Return recent search runs across all preferences."""
    runs = (
        db.query(SearchRun)
        .order_by(SearchRun.started_at.desc())
        .limit(limit)
        .all()
    )
    results = []
    for run in runs:
        r = SearchRunResponse.model_validate(run)
        if run.preference:
            r.preference_name = run.preference.name
        # Don't include full results in history list (too heavy)
        r.results = []
        results.append(r)
    return results
