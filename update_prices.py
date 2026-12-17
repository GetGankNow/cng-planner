"""Attach live CNG + petrol prices to corridor stations.

Vendors (consumer apps) → official feeds we actually hit:
  TankerKönig       → DE petrol (E10/E5) via MTS-K / tankerkoenig.de
  Spritpreisrechner → AT Super 95 + CNG (GAS) via E-Control sprit API
  Prezzi Benzina    → IT Metano + Benzina via MIMIT Osservaprezzi CSV
  Rifuel / TankyTank / Petroly (IT) → MIMIT-derived mappacarburanti.it CSV

Also: Stanice / FuelGR / Fisikon for CNG gaps outside those vendors.
"""
from __future__ import annotations

import csv
import json
import math
import re
import time
import urllib.parse
import urllib.request
from datetime import date, datetime, timezone
from pathlib import Path


def utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)

ROOT = Path(__file__).resolve().parent
PRICES = ROOT / "apk" / "prices"
STATIONS = ROOT / "stations.json"

FISIKON_OWNED_NAMES = ("ανθούσα", "άνω λιόσια", "ανω λιοσια")

# Floor raised after audit: Stanice still serves ~1.10 €/kg with 2024–2025 stamps.
# Live AT/GR + recent DE corridor sit ≥ ~1.35; MIMIT sentinels are 0.100 / 4.999.
CNG_EUR_KG_MIN = 1.25
CNG_EUR_KG_MAX = 3.40
PETROL_EUR_L_MIN = 1.20
PETROL_EUR_L_MAX = 2.90

# Stanice CNG timestamps on this corridor are almost all >1 year old — drop them.
STANICE_MAX_AGE_DAYS = 120
# Soft cap for any source (MIMIT is daily; drop abandoned plant updates).
CNG_MAX_AGE_DAYS = 90
# E-Control often lists Autobahn CNG (e.g. Matrei A13 ENI) with empty prices[].
# Allow a longer Stanice quote for that pin only when we confirm co-location.
# Matrei A13 ENI last Stanice quote is ~2025-01 (~700d); keep a long cap only for
# E-Control co-located + empty-price Autobahn pins.
STANICE_AT_UNPUBLISHED_MAX_AGE_DAYS = 800
EC_COLOCATED_EMPTY_M = 150.0
EC_AREA_GAS_M = 8000.0
# E-Control only attaches amounts for the ~5 cheapest GAS hits in a search.
# Expensive Autobahn pins (Matrei A13) come back with prices=[] near themselves,
# but return a live amount when the search center is sparse/south (e.g. Bolzano).
# Degrees ≈ km/111; offsets chosen to pull Matrei into a short priced result set.
EC_PRICE_RECOVERY_OFFSETS_DEG = (
    (-0.64, 0.0),   # ~70 km S
    (-0.55, 0.08),
    (-0.55, -0.08),
    (-0.45, 0.0),
    (0.0, 0.45),
    (0.0, -0.45),
)

# Higher rank wins only when timestamps are within TIE_HOURS.
SOURCE_RANK = {
    "Spritpreisrechner": 100,
    "Prezzi Benzina": 90,
    "Rifuel": 80,
    "TankyTank": 75,
    "Petroly": 70,
    "fuelgr/deixto": 65,
    "fisikon.gr": 60,
    "mimit.gov.it": 90,
    "stanice": 20,
    "stanice-fallback": 10,
    "Spritpreisrechner-area": 40,
}
TIE_HOURS = 36


def plausible_cng_eur_kg(price: float) -> bool:
    return CNG_EUR_KG_MIN <= float(price) <= CNG_EUR_KG_MAX


def plausible_petrol_eur_l(price: float) -> bool:
    return PETROL_EUR_L_MIN <= float(price) <= PETROL_EUR_L_MAX


def parse_cena_eur(cena: str) -> float | None:
    """Parse Stanice-style '1.359 €/kg' (or comma decimals)."""
    if not cena:
        return None
    m = re.search(r"(\d+(?:[.,]\d+)?)\s*€", str(cena).replace(",", "."))
    if not m:
        m = re.search(r"(\d+(?:[.,]\d+)?)", str(cena).replace(",", "."))
    if not m:
        return None
    try:
        return float(m.group(1))
    except ValueError:
        return None


def parse_price_dt(raw: str | None) -> datetime | None:
    """Parse MIMIT / Stanice / ISO / FuelGR timestamps → naive UTC-ish datetime."""
    if not raw:
        return None
    s = str(raw).strip()
    if not s:
        return None
    for fmt in (
        "%d/%m/%Y %H:%M:%S",
        "%d/%m/%Y",
        "%Y-%m-%dT%H:%M:%S.%fZ",
        "%Y-%m-%dT%H:%M:%SZ",
        "%Y-%m-%dT%H:%M:%S.%f",
        "%Y-%m-%dT%H:%M:%S",
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%d",
    ):
        try:
            return datetime.strptime(s[:26].replace("Z", ""), fmt.replace("Z", ""))
        except ValueError:
            continue
    try:
        return datetime.fromisoformat(s.replace("Z", "+00:00")).replace(tzinfo=None)
    except ValueError:
        return None


def format_price_dt(dt: datetime | None, fallback: str | None = None) -> str:
    if dt:
        return dt.strftime("%Y-%m-%dT%H:%M:%S")
    return fallback or date.today().isoformat()


def clear_cng(s: dict, reason: str) -> None:
    s["price"] = ""
    s["priceSource"] = reason
    s.pop("priceVendor", None)
    s.pop("priceMatchM", None)
    s.pop("priceUpdated", None)
    s.pop("priceAgeDays", None)


