"""
Telegram notification service.

Sends formatted apartment cards to the configured Telegram chat.
Each apartment gets its own message (with image if available).
"""

import logging
from typing import Optional

from telegram import Bot, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.constants import ParseMode
from telegram.error import TelegramError

logger = logging.getLogger(__name__)

MAX_APARTMENTS_PER_RUN = 15  # Avoid flooding


def _format_amenities(apt: dict) -> str:
    parts = []
    if apt.get("has_parking"):
        parts.append("🚗 Parking")
    if apt.get("has_elevator"):
        parts.append("🛗 Elevator")
    if apt.get("pet_friendly"):
        parts.append("🐾 Pets OK")
    return " | ".join(parts) if parts else ""


def _format_changes(changes: dict) -> str:
    if not changes:
        return ""
    lines = ["📊 *What changed:*"]
    field_labels = {
        "price": "Price",
        "rooms": "Rooms",
        "size_sqm": "Size (sqm)",
        "floor": "Floor",
        "description": "Description",
        "has_parking": "Parking",
        "has_elevator": "Elevator",
        "pet_friendly": "Pet-friendly",
    }
    for field, vals in changes.items():
        label = field_labels.get(field, field)
        old_val = vals.get("old", "?")
        new_val = vals.get("new", "?")
        if field == "price":
            if old_val and new_val:
                diff = int(new_val) - int(old_val)
                sign = "+" if diff > 0 else ""
                lines.append(f"  • {label}: {old_val:,} → {new_val:,} ₪ ({sign}{diff:,})")
            else:
                lines.append(f"  • {label}: {old_val} → {new_val}")
        else:
            lines.append(f"  • {label}: {old_val} → {new_val}")
    return "\n".join(lines)


def _build_message(apt: dict, preference_name: str) -> str:
    status = apt.get("status", "new")
    status_emoji = "🆕" if status == "new" else "🔄"
    status_label = "New listing" if status == "new" else "Updated listing"

    price = apt.get("price")
    price_str = f"{price:,} ₪/month" if price else "Price not listed"

    rooms = apt.get("rooms")
    rooms_str = f"{rooms} rooms" if rooms else "?"

    size = apt.get("size_sqm")
    size_str = f"{size} sqm" if size else "?"

    floor = apt.get("floor")
    total = apt.get("total_floors")
    floor_str = f"Floor {floor}" + (f"/{total}" if total else "") if floor is not None else ""

    location_parts = [x for x in [apt.get("neighborhood"), apt.get("city")] if x]
    location = ", ".join(location_parts) or "Israel"

    address = apt.get("address", "")
    amenities = _format_amenities(apt)
    changes_text = _format_changes(apt.get("changes") or {})

    lines = [
        f"{status_emoji} *{status_label}* — _{preference_name}_",
        "",
        f"📍 {location}" + (f" — {address}" if address else ""),
        f"💰 *{price_str}*",
        f"🛏 {rooms_str}" + (f" | 📐 {size_str}" if size else "") + (f" | 🏢 {floor_str}" if floor_str else ""),
    ]

    if amenities:
        lines.append(amenities)

    description = apt.get("description", "")
    if description and len(description) > 20:
        snippet = description[:200] + ("..." if len(description) > 200 else "")
        lines.append(f"\n_{snippet}_")

    if changes_text:
        lines.append("")
        lines.append(changes_text)

    lines += ["", f"🔗 [View on Yad2]({apt['url']})"]

    return "\n".join(lines)


async def send_apartments(
    bot_token: str,
    chat_id: str,
    apartments: list[dict],
    preference_name: str,
    run_summary: Optional[dict] = None,
) -> int:
    """
    Send apartment results to Telegram.
    Returns the number of messages sent.
    """
    if not bot_token or not chat_id:
        logger.warning("Telegram not configured, skipping notification.")
        return 0

    bot = Bot(token=bot_token)
    sent = 0

    # Send a summary header if provided
    if run_summary:
        new_count = run_summary.get("new_count", 0)
        changed_count = run_summary.get("changed_count", 0)
        pref = run_summary.get("preference_name", preference_name)
        summary_text = (
            f"🔍 *Search results for:* _{pref}_\n"
            f"🆕 {new_count} new | 🔄 {changed_count} changed"
        )
        try:
            await bot.send_message(
                chat_id=chat_id,
                text=summary_text,
                parse_mode=ParseMode.MARKDOWN,
            )
        except TelegramError as e:
            logger.error(f"Failed to send Telegram summary: {e}")
            return 0

    # Send individual apartment cards
    to_send = apartments[:MAX_APARTMENTS_PER_RUN]
    for apt in to_send:
        try:
            text = _build_message(apt, preference_name)
            images = apt.get("images", [])

            if images:
                # Send with photo
                try:
                    await bot.send_photo(
                        chat_id=chat_id,
                        photo=images[0],
                        caption=text,
                        parse_mode=ParseMode.MARKDOWN,
                    )
                except TelegramError:
                    # Photo might be unavailable; fall back to text
                    await bot.send_message(
                        chat_id=chat_id,
                        text=text,
                        parse_mode=ParseMode.MARKDOWN,
                        disable_web_page_preview=False,
                    )
            else:
                await bot.send_message(
                    chat_id=chat_id,
                    text=text,
                    parse_mode=ParseMode.MARKDOWN,
                    disable_web_page_preview=False,
                )
            sent += 1

        except TelegramError as e:
            logger.error(f"Failed to send apartment {apt.get('yad2_id')}: {e}")

    if len(apartments) > MAX_APARTMENTS_PER_RUN:
        try:
            await bot.send_message(
                chat_id=chat_id,
                text=f"_... and {len(apartments) - MAX_APARTMENTS_PER_RUN} more. Open the app to see all results._",
                parse_mode=ParseMode.MARKDOWN,
            )
        except TelegramError:
            pass

    return sent


async def send_test_message(bot_token: str, chat_id: str, message: str) -> bool:
    """Send a simple test message to verify Telegram is working."""
    try:
        bot = Bot(token=bot_token)
        await bot.send_message(chat_id=chat_id, text=f"✅ {message}")
        return True
    except TelegramError as e:
        logger.error(f"Telegram test failed: {e}")
        return False
