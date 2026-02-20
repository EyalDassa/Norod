"""
yad2.co.il URL builder and result parser.

- Builds search URLs from preference filters.
- Calls Bright Data MCP to fetch the page content.
- Parses the response (tries JSON hydration data first, falls back to HTML).
- Returns a list of ApartmentResult dicts.
"""

import json
import logging
import re
from urllib.parse import urlencode

logger = logging.getLogger(__name__)

BASE_URL = "https://www.yad2.co.il/realestate/rent"

# yad2 uses numeric city codes in URL params, not English names.
# Maps the English names from the frontend city picker → yad2 city code.
CITY_CODES: dict[str, int] = {
    "Tel Aviv": 5000,
    "Jerusalem": 3000,
    "Haifa": 4000,
    "Rishon LeZion": 8600,
    "Petah Tikva": 7900,
    "Ashdod": 70,
    "Netanya": 7400,
    "Beer Sheva": 1020,
    "Bnei Brak": 1220,
    "Holon": 2600,
    "Bat Yam": 390,
    "Ramat Gan": 8200,
    "Ashkelon": 60,
    "Rehovot": 8400,
    "Herzeliya": 2650,
    "Herzliya": 2650,
    "Kfar Saba": 2800,
    "Ra'anana": 8300,
    "Raanana": 8300,
    "Modi'in": 2630,
    "Modin": 2630,
    "Lod": 3720,
    "Ramla": 8000,
    "Nahariya": 7000,
    "Givatayim": 2200,
    "Nes Ziona": 7100,
    "Ramat HaSharon": 8150,
    "Yehud": 2560,
    "Kiryat Ata": 3330,
    "Akko": 200,
    "Tiberias": 5020,
    "Nazareth": 7200,
    "Eilat": 2100,
}

ROOM_OPTIONS = [1, 1.5, 2, 2.5, 3, 3.5, 4, 4.5, 5, 5.5, 6]


def build_search_url(
    cities: list[str] | None = None,
    neighborhoods: list[str] | None = None,
    min_price: int | None = None,
    max_price: int | None = None,
    min_rooms: float | None = None,
    max_rooms: float | None = None,
    min_size: int | None = None,
    max_size: int | None = None,
    has_parking: bool | None = None,
    has_elevator: bool | None = None,
    pet_friendly: bool | None = None,
    min_floor: int | None = None,
    page: int = 1,
) -> str:
    """Construct the yad2 rental search URL from preference filters."""
    params: dict = {}

    if min_price is not None:
        params["fromPrice"] = min_price
    if max_price is not None:
        params["toPrice"] = max_price
    if min_rooms is not None:
        params["fromRooms"] = min_rooms
    if max_rooms is not None:
        params["toRooms"] = max_rooms
    if min_size is not None:
        params["fromSquareMeter"] = min_size
    if max_size is not None:
        params["toSquareMeter"] = max_size
    if has_parking is True:
        params["parking"] = 1
    if has_elevator is True:
        params["elevator"] = 1
    if pet_friendly is True:
        params["petFriendly"] = 1
    if min_floor is not None:
        params["FromFloor"] = min_floor
    if cities:
        city_name = cities[0]
        city_code = CITY_CODES.get(city_name)
        if city_code:
            params["city"] = city_code
        else:
            logger.warning(f"Unknown city '{city_name}' — no city filter applied (searching all Israel)")
            # Don't add city param; yad2 will return results for all of Israel
    if page > 1:
        params["page"] = page

    qs = urlencode(params)
    return f"{BASE_URL}?{qs}" if qs else BASE_URL


