"""
Enrich stations.json with toll-access classification.

Goal: flag CNG stops you can use WITHOUT exiting a closed toll system
(Italy/Greece pedaggio) vs stops that force exit + re-enter (extra toll).

Reliable sources:
  1) Ministero italiano Osservatorio Prezzi (carburanti.mise.gov.it)
     /ospzApi/search/highway — official \"impianto autostradale\" list with Metano
  2) OpenStreetMap Overpass — highway=services near the station (AT/GR/IT fallback)
  3) National policy:
       DE cars → no distance toll on Autobahn (LKW only)
       AT cars → digital vignette (not closed ticket); section tolls separate
       IT/GR → closed/open toll; leaving via casello ends the ticket

Usage:
  python enrich_toll_access.py
  python build.py
"""
from __future__ import annotations

import json
import math
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
STATIONS = ROOT / "stations.json"
CACHE = ROOT / "apk" / "toll_enrichment.json"

MISE_HIGHWAYS = [
    "A1", "A2", "A4", "A7", "A8", "A9", "A11", "A12", "A13", "A14",
    "A19", "A21", "A22", "A24", "A50", "A51", "A55", "A90", "A91",
    "RA03", "A35",
]

MATCH_KM = 0.40  # official ADS vs Stanice coordinates


def hav_km(a_lat: float, a_lon: float, b_lat: float, b_lon: float) -> float:
    r = 6371.0
    to = math.pi / 180.0
    dlat = (b_lat - a_lat) * to
    dlon = (b_lon - a_lon) * to
    x = (
        math.sin(dlat / 2) ** 2
        + math.cos(a_lat * to) * math.cos(b_lat * to) * math.sin(dlon / 2) ** 2
    )
    return 2 * r * math.asin(min(1.0, math.sqrt(x)))


def http_json(url: str, body: dict | None = None, timeout: int = 45) -> dict:
    data = None if body is None else json.dumps(body).encode("utf-8")
    headers = {"Accept": "application/json", "User-Agent": "cng-planner-toll-enrich/1.0"}
    if body is not None:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers, method="GET" if body is None else "POST")
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_mise_motorway_cng() -> list[dict]:
    out: list[dict] = []
    seen: set[int] = set()
    for hid in MISE_HIGHWAYS:
        for fuel in ("3-x", "3-0", "3-1"):
            try:
                j = http_json(
                    "https://carburanti.mise.gov.it/ospzApi/search/highway",
                    {"highwayId": hid, "fuelType": fuel, "priceOrder": "asc"},
                )
            except Exception as e:
                print("MISE fail", hid, fuel, e)
                continue
            for row in j.get("results") or []:
                fuels = row.get("fuels") or []
                met = [f for f in fuels if f.get("fuelId") == 3]
                if not met:
                    continue
                sid = int(row["id"])
                if sid in seen:
                    continue
                seen.add(sid)
                loc = row.get("location") or {}
                lat, lng = loc.get("lat"), loc.get("lng")
                if lat is None or lng is None:
                    continue
                price = min(f.get("price") for f in met if f.get("price") is not None)
                out.append(
                    {
                        "miseId": sid,
                        "name": row.get("name") or "",
                        "address": row.get("address") or "",
                        "highwayId": hid,
                        "lat": float(lat),
                        "lon": float(lng),
                        "metanoPrice": price,
                    }
                )
            if any(True for r in (j.get("results") or []) if any(f.get("fuelId") == 3 for f in (r.get("fuels") or []))):
                break
        time.sleep(0.15)
    print(f"MISE motorway CNG (Metano): {len(out)}")
    return out


