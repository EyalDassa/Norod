from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from database import get_db
from models import AppSettings
from schemas import SettingsUpdate, SettingsResponse, TelegramTestRequest
from services import telegram_service
from services.brightdata_mcp import reset_mcp_client

router = APIRouter(prefix="/api/settings", tags=["settings"])

SETTINGS_KEYS = [
    "brightdata_api_token",
    "brightdata_web_unlocker_zone",
    "telegram_bot_token",
    "telegram_chat_id",
]


def get_effective_settings(db: Session) -> dict:
    """
    Returns effective settings: DB values override .env defaults.
    Falls back to environment / config if DB entry is missing.
    """
    from config import settings as app_cfg

    defaults = {
        "brightdata_api_token": app_cfg.brightdata_api_token,
        "brightdata_web_unlocker_zone": app_cfg.brightdata_web_unlocker_zone,
        "telegram_bot_token": app_cfg.telegram_bot_token,
        "telegram_chat_id": app_cfg.telegram_chat_id,
    }

    rows = db.query(AppSettings).filter(AppSettings.key.in_(SETTINGS_KEYS)).all()
    for row in rows:
        if row.value:
            defaults[row.key] = row.value

    return defaults


@router.get("", response_model=SettingsResponse)
def read_settings(db: Session = Depends(get_db)):
    eff = get_effective_settings(db)
    # Mask the tokens — return partial view for security
    return SettingsResponse(
        brightdata_api_token=_mask(eff["brightdata_api_token"]),
        brightdata_web_unlocker_zone=eff["brightdata_web_unlocker_zone"],
        telegram_bot_token=_mask(eff["telegram_bot_token"]),
        telegram_chat_id=eff["telegram_chat_id"],
    )


@router.get("/raw", response_model=SettingsResponse)
def read_settings_raw(db: Session = Depends(get_db)):
    """Return full unmasked settings (used internally by services)."""
    eff = get_effective_settings(db)
    return SettingsResponse(**eff)


@router.put("", response_model=SettingsResponse)
async def update_settings(body: SettingsUpdate, db: Session = Depends(get_db)):
    updates = body.model_dump(exclude_none=True)
    for key, value in updates.items():
        row = db.query(AppSettings).filter(AppSettings.key == key).first()
        if row:
            row.value = value
        else:
            db.add(AppSettings(key=key, value=value))
    db.commit()

    # Reset MCP client so it picks up new API token
    if "brightdata_api_token" in updates or "brightdata_web_unlocker_zone" in updates:
        await reset_mcp_client()

    eff = get_effective_settings(db)
    return SettingsResponse(
        brightdata_api_token=_mask(eff["brightdata_api_token"]),
        brightdata_web_unlocker_zone=eff["brightdata_web_unlocker_zone"],
        telegram_bot_token=_mask(eff["telegram_bot_token"]),
        telegram_chat_id=eff["telegram_chat_id"],
    )


@router.post("/brightdata/test")
async def test_brightdata(db: Session = Depends(get_db)):
    """
    Spin up a temporary MCP client with current credentials, scrape
    https://lumtest.com/myip.json via Web Unlocker, and return the result.
    This confirms the API token, zone, and Node/npx setup are all working.
    """
    from services.brightdata_mcp import BrightDataMCPClient

    eff = get_effective_settings(db)
    api_token = eff["brightdata_api_token"]
    zone = eff["brightdata_web_unlocker_zone"]

    if not api_token:
        raise HTTPException(status_code=400, detail="Bright Data API token is not configured.")
    if not zone:
        raise HTTPException(status_code=400, detail="Bright Data Web Unlocker zone name is not configured.")

    client = BrightDataMCPClient(api_token=api_token, web_unlocker_zone=zone)
    try:
        await client.connect()
        content = await client.scrape("https://lumtest.com/myip.json")
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Bright Data test failed: {e}")
    finally:
        await client.disconnect()

    if not content:
        raise HTTPException(status_code=502, detail="Bright Data returned an empty response. Check your zone and API token.")

    return {"success": True, "response": content[:500]}


@router.post("/telegram/test")
async def test_telegram(body: TelegramTestRequest, db: Session = Depends(get_db)):
    eff = get_effective_settings(db)
    bot_token = eff["telegram_bot_token"]
    chat_id = eff["telegram_chat_id"]

    if not bot_token or not chat_id:
        raise HTTPException(status_code=400, detail="Telegram bot token and chat ID must be configured first.")

    ok = await telegram_service.send_test_message(bot_token, chat_id, body.message)
    if not ok:
        raise HTTPException(status_code=502, detail="Failed to send Telegram message. Check your bot token and chat ID.")

    return {"success": True}


@router.post("/scrape/debug")
async def debug_scrape(body: dict, db: Session = Depends(get_db)):
    """
    Scrape any URL via Bright Data and return the raw markdown response.
    Use this to inspect what Bright Data actually returns for a given page.
    body: { "url": "https://..." }
    """
    from services.brightdata_mcp import BrightDataMCPClient

    url = (body or {}).get("url", "").strip()
    if not url:
        raise HTTPException(status_code=400, detail="url is required")

    eff = get_effective_settings(db)
    api_token = eff["brightdata_api_token"]
    zone = eff["brightdata_web_unlocker_zone"]

    if not api_token:
        raise HTTPException(status_code=400, detail="Bright Data API token is not configured.")

    client = BrightDataMCPClient(api_token=api_token, web_unlocker_zone=zone)
    try:
        await client.connect()
        content = await client.scrape(url)
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Scrape failed: {e}")
    finally:
        await client.disconnect()

    return {
        "url": url,
        "length": len(content),
        "content": content,          # full response
        "preview": content[:2000],   # first 2000 chars for quick inspection
    }


def _mask(value: str) -> str:
    """Show only the last 4 chars of a secret."""
    if not value or len(value) < 8:
        return value
    return "•" * (len(value) - 4) + value[-4:]
