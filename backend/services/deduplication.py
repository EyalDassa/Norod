"""
Deduplication logic for apartment search results.

Rules:
- An apartment is "NEW" if it hasn't been seen within the last 7 days for this preference.
- An apartment is "CHANGED" if it was seen recently but key fields changed (detected via hash).
- An apartment is "EXISTING" if it was seen recently and nothing changed.
- Rows older than 7 days are purged on each run.
"""

import hashlib
import json
import logging
from datetime import datetime, timezone, timedelta

from sqlalchemy.orm import Session

from models import SeenApartment

logger = logging.getLogger(__name__)

SEEN_WINDOW_DAYS = 7

# Fields that matter for change detection
HASH_FIELDS = ["price", "rooms", "size_sqm", "floor", "description", "has_parking", "has_elevator", "pet_friendly"]


def _compute_hash(apartment: dict) -> str:
    """Compute a stable MD5 hash over the key apartment fields."""
    relevant = {k: apartment.get(k) for k in HASH_FIELDS}
    serialized = json.dumps(relevant, sort_keys=True, default=str)
    return hashlib.md5(serialized.encode()).hexdigest()


def _compute_diff(old_data: dict, new_data: dict) -> dict:
    """Return a dict of {field: {old, new}} for fields that changed."""
    changes = {}
    for field in HASH_FIELDS:
        old_val = old_data.get(field)
        new_val = new_data.get(field)
        if old_val != new_val:
            changes[field] = {"old": old_val, "new": new_val}
    return changes


def process_results(
    db: Session,
    preference_id: int,
    apartments: list[dict],
) -> tuple[list[dict], list[dict], list[dict]]:
    """
    Classify apartments as new, changed, or existing.

    Returns:
        (new_apartments, changed_apartments, existing_apartments)
        Each item has a 'status' key ('new' / 'changed' / 'existing') and optionally 'changes'.
    """
    now = datetime.now(timezone.utc)
    cutoff = now - timedelta(days=SEEN_WINDOW_DAYS)

    # Purge stale records for this preference
    db.query(SeenApartment).filter(
        SeenApartment.preference_id == preference_id,
        SeenApartment.last_seen_at < cutoff,
    ).delete(synchronize_session=False)
    db.commit()

    new_list, changed_list, existing_list = [], [], []

    for apt in apartments:
        yad2_id = apt["yad2_id"]
        current_hash = _compute_hash(apt)

        seen = (
            db.query(SeenApartment)
            .filter(
                SeenApartment.preference_id == preference_id,
                SeenApartment.yad2_id == yad2_id,
            )
            .first()
        )

        if seen is None:
            # Brand new listing
            record = SeenApartment(
                preference_id=preference_id,
                yad2_id=yad2_id,
                data_hash=current_hash,
                last_data=apt,
            )
            db.add(record)
            result = {**apt, "status": "new", "changes": None}
            new_list.append(result)

        elif seen.data_hash != current_hash:
            # Listing changed
            old_data = seen.last_data or {}
            diff = _compute_diff(old_data, apt)
            seen.data_hash = current_hash
            seen.last_data = apt
            seen.last_seen_at = now
            result = {**apt, "status": "changed", "changes": diff}
            changed_list.append(result)

        else:
            # No change
            seen.last_seen_at = now
            result = {**apt, "status": "existing", "changes": None}
            existing_list.append(result)

    db.commit()
    return new_list, changed_list, existing_list