def scrape_fisikon_cng_price() -> str | None:
    path = PRICES / "fisikon.html"
    if not path.exists():
        return None
    html = path.read_text(encoding="utf-8", errors="replace")
    m = re.search(
        r"Ανθούσας και των Άνω Λιοσίων.*?είναι\s+([\d]+[.,][\d]+)\s*€/kg",
        html,
        re.S,
    )
    if not m:
        m = re.search(r"είναι\s+([\d]+[.,][\d]+)\s*€/kg", html)
    if not m:
        return None
    val = m.group(1).replace(",", ".")
    return f"{float(val):.3f} €/kg"


def hav_m(a: tuple[float, float], b: tuple[float, float]) -> float:
    R = 6371000.0
    to = math.pi / 180
    d_lat = (b[0] - a[0]) * to
    d_lon = (b[1] - a[1]) * to
    lat1 = a[0] * to
    lat2 = b[0] * to
    h = math.sin(d_lat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(d_lon / 2) ** 2
    return 2 * R * math.asin(min(1.0, math.sqrt(h)))


def http_json(url: str, timeout: int = 30) -> object:
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0", "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


_BRAND_TOKEN = re.compile(
    r"\b(aral|esso|shell|agip|eni|omv|avia|bp|total(?:energies)?|q8|gutmann|"
    r"jet|orinox|star|hem|westfalen|bft|tamoil|ip|api|fisikon|sefe|verbio|"
    r"tankpool24|globus|bayaria|bavaria)\b",
    re.I,
)
_BRAND_SPECIAL = {
    "eni": "ENI",
    "omv": "OMV",
    "bp": "BP",
    "q8": "Q8",
    "ip": "IP",
    "api": "API",
    "agip": "Agip",
    "aral": "Aral",
    "esso": "Esso",
    "shell": "Shell",
    "avia": "AVIA",
    "total": "TotalEnergies",
    "totalenergies": "TotalEnergies",
    "gutmann": "Gutmann",
    "fisikon": "Fisikon",
    "sefe": "SEFE",
    "verbio": "VERBIO",
    "tankpool24": "tankpool24",
    "bavaria": "BAVARIA",
    "bayaria": "BAVARIA",
}
_FUELFLASH_BRANDS: list[str] | None = None


def load_fuelflash_brands() -> list[str]:
    """Brand taxonomy from Fuel Flash APK config (not live prices)."""
    global _FUELFLASH_BRANDS
    if _FUELFLASH_BRANDS is not None:
        return _FUELFLASH_BRANDS
    path = ROOT / "apk" / "fuelflash_brands.json"
    if not path.exists():
        _FUELFLASH_BRANDS = []
        return _FUELFLASH_BRANDS
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        brands = [str(b).strip() for b in (data.get("brands") or []) if str(b).strip()]
    except (OSError, json.JSONDecodeError, TypeError):
        brands = []
    # longest first so "TotalEnergies Autohof" wins over "TOTAL"
    brands.sort(key=len, reverse=True)
    _FUELFLASH_BRANDS = brands
    return _FUELFLASH_BRANDS


def match_fuelflash_brand(text: str) -> str:
    raw = (text or "").strip()
    if not raw:
        return ""
    # Prefer exact / whole-token matches; skip 1–2 letter brands ("T") that false-hit.
    for brand in load_fuelflash_brands():
        b = brand.strip()
        if len(b) < 3:
            continue
        if re.search(rf"(?<![A-Za-z0-9]){re.escape(b)}(?![A-Za-z0-9])", raw, re.I):
            return b
    return ""


_JUNK_BRANDS = {
    "t",
    "sb",
    "go",
    "ed",
    "na",
    "n/a",
    "tankstelle",
    "station",
    "cng",
    "unknown",
    "petrol",
    "gas station",
}


def normalize_brand(raw: str) -> str:
    text = (raw or "").strip()
    if not text or len(text) < 3:
        return ""
    if text.lower() in _JUNK_BRANDS:
        return ""
    ff = match_fuelflash_brand(text)
    if ff and len(ff) >= 3 and ff.lower() not in _JUNK_BRANDS:
        return ff
    m = _BRAND_TOKEN.search(text)
    if m:
        key = m.group(1).lower()
        return _BRAND_SPECIAL.get(key, m.group(1).title())
    # Google / Bandiera labels that are already short brand names
    if len(text) <= 36 and "\n" not in text and text.lower() not in _JUNK_BRANDS:
        return text
    clipped = text[:36].rstrip(" -–,/")
    return "" if len(clipped) < 3 or clipped.lower() in _JUNK_BRANDS else clipped


def infer_station_brand(s: dict) -> str:
    # Prefer place/feed names over a previously stored weak brand
    for key in ("googleName", "name", "brand"):
        b = normalize_brand(str(s.get(key) or ""))
        if not b:
            continue
        if match_fuelflash_brand(b) or _BRAND_TOKEN.search(b):
            return normalize_brand(b)
    for key in ("googleName", "brand", "name"):
        b = normalize_brand(str(s.get(key) or ""))
        if b:
            return b
    return ""


def sync_station_brands(stations: list[dict]) -> int:
    n = 0
    load_fuelflash_brands()
    for s in stations:
        brand = infer_station_brand(s)
        prev = (s.get("brand") or "").strip()
        if brand != prev:
            if brand:
                s["brand"] = brand
            else:
                s.pop("brand", None)
            n += 1
    print(f"Station brands set/updated: {n}")
    return n


def load_mimit() -> dict[int, dict]:
    anag: dict[int, dict] = {}
    with (PRICES / "anagrafica.csv").open(encoding="utf-8", errors="replace", newline="") as f:
        f.readline()
        for row in csv.DictReader(f, delimiter="|"):
            try:
                iid = int(row["idImpianto"])
                anag[iid] = {
                    "lat": float(row["Latitudine"]),
                    "lon": float(row["Longitudine"]),
                    "name": (row.get("Nome Impianto") or "").strip(),
                    "brand": normalize_brand(row.get("Bandiera") or ""),
                }
            except (KeyError, TypeError, ValueError):
                continue

    cng: dict[int, dict] = {}
    petrol: dict[int, dict] = {}
    with (PRICES / "prezzo_alle_8.csv").open(encoding="utf-8", errors="replace", newline="") as f:
        f.readline()
        for row in csv.DictReader(f, delimiter="|"):
            fuel = (row.get("descCarburante") or "").strip().lower()
            try:
                iid = int(row["idImpianto"])
                price = float(row["prezzo"])
            except (KeyError, TypeError, ValueError):
                continue
            is_self = str(row.get("isSelf", "0")).strip() in ("1", "true", "True")
            dt = (row.get("dtComu") or "").strip()
            if fuel in ("metano", "l-gnc"):
                if not plausible_cng_eur_kg(price):
                    continue
                rank = (0 if fuel == "metano" else 1, price, 0 if is_self else 1)
                prev = cng.get(iid)
                if prev is None or rank < prev["rank"]:
                    cng[iid] = {"rank": rank, "price": price, "dt": dt}
            elif fuel == "benzina":
                if not plausible_petrol_eur_l(price):
                    continue
                rank = (0 if is_self else 1, price)
                prev = petrol.get(iid)
                if prev is None or rank < prev["rank"]:
                    petrol[iid] = {"rank": rank, "price": price, "self": is_self, "dt": dt}

    out: dict[int, dict] = {}
    for iid, p in cng.items():
        a = anag.get(iid)
        if not a:
            continue
        row = {**a, "id": iid, "cng": p["price"], "dt": p["dt"]}
        if iid in petrol:
            row["petrol"] = petrol[iid]["price"]
            row["petrolSelf"] = petrol[iid]["self"]
        out[iid] = row
    print(
        f"Prezzi Benzina (MIMIT) CNG {len(out)}  "
        f"+Benzina {sum(1 for v in out.values() if 'petrol' in v)}"
    )
    return out


def load_mappacarburanti() -> list[dict]:
    """Rifuel / TankyTank / Petroly-style IT dump (MIMIT-derived metano+benzina)."""
    path = PRICES / "mappacarburanti.csv"
    if not path.exists():
        print("mappacarburanti.csv missing — skip Rifuel/TankyTank/Petroly IT overlay")
        return []
    by_id: dict[str, dict] = {}
    with path.open(encoding="utf-8", errors="replace", newline="") as f:
        for row in csv.DictReader(f):
            iid = (row.get("id_impianto") or "").strip()
            if not iid:
                continue
            try:
                lat = float(row["lat"])
                lon = float(row["lng"])
                price = float(row["price"])
            except (KeyError, TypeError, ValueError):
                continue
            fuel = (row.get("fuel_type") or "").strip().lower()
            dt = (row.get("updated_at") or "").strip()
            slot = by_id.setdefault(
                iid,
                {
                    "id": iid,
                    "lat": lat,
                    "lon": lon,
                    "name": (row.get("station_name") or "").strip(),
                    "brand": (row.get("brand") or "").strip(),
                    "dt": dt,
                },
            )
            if fuel == "metano" and plausible_cng_eur_kg(price):
                prev = slot.get("cng")
                if prev is None or price < prev:
                    slot["cng"] = price
                    if dt:
                        slot["dt"] = dt
            elif fuel == "benzina" and plausible_petrol_eur_l(price):
                prev = slot.get("petrol")
                if prev is None or price < prev:
                    slot["petrol"] = price
                    slot["petrolSelf"] = True
    out = [v for v in by_id.values() if "cng" in v or "petrol" in v]
    print(
        f"Rifuel/TankyTank/Petroly (mappacarburanti) sites {len(out)} "
        f"(cng {sum(1 for x in out if 'cng' in x)}, "
        f"petrol {sum(1 for x in out if 'petrol' in x)})"
    )
    return out


def bucket_put(buckets: dict, lat: float, lon: float, item: dict) -> None:
    key = (int(lat * 50), int(lon * 50))
    buckets.setdefault(key, []).append(item)


def bucket_get(buckets: dict, lat: float, lon: float) -> list:
    key = (int(lat * 50), int(lon * 50))
    out: list = []
    for di in (-1, 0, 1):
        for dj in (-1, 0, 1):
            out.extend(buckets.get((key[0] + di, key[1] + dj), []))
    return out


def clear_petrol(s: dict) -> None:
    for k in ("petrolPrice", "petrolSelf", "hasPetrol", "petrolSource", "petrolMatchM"):
        s.pop(k, None)


def match_it(stations: list[dict], mimit: dict[int, dict]) -> tuple[int, int, int]:
    """Prezzi Benzina — primary IT Metano + Benzina from MIMIT."""
    buckets: dict = {}
    for m in mimit.values():
        bucket_put(buckets, m["lat"], m["lon"], m)

    updated = unmatched = with_petrol = 0
    for s in stations:
        if s.get("country") != "IT":
            continue
        clear_petrol(s)
        lat, lon = float(s["lat"]), float(s["lon"])
        best = None
        best_d = 500.0
        for m in bucket_get(buckets, lat, lon):
            d = hav_m((lat, lon), (m["lat"], m["lon"]))
            if d < best_d:
                best_d = d
                best = m
        if best is None:
            unmatched += 1
            s["priceSource"] = s.get("priceSource") or "stanice-stale"
            continue
        s["price"] = f"{best['cng']:.3f} €/kg"
        s["priceSource"] = "Prezzi Benzina"
        s["priceVendor"] = "Prezzi Benzina / Petroly"
        s["priceUpdated"] = best.get("dt") or date.today().isoformat()
        s["priceMatchM"] = round(best_d, 1)
        if best.get("brand"):
            s["brand"] = best["brand"]
        if "petrol" in best:
            s["hasPetrol"] = True
            s["petrolPrice"] = f"{best['petrol']:.3f} €/L"
            s["petrolSelf"] = bool(best.get("petrolSelf"))
            s["petrolSource"] = "Prezzi Benzina"
            with_petrol += 1
        else:
            s["hasPetrol"] = False
        updated += 1
    return updated, unmatched, with_petrol


def match_it_mappa(stations: list[dict], rows: list[dict]) -> tuple[int, int]:
    """Rifuel / TankyTank / Petroly — fill IT gaps from mappacarburanti CSV."""
    if not rows:
        return 0, 0
    buckets: dict = {}
    for m in rows:
        bucket_put(buckets, m["lat"], m["lon"], m)
    filled_cng = filled_petrol = 0
    for s in stations:
        if s.get("country") != "IT":
            continue
        lat, lon = float(s["lat"]), float(s["lon"])
        best = None
        best_d = 500.0
        for m in bucket_get(buckets, lat, lon):
            d = hav_m((lat, lon), (m["lat"], m["lon"]))
            if d < best_d:
                best_d = d
                best = m
        if not best:
            continue
        need_cng = not (s.get("price") or "").strip()
        need_petrol = not s.get("hasPetrol")
        if need_cng and "cng" in best:
            s["price"] = f"{best['cng']:.3f} €/kg"
            s["priceSource"] = "Rifuel"
            s["priceVendor"] = "Rifuel / TankyTank / Petroly"
            s["priceUpdated"] = best.get("dt") or date.today().isoformat()
            s["priceMatchM"] = round(best_d, 1)
            filled_cng += 1
        if need_petrol and "petrol" in best:
            s["hasPetrol"] = True
            s["petrolPrice"] = f"{best['petrol']:.3f} €/L"
            s["petrolSelf"] = bool(best.get("petrolSelf", True))
            s["petrolSource"] = "TankyTank"
            s["petrolMatchM"] = round(best_d, 1)
            filled_petrol += 1
    print(f"Rifuel/TankyTank gap fills: CNG {filled_cng}, petrol {filled_petrol}")
    return filled_cng, filled_petrol


def load_tankerkoenig() -> list[dict]:
    out: list[dict] = []
    seen: set[str] = set()
    for f in sorted(PRICES.glob("tk_*.json")):
        try:
            data = json.loads(f.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            continue
        if not data.get("ok"):
            continue
        for s in data.get("stations") or []:
            sid = s.get("id")
            if not sid or sid in seen:
                continue
            e10, e5 = s.get("e10"), s.get("e5")
            petrol = grade = None
            if isinstance(e10, (int, float)) and e10 > 0:
                petrol, grade = float(e10), "E10"
            elif isinstance(e5, (int, float)) and e5 > 0:
                petrol, grade = float(e5), "E5"
            if petrol is None:
                continue
            seen.add(sid)
            out.append(
                {
                    "id": sid,
                    "lat": float(s["lat"]),
                    "lon": float(s["lng"]),
                    "petrol": petrol,
                    "grade": grade,
                    "brand": normalize_brand(s.get("brand") or s.get("name") or ""),
                }
            )
    print(f"TankerKönig cached: {len(out)}")
    return out


def match_de_petrol(stations: list[dict], tk: list[dict]) -> int:
    """TankerKönig — DE petrol co-located with CNG."""
    buckets: dict = {}
    for t in tk:
        bucket_put(buckets, t["lat"], t["lon"], t)
    n = 0
    for s in stations:
        if s.get("country") != "DE":
            continue
        if s.get("hasPetrol") and s.get("petrolSource") in (
            "Prezzi Benzina",
            "mimit.gov.it",
        ):
            continue
        lat, lon = float(s["lat"]), float(s["lon"])
        best = None
        best_d = 120.0
        for t in bucket_get(buckets, lat, lon):
            d = hav_m((lat, lon), (t["lat"], t["lon"]))
            if d < best_d:
                best_d = d
                best = t
        if not best:
            continue
        s["hasPetrol"] = True
        s["petrolPrice"] = f"{best['petrol']:.3f} €/L ({best['grade']})"
        s["petrolSelf"] = True
        s["petrolSource"] = "TankerKönig"
        s["petrolMatchM"] = round(best_d, 1)
        if best.get("brand") and not (s.get("brand") or "").strip():
            s["brand"] = best["brand"]
        n += 1
    print(f"TankerKönig petrol matches: {n}")
    return n


def load_gr_fuelgr() -> list[dict]:
    path = PRICES / "gr_stations_latest.min.json"
    if not path.exists():
        print("GR dump missing:", path)
        return []
    raw = json.loads(path.read_text(encoding="utf-8"))
    out = []
    for s in raw:
        try:
            lat = float(s["lat"])
            lon = float(s["lng"])
        except (KeyError, TypeError, ValueError):
            continue
        prices = s.get("p") or {}
        row = {
            "lat": lat,
            "lon": lon,
            "dt": s.get("dt") or "",
            "brand": s.get("b") or "",
            "name": s.get("n") or "",
        }
        u95 = prices.get("u95")
        cng = prices.get("cng")
        if isinstance(u95, (int, float)) and u95 > 0:
            row["petrol"] = float(u95)
        if isinstance(cng, (int, float)) and plausible_cng_eur_kg(float(cng)):
            row["cng"] = float(cng)
        if "petrol" in row or "cng" in row:
            out.append(row)
    print(
        f"GR FuelGR sites: {len(out)} "
        f"(petrol {sum(1 for x in out if 'petrol' in x)}, cng {sum(1 for x in out if 'cng' in x)})"
    )
    return out


def nearest_gr(lat: float, lon: float, buckets: dict, max_m: float) -> tuple[dict | None, float]:
    best = None
    best_d = max_m
    for g in bucket_get(buckets, lat, lon):
        d = hav_m((lat, lon), (g["lat"], g["lon"]))
        if d < best_d:
            best_d = d
            best = g
    return best, best_d


def match_gr_prices(stations: list[dict], gr: list[dict]) -> tuple[int, int]:
    """Attach GR petrol (95) and CNG from FuelGR dump by coords."""
    buckets: dict = {}
    for g in gr:
        bucket_put(buckets, g["lat"], g["lon"], g)
    n_petrol = n_cng = 0
    for s in stations:
        if s.get("country") != "GR":
            continue
        lat, lon = float(s["lat"]), float(s["lon"])
        # petrol: allow a bit of offset vs CNG island
        best, best_d = nearest_gr(lat, lon, buckets, 400.0)
        if best and "petrol" in best:
            s["hasPetrol"] = True
            s["petrolPrice"] = f"{best['petrol']:.3f} €/L (95)"
            s["petrolSelf"] = True
            s["petrolSource"] = "fuelgr/deixto"
            s["petrolMatchM"] = round(best_d, 1)
            n_petrol += 1
        # CNG: FuelGR is fresher than Stanice for GR (skip Fisikon-owned)
        best_c, d_c = nearest_gr(lat, lon, buckets, 150.0)
        if (
            best_c
            and "cng" in best_c
            and plausible_cng_eur_kg(best_c["cng"])
            and s.get("priceSource") != "fisikon.gr"
        ):
            s["price"] = f"{best_c['cng']:.3f} €/kg"
            s["priceSource"] = "fuelgr/deixto"
            s["priceUpdated"] = best_c.get("dt") or date.today().isoformat()
            n_cng += 1
    return n_petrol, n_cng


def load_stanice_by_id() -> dict:
    path = ROOT / "apk" / "stations_api.json"
    if not path.exists():
        return {}
    raw = json.loads(path.read_text(encoding="utf-8"))
    by_id = {}
    for item in raw.get("stations") or []:
        if len(item) < 14:
            continue
        by_id[item[0]] = {
            "cena": (item[11] or "").strip(),
            "hours": (item[6] or "").strip(),
            "payment": (item[12] or "").strip(),
            "ts": item[14] if len(item) > 14 else None,
            "country": (item[13] or "").strip() if len(item) > 13 else "",
        }
    return by_id


def refresh_stanice_meta(stations: list[dict], by_id: dict) -> int:
    """Refresh hours/payment from Stanice; CNG is handled by freshest-pick."""
    n_hours = 0
    for s in stations:
        row = by_id.get(s.get("staniceId"))
        if not row:
            continue
        if row["hours"] and s.get("hoursSource") != "google":
            if s.get("hours") != row["hours"]:
                n_hours += 1
            s["hours"] = row["hours"]
            s["hoursSource"] = "stanice"
            s["hoursUpdated"] = date.today().isoformat()
        if row["payment"]:
            s["payment"] = row["payment"]
    print(f"Stanice hours updated: {n_hours}")
    return n_hours


def cng_candidate(
    price: float,
    raw_dt: str | None,
    source: str,
    *,
    vendor: str | None = None,
    match_m: float | None = None,
    max_age_days: int = CNG_MAX_AGE_DAYS,
    now: datetime | None = None,
) -> dict | None:
    if not plausible_cng_eur_kg(price):
        return None
    now = now or utcnow()
    dt = parse_price_dt(raw_dt)
    if dt is None:
        # Unknown age → only accept non-Stanice (official daily dumps)
        if source.startswith("stanice"):
            return None
        dt = now
    age = (now - dt).days
    if age > max_age_days or age < -2:
        return None
    return {
        "price": float(price),
        "dt": dt,
        "raw_dt": raw_dt or format_price_dt(dt),
        "source": source,
        "vendor": vendor or source,
        "match_m": match_m,
        "rank": SOURCE_RANK.get(source, 50),
        "age_days": age,
    }


def pick_freshest_cng(cands: list[dict]) -> dict | None:
    """Newest timestamp wins; near-ties break by source rank."""
    ok = [c for c in cands if c]
    if not ok:
        return None
    ok.sort(key=lambda c: (c["dt"], c["rank"]), reverse=True)
    best = ok[0]
    for c in ok[1:]:
        hours = abs((best["dt"] - c["dt"]).total_seconds()) / 3600.0
        if hours <= TIE_HOURS and c["rank"] > best["rank"]:
            best = c
    return best


def apply_cng(s: dict, pick: dict | None, miss_reason: str = "unknown") -> None:
    if not pick:
        clear_cng(s, miss_reason)
        s.pop("priceNote", None)
        return
    s["price"] = f"{pick['price']:.3f} €/kg"
    s["priceSource"] = pick["source"]
    s["priceVendor"] = pick["vendor"]
    s["priceUpdated"] = pick["raw_dt"]
    s["priceAgeDays"] = pick["age_days"]
    if pick.get("match_m") is not None:
        s["priceMatchM"] = round(pick["match_m"], 1)
    else:
        s.pop("priceMatchM", None)
    vendor = (pick.get("vendor") or "").lower()
    if "unpublished" in vendor:
        s["priceNote"] = (
            "E-Control lists this Autobahn station but publishes no live CNG; "
            "showing last Stanice quote."
        )
    elif pick["source"] == "Spritpreisrechner-area":
        s["priceNote"] = (
            f"Nearest published AT CNG on Spritpreisrechner "
            f"(~{pick.get('match_m', 0):.0f} m); this pin has no live E-Control price."
        )
    else:
        s.pop("priceNote", None)


def gather_cng_candidates(
    stations: list[dict],
    *,
    stanice: dict,
    mimit: dict[int, dict],
    mappa: list[dict],
    gr: list[dict],
    fis_price: float | None,
    at_gas: dict[int, dict],
    at_meta: dict[int, dict] | None = None,
) -> list[list[dict]]:
    """Build per-station CNG quotes from every feed; caller picks freshest."""
    now = utcnow()
    at_meta = at_meta or {}
    out: list[list[dict]] = [[] for _ in stations]

    # Spatial indexes
    mimit_buckets: dict = {}
    for m in mimit.values():
        if "cng" not in m:
            continue
        bucket_put(mimit_buckets, m["lat"], m["lon"], m)
    mappa_buckets: dict = {}
    for m in mappa:
        if "cng" not in m:
            continue
        bucket_put(mappa_buckets, m["lat"], m["lon"], m)
    gr_buckets: dict = {}
    for g in gr:
        if "cng" not in g:
            continue
        bucket_put(gr_buckets, g["lat"], g["lon"], g)

    for i, s in enumerate(stations):
        cands: list[dict] = []
        lat, lon = float(s["lat"]), float(s["lon"])
        country = s.get("country")
        meta = at_meta.get(i) or {}
        empty_colocated = bool(meta.get("empty_colocated"))

        # Stanice (strict age — dump is largely stale)
        # Exception: AT pin co-located with E-Control station that publishes no CNG
        # (e.g. Matrei A13 ENI Autobahn) — allow a longer last-known Stanice quote.
        row = stanice.get(s.get("staniceId"))
        if row:
            val = parse_cena_eur(row.get("cena") or "")
            stanice_age_cap = (
                STANICE_AT_UNPUBLISHED_MAX_AGE_DAYS
                if country == "AT" and empty_colocated
                else STANICE_MAX_AGE_DAYS
            )
            c = cng_candidate(
                val or -1,
                row.get("ts"),
                "stanice",
                vendor=(
                    "Stanice (E-Control unpublished)"
                    if country == "AT" and empty_colocated
                    else "Stanice"
                ),
                max_age_days=stanice_age_cap,
                now=now,
            )
            if c:
                cands.append(c)

        # Prezzi Benzina (MIMIT) — IT
        if country == "IT":
            best = None
            best_d = 500.0
            for m in bucket_get(mimit_buckets, lat, lon):
                d = hav_m((lat, lon), (m["lat"], m["lon"]))
                if d < best_d:
                    best_d = d
                    best = m
            if best and "cng" in best:
                c = cng_candidate(
                    best["cng"],
                    best.get("dt"),
                    "Prezzi Benzina",
                    vendor="Prezzi Benzina / Petroly",
                    match_m=best_d,
                    now=now,
                )
                if c:
                    cands.append(c)

            best = None
            best_d = 500.0
            for m in bucket_get(mappa_buckets, lat, lon):
                d = hav_m((lat, lon), (m["lat"], m["lon"]))
                if d < best_d:
                    best_d = d
                    best = m
            if best and "cng" in best:
                c = cng_candidate(
                    best["cng"],
                    best.get("dt"),
                    "Rifuel",
                    vendor="Rifuel / TankyTank / Petroly",
                    match_m=best_d,
                    now=now,
                )
                if c:
                    cands.append(c)

        # FuelGR — GR
        if country == "GR":
            best = None
            best_d = 150.0
            for g in bucket_get(gr_buckets, lat, lon):
                d = hav_m((lat, lon), (g["lat"], g["lon"]))
                if d < best_d:
                    best_d = d
                    best = g
            if best and "cng" in best:
                c = cng_candidate(
                    best["cng"],
                    best.get("dt"),
                    "fuelgr/deixto",
                    vendor="FuelGR",
                    match_m=best_d,
                    now=now,
                )
                if c:
                    cands.append(c)
            name = (s.get("name") or "").lower()
            if fis_price is not None and any(k in name for k in FISIKON_OWNED_NAMES):
                c = cng_candidate(
                    fis_price,
                    date.today().isoformat(),
                    "fisikon.gr",
                    vendor="Fisikon",
                    now=now,
                )
                if c:
                    cands.append(c)

        # Spritpreisrechner — AT (pre-fetched)
        # Prefer same-site / close live price. For unpublished Autobahn pins
        # (empty E-Control prices but co-located), keep same-pin Stanice and skip
        # the distant "area" fill so Mieders doesn't overwrite Matrei.
        if country == "AT" and i in at_gas:
            g = at_gas[i]
            area_only = bool(g.get("area_only"))
            skip_area = area_only and empty_colocated and any(
                c.get("source") == "stanice" for c in cands
            )
            if g.get("price") is not None and not skip_area and (not area_only or not cands):
                c = cng_candidate(
                    g["price"],
                    g.get("dt") or date.today().isoformat(),
                    "Spritpreisrechner-area" if area_only else "Spritpreisrechner",
                    vendor=(
                        "Spritpreisrechner (nearest published CNG)"
                        if area_only
                        else "Spritpreisrechner"
                    ),
                    match_m=g.get("match_m"),
                    now=now,
                )
                if c:
                    cands.append(c)

        out[i] = cands
    return out


def _ec_search(lat: float, lon: float, fuel: str) -> list:
    qs = urllib.parse.urlencode(
        {
            "latitude": f"{lat:.6f}",
            "longitude": f"{lon:.6f}",
            "fuelType": fuel,
            "includeClosed": "true",
        }
    )
    url = f"https://api.e-control.at/sprit/1.0/search/gas-stations/by-address?{qs}"
    data = http_json(url)
    return data if isinstance(data, list) else []


def _ec_best(
    lat: float, lon: float, data: list, fuel: str, max_m: float
) -> tuple[float, float] | None:
    best = None
    best_d = max_m
    for st in data:
        loc = st.get("location") or {}
        try:
            slat = float(loc.get("latitude"))
            slon = float(loc.get("longitude"))
        except (TypeError, ValueError):
            continue
        d = hav_m((lat, lon), (slat, slon))
        amt = None
        for p in st.get("prices") or []:
            if p.get("fuelType") == fuel and isinstance(p.get("amount"), (int, float)):
                amt = float(p["amount"])
                break
        if amt is None or amt <= 0:
            continue
        if d < best_d:
            best_d = d
            best = (amt, d)
    return best


def _ec_colocated_empty(
    lat: float, lon: float, data: list, max_m: float
) -> dict | None:
    """Nearest E-Control station with an empty prices list (unpublished fuels)."""
    best = None
    best_d = max_m
    for st in data:
        prices = st.get("prices") or []
        if prices:
            # only treat as empty if no positive amounts at all
            if any(
                isinstance(p.get("amount"), (int, float)) and float(p["amount"]) > 0
                for p in prices
            ):
                continue
        loc = st.get("location") or {}
        try:
            slat = float(loc.get("latitude"))
            slon = float(loc.get("longitude"))
        except (TypeError, ValueError):
            continue
        d = hav_m((lat, lon), (slat, slon))
        if d < best_d:
            best_d = d
            best = {
                "id": st.get("id"),
                "name": st.get("name"),
                "address": loc.get("address"),
                "city": loc.get("city"),
                "match_m": d,
            }
    return best


def _ec_amt_for_id(data: list, station_id, fuel: str) -> float | None:
    for st in data:
        if st.get("id") != station_id:
            continue
        for p in st.get("prices") or []:
            if p.get("fuelType") == fuel and isinstance(p.get("amount"), (int, float)):
                amt = float(p["amount"])
                if amt > 0:
                    return amt
    return None


def _ec_recover_priced(
    lat: float, lon: float, station_id, fuel: str
) -> float | None:
    """Re-query from offset centers until station_id carries a live amount."""
    if station_id is None:
        return None
    for dlat, dlon in EC_PRICE_RECOVERY_OFFSETS_DEG:
        try:
            data = _ec_search(lat + dlat, lon + dlon, fuel)
        except Exception:
            continue
        time.sleep(0.15)
        amt = _ec_amt_for_id(data, station_id, fuel)
        if amt is not None:
            return amt
    return None


def match_spritpreisrechner(
    stations: list[dict],
) -> tuple[int, dict[int, dict], dict[int, dict]]:
    """Spritpreisrechner (E-Control) — AT Super 95 + CNG; flag unpublished Autobahn pins."""
    n_petrol = 0
    at_gas: dict[int, dict] = {}
    at_meta: dict[int, dict] = {}
    n_empty = 0
    n_area = 0
    for i, s in enumerate(stations):
        if s.get("country") != "AT":
            continue
        lat, lon = float(s["lat"]), float(s["lon"])
        try:
            data_sup = _ec_search(lat, lon, "SUP")
        except Exception as e:
            print("Spritpreisrechner SUP fail", s.get("name"), e)
            data_sup = []
        time.sleep(0.2)
        best_sup = _ec_best(lat, lon, data_sup, "SUP", 150.0)
        if best_sup and plausible_petrol_eur_l(best_sup[0]):
            s["hasPetrol"] = True
            s["petrolPrice"] = f"{best_sup[0]:.3f} €/L (Super 95)"
            s["petrolSelf"] = True
            s["petrolSource"] = "Spritpreisrechner"
            s["petrolMatchM"] = round(best_sup[1], 1)
            n_petrol += 1
        else:
            # Autobahn sites often omit petrol too — attach nearest published SUP
            area_sup = _ec_best(lat, lon, data_sup, "SUP", 5000.0)
            empty_sup = _ec_colocated_empty(lat, lon, data_sup, EC_COLOCATED_EMPTY_M)
            if area_sup and plausible_petrol_eur_l(area_sup[0]) and empty_sup:
                s["hasPetrol"] = True
                s["petrolPrice"] = f"{area_sup[0]:.3f} €/L (Super 95)"
                s["petrolSelf"] = True
                s["petrolSource"] = "Spritpreisrechner-area"
                s["petrolMatchM"] = round(area_sup[1], 1)
                n_petrol += 1

        try:
            data_gas = _ec_search(lat, lon, "GAS")
        except Exception as e:
            print("Spritpreisrechner GAS fail", s.get("name"), e)
            data_gas = []
        time.sleep(0.2)
        best_gas = _ec_best(lat, lon, data_gas, "GAS", 250.0)
        empty = _ec_colocated_empty(lat, lon, data_gas, EC_COLOCATED_EMPTY_M)
        recovered = None
        if empty and not (best_gas and best_gas[0] > 0):
            # Top-5 quirk: same pin often has prices=[] locally but a live amount
            # when searched from a sparse offset (Matrei A13 → 1.744 from Bolzano).
            recovered = _ec_recover_priced(lat, lon, empty.get("id"), "GAS")
            if recovered is not None and plausible_cng_eur_kg(recovered):
                at_gas[i] = {
                    "price": recovered,
                    "match_m": empty["match_m"],
                    "dt": date.today().isoformat(),
                    "area_only": False,
                    "recovered": True,
                }
                brand = normalize_brand(empty.get("name") or "")
                if brand and not (s.get("brand") or "").strip():
                    s["brand"] = brand
                print(
                    f"  E-Control recovered CNG @ {s.get('name')}: "
                    f"{empty.get('name')} {empty.get('address')} "
                    f"→ {recovered:.3f} €/kg (id {empty.get('id')})"
                )
            else:
                at_meta[i] = {
                    "empty_colocated": True,
                    "ecName": empty.get("name"),
                    "ecAddress": empty.get("address"),
                    "ecCity": empty.get("city"),
                    "ecMatchM": round(empty["match_m"], 1),
                }
                n_empty += 1
                print(
                    f"  E-Control unpublished CNG @ {s.get('name')}: "
                    f"{empty.get('name')} {empty.get('address')} "
                    f"({empty['match_m']:.0f} m)"
                )
        if i in at_gas:
            pass  # already recovered
        elif best_gas and best_gas[0] > 0:
            at_gas[i] = {
                "price": best_gas[0],
                "match_m": best_gas[1],
                "dt": date.today().isoformat(),
                "area_only": False,
            }
        else:
            area_gas = _ec_best(lat, lon, data_gas, "GAS", EC_AREA_GAS_M)
            if area_gas and area_gas[0] > 0:
                at_gas[i] = {
                    "price": area_gas[0],
                    "match_m": area_gas[1],
                    "dt": date.today().isoformat(),
                    "area_only": True,
                }
                n_area += 1
    n_recovered = sum(1 for g in at_gas.values() if g.get("recovered"))
    print(
        f"Spritpreisrechner: petrol {n_petrol}, "
        f"CNG close {sum(1 for g in at_gas.values() if not g.get('area_only'))}, "
        f"CNG area {n_area}, recovered {n_recovered}, "
        f"unpublished colocated {n_empty}"
    )
    return n_petrol, at_gas, at_meta


def main() -> None:
    data = json.loads(STATIONS.read_text(encoding="utf-8"))
    stations = data["stations"]
    now = utcnow()

    stanice = load_stanice_by_id()
    refresh_stanice_meta(stations, stanice)

    mimit = load_mimit()
    mappa = load_mappacarburanti()
    # Petrol overlays (CNG resolved separately by freshness)
    it_u, it_miss, it_petrol = match_it(stations, mimit)
    mappa_cng, mappa_petrol = match_it_mappa(stations, mappa)

    fis_raw = scrape_fisikon_cng_price()
    fis_price = parse_cena_eur(fis_raw) if fis_raw else None
    print("Fisikon owned CNG", fis_raw)

    gr = load_gr_fuelgr()
    gr_petrol, _gr_cng_ignored = match_gr_prices(stations, gr)
    de_petrol = match_de_petrol(stations, load_tankerkoenig())
    at_petrol, at_gas, at_meta = match_spritpreisrechner(stations)
    sync_station_brands(stations)

    # --- CNG: every feed → freshest plausible wins ---
    all_cands = gather_cng_candidates(
        stations,
        stanice=stanice,
        mimit=mimit,
        mappa=mappa,
        gr=gr,
        fis_price=fis_price,
        at_gas=at_gas,
        at_meta=at_meta,
    )
    src_counts: dict[str, int] = {}
    multi = 0
    cleared = 0
    low_cleared = 0
    for i, s in enumerate(stations):
        cands = all_cands[i]
        if len(cands) > 1:
            multi += 1
        pick = pick_freshest_cng(cands)
        if pick:
            apply_cng(s, pick)
            src_counts[pick["source"]] = src_counts.get(pick["source"], 0) + 1
        else:
            # Distinguish "had only stale/low quotes" vs never priced
            had_any = False
            row = stanice.get(s.get("staniceId"))
            if row:
                val = parse_cena_eur(row.get("cena") or "")
                if val is not None:
                    had_any = True
                    if val < CNG_EUR_KG_MIN:
                        low_cleared += 1
            apply_cng(s, None, "no-fresh-price" if had_any else "unknown")
            cleared += 1

    print(f"CNG freshest-pick: multi-source stations {multi}")
    print(f"CNG by source: {src_counts}")
    print(
        f"CNG cleared (no fresh plausible): {cleared} "
        f"(of which below €{CNG_EUR_KG_MIN}/kg floor: {low_cleared})"
    )

    # Sample conflicts: show when a rejected Stanice was cheaper/stale
    shown = 0
    for i, s in enumerate(stations):
        if shown >= 12:
            break
        row = stanice.get(s.get("staniceId"))
        if not row:
            continue
        stale_v = parse_cena_eur(row.get("cena") or "")
        if stale_v is None:
            continue
        pick = pick_freshest_cng(all_cands[i])
        if pick and pick["source"] != "stanice" and abs(pick["price"] - stale_v) >= 0.05:
            print(
                f"  pick {s.get('country')} {s.get('name')!r}: "
                f"{pick['price']:.3f} via {pick['source']} "
                f"(age {pick['age_days']}d) vs Stanice {stale_v:.3f} "
                f"@{row.get('ts')}"
            )
            shown += 1
        elif not pick and stale_v < CNG_EUR_KG_MIN:
            print(
                f"  drop {s.get('country')} {s.get('name')!r}: "
                f"Stanice {stale_v:.3f} @{row.get('ts')} (below floor / stale)"
            )
            shown += 1

    only_petrol = sum(
        1 for s in stations if s.get("hasPetrol") and not (s.get("price") or "").strip()
    )
    priced = sum(1 for s in stations if (s.get("price") or "").strip())
    print("priced CNG", priced, "/", len(stations), "petrol-without-cng", only_petrol)
    print(
        "hasPetrol",
        sum(1 for s in stations if s.get("hasPetrol")),
        {
            c: sum(1 for s in stations if s.get("hasPetrol") and s.get("country") == c)
            for c in ("DE", "AT", "IT", "GR")
        },
    )

    data["note"] = (
        "CNG = freshest plausible quote across Petroly / TankerKönig / "
        "Spritpreisrechner / Prezzi Benzina / TankyTank / Rifuel feeds "
        f"(floor €{CNG_EUR_KG_MIN}/kg; Stanice max age {STANICE_MAX_AGE_DAYS}d)."
    )
    data["priceVendors"] = [
        "Petroly",
        "TankerKönig",
        "Spritpreisrechner",
        "Prezzi Benzina",
        "TankyTank",
        "Rifuel",
    ]
    data["pricesRefreshed"] = now.date().isoformat()
    data["cngPriceRules"] = {
        "minEurKg": CNG_EUR_KG_MIN,
        "maxEurKg": CNG_EUR_KG_MAX,
        "staniceMaxAgeDays": STANICE_MAX_AGE_DAYS,
        "staniceAtUnpublishedMaxAgeDays": STANICE_AT_UNPUBLISHED_MAX_AGE_DAYS,
        "pick": "freshest-plausible",
    }
    STATIONS.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    print(
        f"IT petrol {it_petrol}+mappa{mappa_petrol} (legacy CNG match {it_u}/{it_miss} miss), "
        f"DE TankerKönig {de_petrol}, GR petrol {gr_petrol}, "
        f"AT Spritpreisrechner petrol {at_petrol}"
    )


if __name__ == "__main__":
    main()