def overpass_services_near(points: list[tuple[float, float]], radius_m: int = 180) -> set[int]:
    """Return indexes of points that sit inside/near OSM highway=services."""
    if not points:
        return set()
    # Batch into chunks to keep queries small
    hit: set[int] = set()
    chunk = 40
    for i in range(0, len(points), chunk):
        part = points[i : i + chunk]
        parts = []
        for lat, lon in part:
            parts.append(
                f'node(around:{radius_m},{lat:.6f},{lon:.6f})["highway"="services"];'
                f'way(around:{radius_m},{lat:.6f},{lon:.6f})["highway"="services"];'
                f'relation(around:{radius_m},{lat:.6f},{lon:.6f})["highway"="services"];'
            )
        q = f"[out:json][timeout:90];(\n{''.join(parts)}\n);out center;"
        data = urllib.parse.urlencode({"data": q}).encode()
        req = urllib.request.Request(
            "https://overpass-api.de/api/interpreter",
            data=data,
            headers={"Content-Type": "application/x-www-form-urlencoded", "User-Agent": "cng-planner-toll-enrich/1.0"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=120) as resp:
                j = json.loads(resp.read().decode("utf-8"))
        except Exception as e:
            print("Overpass fail chunk", i, e)
            time.sleep(2)
            continue
        elems = j.get("elements") or []
        centers = []
        for el in elems:
            if "lat" in el and "lon" in el:
                centers.append((el["lat"], el["lon"]))
            elif "center" in el:
                centers.append((el["center"]["lat"], el["center"]["lon"]))
        for idx, (lat, lon) in enumerate(part, start=i):
            for clat, clon in centers:
                if hav_km(lat, lon, clat, clon) * 1000 <= radius_m + 20:
                    hit.add(idx)
                    break
        time.sleep(1.0)
    return hit


def classify(station: dict, mise_hits: list[dict], osm_services: bool) -> dict:
    country = (station.get("country") or "").upper()
    name = f"{station.get('name','')} {station.get('street','')} {station.get('highwayHint','')}".lower()

    # Germany: cars pay no Autobahn distance toll
    if country == "DE":
        return {
            "tollAccess": "no_toll",
            "tollExitRisk": False,
            "tollLabel": "No car toll (DE)",
            "tollNote": "German Autobahn has no distance toll for cars — exiting for CNG does not create a ticket split.",
            "tollSource": "policy:DE-cars",
        }

    # Official Italian motorway ADS (inside pedaggio network)
    if mise_hits:
        best = min(mise_hits, key=lambda x: x["distKm"])
        return {
            "tollAccess": "on_network",
            "tollExitRisk": False,
            "tollLabel": "On autostrada · no casello",
            "tollNote": (
                f"Official motorway site ({best['highwayId']} · {best['name']}). "
                "Stay inside the toll ticket — no exit/re-enter."
            ),
            "tollSource": "mise-ospz",
            "miseId": best["miseId"],
            "miseHighway": best["highwayId"],
            "miseName": best["name"],
            "miseMatchKm": round(best["distKm"], 3),
        }

    # Italy: only official MISE autostrada ADS count as "no casello".
    # City pumps near the corridor still force exit + re-enter.
    if country == "IT":
        strong_name = any(
            k in name
            for k in ("area di servizio", "autogrill", "area servizio")
        )
        if strong_name:
            return {
                "tollAccess": "on_network",
                "tollExitRisk": False,
                "tollLabel": "On autostrada · no casello",
                "tollNote": "Named as Area di Servizio / Autogrill — stay inside the toll ticket.",
                "tollSource": "name:IT-ads",
            }
        return {
            "tollAccess": "exit_reenter",
            "tollExitRisk": True,
            "tollLabel": "Exit + re-enter toll",
            "tollNote": (
                "Not on the official Osservatorio Carburanti autostrada Metano list. "
                "Leaving via a casello closes your ticket; re-entering starts a new one (usually costs more)."
            ),
            "tollSource": "inference:IT-not-mise",
        }

    # Austria / Greece: OSM highway=services or clear motorway-service names
    if osm_services or any(
        k in name
        for k in (
            "raststätte",
            "raststaette",
            "raststation",
            "rastanlage",
            "autohof",
            "highway services",
            "area di servizio",
        )
    ):
        return {
            "tollAccess": "on_network",
            "tollExitRisk": False,
            "tollLabel": "On highway services",
            "tollNote": "Motorway services area — normally no need to leave the motorway network.",
            "tollSource": "osm-or-name",
        }

    if country == "GR":
        return {
            "tollAccess": "exit_reenter",
            "tollExitRisk": True,
            "tollLabel": "Likely toll exit",
            "tollNote": "Greek motorways often use toll plazas — off-motorway CNG usually means leaving the toll stretch.",
            "tollSource": "inference:GR",
        }

    if country == "AT":
        return {
            "tollAccess": "vignette",
            "tollExitRisk": False,
            "tollLabel": "AT vignette network",
            "tollNote": (
                "Austria uses a digital vignette for cars (not Italian-style ticket split). "
                "Prefer Raststätten on the motorway; some stretches have section tolls (e.g. Brenner)."
            ),
            "tollSource": "policy:AT-vignette",
        }

    return {
        "tollAccess": "unknown",
        "tollExitRisk": False,
        "tollLabel": "Toll unknown",
        "tollNote": "",
        "tollSource": "none",
    }


def main() -> None:
    data = json.loads(STATIONS.read_text(encoding="utf-8"))
    stations: list[dict] = data["stations"]

    mise = fetch_mise_motorway_cng()

    # Match MISE → stations
    mise_by_station: dict[int, list[dict]] = {i: [] for i in range(len(stations))}
    for m in mise:
        best_i, best_d = None, 1e9
        for i, s in enumerate(stations):
            if (s.get("country") or "").upper() != "IT":
                continue
            d = hav_km(s["lat"], s["lon"], m["lat"], m["lon"])
            if d < best_d:
                best_d, best_i = d, i
        if best_i is not None and best_d <= MATCH_KM:
            mise_by_station[best_i].append({**m, "distKm": best_d})

    # OSM services only for AT/GR (IT uses official MISE autostrada list)
    osm_candidates = []
    osm_index = []
    for i, s in enumerate(stations):
        if (s.get("country") or "").upper() not in ("AT", "GR"):
            continue
        osm_candidates.append((s["lat"], s["lon"]))
        osm_index.append(i)
    print(f"OSM services check for {len(osm_candidates)} AT/GR stations…")
    osm_hits_local = overpass_services_near(osm_candidates) if osm_candidates else set()
    osm_hit_stations = {osm_index[j] for j in osm_hits_local}
    print(f"OSM highway=services hits: {len(osm_hit_stations)}")

    counts = {"on_network": 0, "exit_reenter": 0, "no_toll": 0, "vignette": 0, "unknown": 0}
    for i, s in enumerate(stations):
        info = classify(s, mise_by_station[i], i in osm_hit_stations)
        s.update(info)
        counts[info["tollAccess"]] = counts.get(info["tollAccess"], 0) + 1

    STATIONS.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    CACHE.parent.mkdir(parents=True, exist_ok=True)
    CACHE.write_text(
        json.dumps(
            {
                "updated": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                "miseMotorwayCng": len(mise),
                "counts": counts,
                "miseSample": mise[:5],
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    print("Wrote", STATIONS)
    print("Counts", counts)
    print("Cache", CACHE)


if __name__ == "__main__":
    main()