def build_urls_for_preference(pref: dict) -> list[str]:
    """
    For preferences with multiple cities, return one URL per city.
    If no cities are specified, return a single Israel-wide URL.
    """
    cities = pref.get("cities") or [None]
    urls = []
    for city in cities:
        url = build_search_url(
            cities=[city] if city else None,
            neighborhoods=pref.get("neighborhoods"),
            min_price=pref.get("min_price"),
            max_price=pref.get("max_price"),
            min_rooms=pref.get("min_rooms"),
            max_rooms=pref.get("max_rooms"),
            min_size=pref.get("min_size"),
            max_size=pref.get("max_size"),
            has_parking=pref.get("has_parking"),
            has_elevator=pref.get("has_elevator"),
            pet_friendly=pref.get("pet_friendly"),
            min_floor=pref.get("min_floor"),
        )
        urls.append(url)
    return urls


def _extract_next_data(html: str) -> list[dict]:
    """Try to pull apartment data from the __NEXT_DATA__ JSON blob."""
    match = re.search(r'<script id="__NEXT_DATA__" type="application/json">(.*?)</script>', html, re.DOTALL)
    if not match:
        return []
    try:
        data = json.loads(match.group(1))
        # Navigate to the feed items — yad2's structure may vary; this path
        # covers the most common format.
        props = data.get("props", {}).get("pageProps", {})
        # Try several known paths
        for path in [
            ["feed", "feed", "feed_items"],
            ["initialData", "feed", "feed_items"],
            ["data", "feed", "feed_items"],
        ]:
            node = props
            for key in path:
                node = node.get(key, {}) if isinstance(node, dict) else {}
            if isinstance(node, list) and node:
                return node
    except Exception as e:
        logger.debug(f"__NEXT_DATA__ parse failed: {e}")
    return []


def _parse_apartment_from_json(item: dict) -> dict | None:
    """Convert a raw yad2 feed item (JSON) into our standard apartment dict."""
    # yad2 feed items have a nested structure; handle gracefully
    try:
        yad2_id = str(item.get("id", item.get("token", "")))
        if not yad2_id:
            return None

        price = item.get("price")
        if isinstance(price, str):
            price = re.sub(r"[^\d]", "", price)
            price = int(price) if price else None
        elif isinstance(price, (int, float)):
            price = int(price)

        rooms_raw = item.get("rooms", item.get("roomsCount"))
        rooms = float(rooms_raw) if rooms_raw is not None else None

        size_raw = item.get("square_meters", item.get("squareMeters", item.get("area")))
        size_sqm = int(size_raw) if size_raw is not None else None

        address_info = item.get("address", {})
        if isinstance(address_info, dict):
            street = address_info.get("street", {}).get("text", "")
            house = address_info.get("house_number", "")
            city = address_info.get("city", {}).get("text", "")
            neighborhood = address_info.get("neighborhood", {}).get("text", "")
            address = f"{street} {house}".strip()
        else:
            address = str(address_info)
            city = item.get("city", "")
            neighborhood = item.get("neighborhood", "")

        additional = item.get("additional_info_items", [])
        floor_info = next((x for x in additional if isinstance(x, dict) and "floor" in str(x).lower()), {})
        floor = floor_info.get("floor") or item.get("floor")
        total_floors = floor_info.get("total_floors") or item.get("total_floors")

        images = []
        for img in item.get("images", []):
            if isinstance(img, dict):
                url_val = img.get("src", img.get("url", ""))
                if url_val:
                    images.append(url_val)
            elif isinstance(img, str):
                images.append(img)

        token = item.get("token", yad2_id)
        listing_url = f"https://www.yad2.co.il/realestate/item/{token}"

        return {
            "yad2_id": yad2_id,
            "title": item.get("title", f"{rooms} rooms in {city}"),
            "price": price,
            "rooms": rooms,
            "size_sqm": size_sqm,
            "floor": int(floor) if floor is not None else None,
            "total_floors": int(total_floors) if total_floors is not None else None,
            "address": address,
            "city": city,
            "neighborhood": neighborhood,
            "has_parking": item.get("parking") is not None,
            "has_elevator": item.get("elevator") is not None,
            "pet_friendly": item.get("petFriendly", item.get("pet_friendly")) is not None,
            "images": images[:8],  # cap at 8 images
            "url": listing_url,
            "description": item.get("info_text", item.get("description", "")),
        }
    except Exception as e:
        logger.debug(f"Failed to parse apartment JSON item: {e}")
        return None


