"""Rebuild stations.json from CNG Stanice API dump (apk/stations_parsed.json)."""
from __future__ import annotations

import json
import math
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PARSED = ROOT / "apk" / "stations_parsed.json"

# Nürnberg → Bari motorway-ish path
WP = [
    (49.45, 11.08),  # Nuremberg
    (48.78, 11.46),  # Ingolstadt
    (48.14, 11.58),  # Munich
    (47.85, 12.12),  # Rosenheim
    (47.27, 11.39),  # Innsbruck
    (47.00, 11.50),  # Brenner
    (46.50, 11.35),  # Bolzano
    (45.44, 10.99),  # Verona
    (44.80, 11.30),  # Modena
    (44.49, 11.34),  # Bologna
    (44.06, 12.57),  # Rimini
    (43.62, 13.52),  # Ancona
    (42.46, 14.21),  # Pescara
    (41.80, 15.35),  # Foggia
    (41.12, 16.87),  # Bari
    # Ferry Bari → Patras, then Greek road network
    (38.25, 21.73),  # Patras
    (38.05, 22.10),  # toward Corinth
    (37.98, 23.72),  # Athens
    (39.64, 22.42),  # Larisa
    (40.64, 22.94),  # Thessaloniki
]


def hav(a: tuple[float, float], b: tuple[float, float]) -> float:
    R = 6371
    to = math.pi / 180
    d_lat = (b[0] - a[0]) * to
    d_lon = (b[1] - a[1]) * to
    lat1 = a[0] * to
    lat2 = b[0] * to
    h = math.sin(d_lat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(d_lon / 2) ** 2
    return 2 * R * math.asin(min(1, math.sqrt(h)))


def dist_to_route(lat: float, lon: float) -> tuple[float, float]:
    p = (lat, lon)
    best = 1e9
    best_rk = 0.0
    cum = 0.0
    for i, w in enumerate(WP):
        if i:
            cum += hav(WP[i - 1], w)
        d = hav(p, w)
        if d < best:
            best = d
            best_rk = cum
        if i:
            a = WP[i - 1]
            seg = hav(a, w)
            for t in (0.2, 0.4, 0.6, 0.8):
                q = (a[0] + t * (w[0] - a[0]), a[1] + t * (w[1] - a[1]))
                d2 = hav(p, q)
                if d2 < best:
                    best = d2
                    best_rk = cum - seg * (1 - t)
    return best, max(0.0, best_rk)


def highway_score(title: str, street: str, hours: str, route_dist: float) -> tuple[int, str]:
    blob = f"{title} {street} {hours}".lower()
    score = 0
    hints: list[str] = []

    if re.search(r"autohof", blob):
        score += 120
        hints.append("autohof")
    if re.search(r"rastst[aä]tte|raststation|rastanlage", blob):
        score += 110
        hints.append("highway services/rest")
    if re.search(r"rastplatz", blob):
        score += 90
        hints.append("rest area")
    if re.search(r"area\s+di\s+servizio|\bads\b", blob):
        score += 110
        hints.append("area di servizio")
    if re.search(r"autogrill", blob):
        score += 100
        hints.append("autogrill")
    if re.search(r"autostrada|autobahn|motorway|service\s*area", blob):
        score += 80
        hints.append("motorway")
    # Street literally "A9", "A22", etc. (common in Stanice DE/AT)
    if re.search(r"(^|[^a-z0-9])a\s*\d{1,3}([^a-z0-9]|$)", blob):
        score += 100
        hints.append("motorway exit / A-road")
    if re.search(r"tangenziale", blob):
        score += 35
        hints.append("ring road")
    if re.search(r"24\s*/?\s*7|non[\s-]?stop|\bh24\b|\b24h\b|0\s*-\s*24|00\s*-\s*24", blob):
        score += 25
        hints.append("24/7")

    # Stanice rarely labels Autohof — treat on-corridor as highway preference
    if route_dist <= 2.5:
        score += 90
        hints.append("on corridor")
    elif route_dist <= 5:
        score += 60
        hints.append("near corridor")
    elif route_dist <= 10:
        score += 30
        hints.append("near corridor")

    # dedupe hints
    seen: set[str] = set()
    uniq_hints = []
    for h in hints:
        if h not in seen:
            seen.add(h)
            uniq_hints.append(h)
    return min(230, score), ", ".join(uniq_hints)


def main() -> None:
    parsed = json.loads(PARSED.read_text(encoding="utf-8"))
    raw = parsed["stations"]
    out: list[dict] = []

    for s in raw:
        z = (s.get("zeme") or "").upper()
        if z not in ("DE", "AT", "IT", "CH", "SI", "GR"):
            continue
        try:
            lat = float(s["lat"])
            lon = float(s["lng"])
        except (TypeError, ValueError):
            continue
        # Italy/Alps corridor bbox; Greece kept in full (all Stanice GR sites)
        if z != "GR" and not (40.4 <= lat <= 50.7 and 7.8 <= lon <= 18.9):
            continue

        d_route, rk = dist_to_route(lat, lon)
        title = (s.get("mesto") or "").strip() or (s.get("ulice") or "CNG").strip()
        street = (s.get("ulice") or "").strip()
        hours = (s.get("otevreno") or "").strip()
        hs, hint = highway_score(title, street, hours, d_route)

        if z == "GR":
            # Keep every Greek station; still score corridor for Patras/Athens/Thessaloniki
            pass
        else:
            # DE/AT thinner → wider band; IT denser → tighter
            max_d = 80 if z in ("DE", "AT", "CH") else 55
            if hs >= 80:
                max_d += 25
            if d_route > max_d:
                continue

        out.append(
            {
                "name": title,
                "brand": "",
                "lat": round(lat, 6),
                "lon": round(lon, 6),
                "city": "",
                "street": street,
                "hours": hours,
                "phone": (s.get("telefon") or "").strip(),
                "price": (s.get("cena") or "").strip(),
                "payment": (s.get("zpusobplatby") or "").strip(),
                "country": z,
                "highwayScore": hs,
                "highwayHint": hint,
                "staniceId": s.get("id"),
                "routeKm": round(rk, 1),
                "routeDistKm": round(d_route, 1),
            }
        )

    seen: set[tuple[float, float]] = set()
    uniq: list[dict] = []
    for s in sorted(out, key=lambda x: (-x["highwayScore"], x["routeKm"], x["routeDistKm"])):
        key = (round(s["lat"], 4), round(s["lon"], 4))
        if key in seen:
            continue
        seen.add(key)
        uniq.append(s)

    hwy = [s for s in uniq if s["highwayScore"] >= 50]
    rest = sorted(
        [s for s in uniq if s["highwayScore"] < 50],
        key=lambda x: (x["routeDistKm"], x["routeKm"]),
    )
    keep = hwy + rest
    if len(keep) > 850:
        keep = hwy + rest[: max(0, 850 - len(hwy))]
    keep.sort(key=lambda x: (x["routeKm"], x["routeDistKm"]))

    data = {
        "car": "SEAT Leon 2022 1.5 TGI DSG",
        "cngKg": 17.3,
        "petrolL": 9,
        "defaults": {
            "cngKmFull": 370,
            "petrolKmFull": 140,
            "cngPer100": 4.7,
            "petrolPer100": 6.0,
            "reservePct": 12,
        },
        "note": (
            "CNG stations from CNG Stanice (cngcng.cz) — prices, hours, payment. "
            "Filtered to Nürnberg→Bari corridor + all Greece stations."
        ),
        "sourceVersion": parsed.get("version"),
        "stations": keep,
    }
    out_path = ROOT / "stations.json"
    out_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    by = {c: sum(1 for s in keep if s["country"] == c) for c in ("DE", "AT", "IT", "CH", "SI", "GR")}
    print(
        f"kept {len(keep)}  by={by}  hwy>={50}: {sum(1 for s in keep if s['highwayScore'] >= 50)}  "
        f"price={sum(1 for s in keep if s['price'])}  bytes={out_path.stat().st_size}"
    )


if __name__ == "__main__":
    main()
