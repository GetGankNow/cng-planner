"""Enrich stations.json opening hours via Places API (New).

Uses searchNearby (gas_station) then Text Search fallback.
Converts regularOpeningHours.periods into Stanice-like strings the planner parses.

Requires GOOGLE_MAPS_API_KEY in .env with Places API (New) enabled.
"""
from __future__ import annotations

import json
import math
import time
import urllib.error
import urllib.request
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent
STATIONS = ROOT / "stations.json"
CACHE = ROOT / "apk" / "google_hours_cache.json"

DAY_TOK = ["su.", "mo.", "tue.", "wed.", "thu.", "fri.", "sa."]


def load_key() -> str:
    for line in (ROOT / ".env").read_text(encoding="utf-8").splitlines():
        if line.startswith("GOOGLE_MAPS_API_KEY="):
            return line.split("=", 1)[1].strip().strip('"').strip("'")
    raise SystemExit("GOOGLE_MAPS_API_KEY missing in .env")


def hav_m(a: tuple[float, float], b: tuple[float, float]) -> float:
    R = 6371000.0
    to = math.pi / 180
    d_lat = (b[0] - a[0]) * to
    d_lon = (b[1] - a[1]) * to
    lat1, lat2 = a[0] * to, b[0] * to
    h = math.sin(d_lat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(d_lon / 2) ** 2
    return 2 * R * math.asin(min(1.0, math.sqrt(h)))


def places_post(key: str, path: str, body: dict, field_mask: str) -> dict:
    data = json.dumps(body).encode()
    req = urllib.request.Request(
        f"https://places.googleapis.com/v1/{path}",
        data=data,
        headers={
            "Content-Type": "application/json",
            "X-Goog-Api-Key": key,
            "X-Goog-FieldMask": field_mask,
            "User-Agent": "CNG-Planner/1.0",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=45) as resp:
        return json.loads(resp.read().decode())


def place_get(key: str, place_id: str, field_mask: str) -> dict:
    # place_id may already be "places/XXXX"
    pid = place_id if place_id.startswith("places/") else f"places/{place_id}"
    req = urllib.request.Request(
        f"https://places.googleapis.com/v1/{pid}?fields={field_mask}",
        headers={
            "X-Goog-Api-Key": key,
            "User-Agent": "CNG-Planner/1.0",
        },
    )
    with urllib.request.urlopen(req, timeout=45) as resp:
        return json.loads(resp.read().decode())


def fmt_clock(hour: int, minute: int) -> str:
    if minute:
        return f"{hour}:{minute:02d}"
    return str(hour)


def periods_to_hours(oh: dict) -> str | None:
    if not oh:
        return None
    if oh.get("openNow") is True and not oh.get("periods") and oh.get("weekdayDescriptions"):
        # sometimes only descriptions
        pass
    periods = oh.get("periods") or []
    # 24/7: single period open with no close, or all days 0-24
    if periods and all("close" not in p for p in periods):
        return "0 - 24"
    by_day: dict[int, list[str]] = {i: [] for i in range(7)}
    closed = set(range(7))
    for p in periods:
        op = p.get("open") or {}
        cl = p.get("close") or {}
        d = op.get("day")
        if d is None:
            continue
        closed.discard(int(d))
        oh_h, oh_m = int(op.get("hour") or 0), int(op.get("minute") or 0)
        if not cl:
            by_day[int(d)].append("0 - 24")
            continue
        ch, cm = int(cl.get("hour") or 0), int(cl.get("minute") or 0)
        # close day may roll next day; keep same-day window for planner
        by_day[int(d)].append(f"{fmt_clock(oh_h, oh_m)} - {fmt_clock(ch, cm)}")
    parts: list[str] = []
    for d in range(7):
        # reorder to mo..su display? keep su..sa matching Google day index
        if d in closed and not by_day[d]:
            parts.append(f"{DAY_TOK[d]} closed")
        elif by_day[d]:
            # collapse identical consecutive later
            parts.append(f"{DAY_TOK[d]} {', '.join(by_day[d])}")
    # Prefer compact: if all open days same window and no closed, use 0-24 or single span
    open_parts = [p for p in parts if "closed" not in p]
    if len(open_parts) == 7 and len({p.split(" ", 1)[1] for p in open_parts}) == 1:
        window = open_parts[0].split(" ", 1)[1]
        if window == "0 - 24":
            return "0 - 24"
        return window
    # Reorder mo-first for readability
    order = [1, 2, 3, 4, 5, 6, 0]
    reordered = []
    for d in order:
        for p in parts:
            if p.startswith(DAY_TOK[d]):
                reordered.append(p)
                break
    return ", ".join(reordered) if reordered else None


def weekday_fallback(oh: dict) -> str | None:
    lines = oh.get("weekdayDescriptions") or []
    if not lines:
        return None
    # Keep Google text as display; planner may treat as unknown — still useful in UI
    return " · ".join(lines)


def pick_nearest(station: dict, places: list[dict], max_m: float = 250.0) -> tuple[dict, float] | None:
    best = None
    best_d = 1e18
    slat, slon = float(station["lat"]), float(station["lon"])
    for p in places:
        loc = p.get("location") or {}
        la, lo = loc.get("latitude"), loc.get("longitude")
        if la is None or lo is None:
            continue
        d = hav_m((slat, slon), (float(la), float(lo)))
        if d < best_d:
            best, best_d = p, d
    if best is None or best_d > max_m:
        return None
    return best, best_d


def find_place(key: str, station: dict) -> tuple[dict, float, str] | None:
    lat, lon = float(station["lat"]), float(station["lon"])
    field_mask = "places.id,places.displayName,places.location,places.regularOpeningHours"
    # 1) Nearby gas stations
    try:
        data = places_post(
            key,
            "places:searchNearby",
            {
                "maxResultCount": 5,
                "locationRestriction": {
                    "circle": {"center": {"latitude": lat, "longitude": lon}, "radius": 250.0}
                },
                "includedTypes": ["gas_station"],
                "rankPreference": "DISTANCE",
            },
            field_mask,
        )
        hit = pick_nearest(station, data.get("places") or [], 250.0)
        if hit:
            return hit[0], hit[1], "nearby"
    except urllib.error.HTTPError:
        pass

    # 2) Text search with name/street
    name = (station.get("name") or "").strip()
    street = (station.get("street") or "").strip()
    cc = (station.get("country") or "").strip()
    q = " ".join(x for x in [name, street, "CNG metano gas station", cc] if x)
    data = places_post(
        key,
        "places:searchText",
        {
            "textQuery": q,
            "maxResultCount": 5,
            "locationBias": {
                "circle": {"center": {"latitude": lat, "longitude": lon}, "radius": 400.0}
            },
        },
        field_mask,
    )
    hit = pick_nearest(station, data.get("places") or [], 300.0)
    if hit:
        return hit[0], hit[1], "text"
    return None


def main() -> None:
    key = load_key()
    data = json.loads(STATIONS.read_text(encoding="utf-8"))
    stations: list[dict] = data["stations"]
    cache: dict = {}
    if CACHE.exists():
        try:
            cache = json.loads(CACHE.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            cache = {}

    updated = 0
    matched = 0
    failed = 0
    skipped = 0

    for i, s in enumerate(stations):
        sk = f"{s['lat']:.5f},{s['lon']:.5f}"
        # Resume: skip if already google-enriched today
        if s.get("hoursSource") == "google" and s.get("hoursUpdated") == date.today().isoformat():
            skipped += 1
            continue
        if sk in cache and cache[sk].get("hours"):
            s["hours"] = cache[sk]["hours"]
            s["hoursSource"] = "google"
            s["hoursUpdated"] = date.today().isoformat()
            if cache[sk].get("placeId"):
                s["googlePlaceId"] = cache[sk]["placeId"]
            if cache[sk].get("googleName"):
                s["googleName"] = cache[sk]["googleName"]
            updated += 1
            matched += 1
            continue

        try:
            found = find_place(key, s)
            time.sleep(0.12)  # ~8 QPS soft limit
        except urllib.error.HTTPError as e:
            failed += 1
            body = e.read().decode()[:200]
            print(f"[{i+1}/{len(stations)}] HTTP {e.code} {body}")
            if e.code in (403, 429):
                print("Stopping on auth/quota error.")
                break
            continue
        except Exception as e:
            failed += 1
            print(f"[{i+1}/{len(stations)}] ERR {e}")
            continue

        if not found:
            failed += 1
            if (i + 1) % 50 == 0:
                print(f"[{i+1}/{len(stations)}] no match… updated={updated} fail={failed}")
            continue

        place, dist_m, how = found
        oh = place.get("regularOpeningHours") or {}
        # If nearby result lacked hours, fetch Place Details
        if not oh.get("periods") and not oh.get("weekdayDescriptions"):
            pid = place.get("id") or ""
            if pid:
                try:
                    det = place_get(
                        key,
                        pid,
                        "id,displayName,regularOpeningHours",
                    )
                    time.sleep(0.12)
                    oh = det.get("regularOpeningHours") or {}
                    place = {**place, **det}
                except Exception:
                    pass

        hours = periods_to_hours(oh) or weekday_fallback(oh)
        if not hours:
            failed += 1
            continue

        matched += 1
        updated += 1
        s["hours"] = hours
        s["hoursSource"] = "google"
        s["hoursUpdated"] = date.today().isoformat()
        s["googlePlaceId"] = place.get("id")
        s["googleName"] = (place.get("displayName") or {}).get("text")
        s["googleMatchM"] = round(dist_m, 1)
        cache[sk] = {
            "hours": hours,
            "placeId": s.get("googlePlaceId"),
            "googleName": s.get("googleName"),
            "distM": s.get("googleMatchM"),
            "how": how,
        }
        if updated % 25 == 0:
            CACHE.parent.mkdir(parents=True, exist_ok=True)
            CACHE.write_text(json.dumps(cache, ensure_ascii=False, indent=2), encoding="utf-8")
            STATIONS.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
            print(f"[{i+1}/{len(stations)}] checkpoint updated={updated} matched={matched} fail={failed}")

    data["hoursRefreshed"] = date.today().isoformat()
    data["hoursSource"] = "google-places-new"
    CACHE.parent.mkdir(parents=True, exist_ok=True)
    CACHE.write_text(json.dumps(cache, ensure_ascii=False, indent=2), encoding="utf-8")
    STATIONS.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    print(
        f"Done. matched={matched} updated={updated} failed/no-match={failed} "
        f"skipped_today={skipped} / {len(stations)}"
    )


if __name__ == "__main__":
    main()