def _parse_apartments_from_markdown(content: str) -> list[dict]:
    """
    Parse yad2 apartment listings from Bright Data markdown output.

    Bright Data escapes all markdown links: \\[content]\\(url) instead of [content](url).
    yad2 listing URLs follow: /realestate/item/{area-slug}/{token}
    e.g. /realestate/item/tel-aviv-area/g7xvpmqt

    Hebrew field patterns confirmed from live content analysis:
    - Price:  ₪ (U+20AA) followed by N,NNN
    - Rooms:  N חדרים  (U+05D7 U+05D3 U+05E8 U+05D9 U+05DD)
    - Size:   N מ״ר  (U+05DE U+05F4 U+05E8) — gershayim U+05F4, not ASCII "
    - Floor:  קומה (U+05E7 U+05D5 U+05DE U+05D4) + optional RTL marks U+200E/U+200F + N
    """
    apartments = []
    seen_ids: set[str] = set()

    # Match escaped listing blocks: \[content]\(/realestate/item/area/token...)
    # Non-greedy .+? with DOTALL captures block content; backtracking ensures we land
    # on the \]\( that's followed by /realestate/item/ (not other escaped links).
    listing_pattern = re.compile(
        r'\\\[(.+?)\]\\\(/realestate/item/([a-zA-Z0-9-]+)/([A-Za-z0-9]{4,})',
        re.DOTALL,
    )

    matches = list(listing_pattern.finditer(content))
    logger.info(f"Found {len(matches)} listing blocks in markdown")

    if not matches:
        logger.info(f"No listing blocks found. First 1000 chars of content: {content[:1000]!r}")
        return []

    # Log first block to verify parsing
    logger.info(f"First listing block text: {matches[0].group(1)!r}")

    for match in matches:
        block_text = match.group(1)
        area = match.group(2)
        token = match.group(3)

        yad2_id = token  # token is the unique listing identifier
        if yad2_id in seen_ids:
            continue
        seen_ids.add(yad2_id)

        # Price — ₪ (U+20AA) N,NNN  or  N,NNN ₪
        price = None
        for price_pat in [
            r'\u20aa\s*([\d,]+)',  # ₪ 5,500
            r'([\d,]+)\s*\u20aa',  # 5,500 ₪
        ]:
            m = re.search(price_pat, block_text)
            if m:
                try:
                    p = int(m.group(1).replace(",", ""))
                    if 500 <= p <= 150_000:  # sanity range for Israeli monthly rent (NIS)
                        price = p
                        break
                except ValueError:
                    pass

        # Rooms — N חדרים  (חדרים = U+05D7 U+05D3 U+05E8 U+05D9 U+05DD)
        rooms = None
        m = re.search(r'(\d+(?:\.\d)?)\s*\u05d7\u05d3\u05e8\u05d9\u05dd', block_text)
        if m:
            try:
                rooms = float(m.group(1))
            except ValueError:
                pass

        # Size — N מ״ר  (מ=U+05DE, ״=U+05F4 gershayim, ר=U+05E8)
        # Also tolerate geresh U+05F3, ASCII " and similar variants
        size_sqm = None
        m = re.search(r'(\d+)\s*\u05de[\u05f4\u05f3"\u0022\u2019\u2033]\u05e8', block_text)
        if m:
            try:
                size_sqm = int(m.group(1))
            except ValueError:
                pass

        # Floor — קומה (U+05E7 U+05D5 U+05DE U+05D4) + optional LRM/RLM marks + N
        floor = None
        m = re.search(r'\u05e7\u05d5\u05de\u05d4[\s\u200e\u200f]*(\d+)', block_text)
        if m:
            try:
                floor = int(m.group(1))
            except ValueError:
                pass

        # Title — first non-empty, non-image line from the block
        title = ""
        for line in block_text.strip().split("\n"):
            line = line.strip()
            if line and not line.startswith("!"):
                title = line
                break
        if not title:
            title = f"{rooms} rooms" if rooms else token

        # Images — look for escaped image links in the block: !\[alt]\(https://...)
        images = []
        img_pat = re.compile(r'!\\\[[^\]]*\]\\\((https?://\S+?)\)', re.DOTALL)
        for img_m in img_pat.finditer(block_text):
            img_url = img_m.group(1).rstrip(")")
            if img_url not in images:
                images.append(img_url)
        images = images[:8]

        listing_url = f"https://www.yad2.co.il/realestate/item/{area}/{token}"

        apartments.append({
            "yad2_id": yad2_id,
            "title": title,
            "price": price,
            "rooms": rooms,
            "size_sqm": size_sqm,
            "floor": floor,
            "total_floors": None,
            "address": "",
            "city": "",
            "neighborhood": "",
            "has_parking": None,
            "has_elevator": None,
            "pet_friendly": None,
            "images": images,
            "url": listing_url,
            "description": "",
        })

    logger.info(f"Markdown parser yielded {len(apartments)} apartments")
    return apartments


def _matches_preference(apt: dict, pref: dict) -> bool:
    """Client-side guard: filter out apartments that obviously violate the preference."""
    price = apt.get("price")
    if price is not None:
        if pref.get("min_price") and price < pref["min_price"]:
            return False
        if pref.get("max_price") and price > pref["max_price"]:
            return False
    rooms = apt.get("rooms")
    if rooms is not None:
        if pref.get("min_rooms") and rooms < pref["min_rooms"]:
            return False
        if pref.get("max_rooms") and rooms > pref["max_rooms"]:
            return False
    size = apt.get("size_sqm")
    if size is not None:
        if pref.get("min_size") and size < pref["min_size"]:
            return False
        if pref.get("max_size") and size > pref["max_size"]:
            return False
    return True


async def scrape_apartments(mcp_client, preference: dict, max_pages: int = 3) -> list[dict]:
    """
    Main entry point: scrapes yad2 for apartments matching the given preference.
    Returns a deduplicated list of apartment dicts.
    """
    urls = build_urls_for_preference(preference)
    all_apartments: dict[str, dict] = {}  # keyed by yad2_id to deduplicate across city searches

    for base_url in urls:
        for page in range(1, max_pages + 1):
            if page == 1:
                url = base_url
            else:
                sep = "&" if "?" in base_url else "?"
                url = f"{base_url}{sep}page={page}"

            logger.info(f"Scraping: {url}")
            try:
                content = await mcp_client.scrape(url)
                if not content:
                    logger.warning(f"Empty response for {url}")
                    break

                logger.info(f"Response length: {len(content)} chars. First 500 chars: {content[:500]!r}")

                # Try JSON extraction first (works if content contains __NEXT_DATA__ HTML)
                items = _extract_next_data(content)
                if items:
                    logger.info(f"Parsed {len(items)} items from __NEXT_DATA__ JSON")
                    parsed = [_parse_apartment_from_json(item) for item in items]
                else:
                    logger.debug("No __NEXT_DATA__ found, falling back to markdown parser")
                    parsed = _parse_apartments_from_markdown(content)

                if not parsed or all(p is None for p in parsed):
                    logger.info(f"No more results on page {page} for {base_url}")
                    break

                page_count = 0
                for apt in parsed:
                    if apt and apt["yad2_id"] not in all_apartments:
                        if not _matches_preference(apt, preference):
                            logger.debug(f"Filtered out {apt['yad2_id']}: price={apt.get('price')}, rooms={apt.get('rooms')}, size={apt.get('size_sqm')}")
                            continue
                        all_apartments[apt["yad2_id"]] = apt
                        page_count += 1

                if page_count == 0:
                    break  # No new items on this page

            except Exception as e:
                logger.error(f"Error scraping {url}: {e}")
                break

    return list(all_apartments.values())
