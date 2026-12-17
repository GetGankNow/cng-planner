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
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PRICES = ROOT / "apk" / "prices"
STATIONS = ROOT / "stations.json"

FISIKON_OWNED_NAMES = ("ανθούσα", "άνω λιόσια", "ανω λιοσια")

# Do not let Stanice overwrite fresher vendor / official overlays
VENDOR_CNG_SOURCES = frozenset(
    {
        "Prezzi Benzina",
        "Rifuel",
        "TankyTank",
        "Petroly",
        "Spritpreisrechner",
        "mimit.gov.it",  # legacy label
        "fisikon.gr",
        "fuelgr/deixto",
    }
)

# MIMIT occasionally publishes sentinel / typo Metano prices (e.g. 0.100, 4.999).
CNG_EUR_KG_MIN = 0.85
CNG_EUR_KG_MAX = 3.40
PETROL_EUR_L_MIN = 1.20
PETROL_EUR_L_MAX = 2.90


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
        return None
    try:
        return float(m.group(1))
    except ValueError:
        return None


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


def refresh_stanice_cng(stations: list[dict]) -> int:
    """Pull latest CNG cena + opening hours from stations_api.json by staniceId."""
    path = ROOT / "apk" / "stations_api.json"
    if not path.exists():
        return 0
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
        }
    n_price = 0
    n_hours = 0
    for s in stations:
        sid = s.get("staniceId")
        row = by_id.get(sid)
        if not row:
            continue
        cena = row["cena"]
        cena_val = parse_cena_eur(cena)
        if (
            cena
            and cena_val is not None
            and plausible_cng_eur_kg(cena_val)
            and not re.match(r"^0([.,]0+)?\s*€", cena)
            and cena not in ("0 €/kg", "0")
        ):
            # Don't overwrite fresher vendor / official CNG — still refresh hours below
            if s.get("priceSource") not in VENDOR_CNG_SOURCES:
                s["price"] = f"{cena_val:.3f} €/kg"
                s["priceSource"] = "stanice"
                s["priceUpdated"] = row["ts"] or date.today().isoformat()
                n_price += 1
        # Never clobber hours already enriched from Google Places
        if row["hours"] and s.get("hoursSource") != "google":
            if s.get("hours") != row["hours"]:
                n_hours += 1
            s["hours"] = row["hours"]
            s["hoursSource"] = "stanice"
            s["hoursUpdated"] = date.today().isoformat()
        if row["payment"]:
            s["payment"] = row["payment"]
    print(f"Stanice CNG prices refreshed: {n_price}; hours updated: {n_hours}")
    return n_price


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


def match_spritpreisrechner(stations: list[dict]) -> tuple[int, int]:
    """Spritpreisrechner (E-Control) — AT Super 95 + CNG at each corridor pin."""
    n_petrol = n_cng = 0
    at_sites = [s for s in stations if s.get("country") == "AT"]
    for s in at_sites:
        lat, lon = float(s["lat"]), float(s["lon"])
        # Petrol (SUP)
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

        # CNG (GAS)
        try:
            data_gas = _ec_search(lat, lon, "GAS")
        except Exception as e:
            print("Spritpreisrechner GAS fail", s.get("name"), e)
            data_gas = []
        time.sleep(0.2)
        best_gas = _ec_best(lat, lon, data_gas, "GAS", 250.0)
        if best_gas and plausible_cng_eur_kg(best_gas[0]):
            s["price"] = f"{best_gas[0]:.3f} €/kg"
            s["priceSource"] = "Spritpreisrechner"
            s["priceVendor"] = "Spritpreisrechner"
            s["priceUpdated"] = date.today().isoformat()
            s["priceMatchM"] = round(best_gas[1], 1)
            n_cng += 1
    print(
        f"Spritpreisrechner matches: petrol {n_petrol}/{len(at_sites)}, "
        f"CNG {n_cng}/{len(at_sites)}"
    )
    return n_petrol, n_cng


def update_fisikon_owned(stations: list[dict], price: str | None) -> int:
    if not price:
        price = "1.840 €/kg"
    n = 0
    for s in stations:
        if s.get("country") != "GR":
            continue
        name = (s.get("name") or "").lower()
        if any(k in name for k in FISIKON_OWNED_NAMES):
            s["price"] = price
            s["priceSource"] = "fisikon.gr"
            s["priceUpdated"] = date.today().isoformat()
            n += 1
    return n


def main() -> None:
    data = json.loads(STATIONS.read_text(encoding="utf-8"))
    stations = data["stations"]

    # Baseline CNG from Stanice dump, then overlay vendor feeds
    refresh_stanice_cng(stations)
    # Prezzi Benzina / Petroly (IT via MIMIT)
    it_u, it_miss, it_petrol = match_it(stations, load_mimit())
    # Rifuel / TankyTank / Petroly gap fill (mappacarburanti)
    mappa_cng, mappa_petrol = match_it_mappa(stations, load_mappacarburanti())
    fis_price = scrape_fisikon_cng_price()
    fis_n = update_fisikon_owned(stations, fis_price)
    print("Fisikon owned CNG", fis_price, "stations", fis_n)

    gr = load_gr_fuelgr()
    gr_petrol, gr_cng = match_gr_prices(stations, gr)
    # TankerKönig (DE petrol)
    de_petrol = match_de_petrol(stations, load_tankerkoenig())
    # Spritpreisrechner (AT petrol + CNG)
    at_petrol, at_cng = match_spritpreisrechner(stations)

    # Clear zero / sentinel / out-of-range CNG after overlays (keeps deals honest)
    zeros = 0
    cleared_bad = 0
    for s in stations:
        p = (s.get("price") or "").strip()
        val = parse_cena_eur(p)
        if re.match(r"^0([.,]0+)?\s*€", p) or p in ("0 €/kg", "0€/kg", "0"):
            s["price"] = ""
            zeros += 1
            p = ""
            val = None
        elif val is not None and not plausible_cng_eur_kg(val):
            # e.g. MIMIT 0.100 / 4.999 sentinels that slipped through older dumps
            s["price"] = ""
            s["priceSource"] = "cleared-implausible"
            cleared_bad += 1
            p = ""
            val = None
        if not p:
            s["price"] = ""
            if s.get("priceSource") in ("cleared-zero", "stanice-stale", "cleared-implausible", None, ""):
                s["priceSource"] = "unknown"
    print(f"cleared implausible CNG prices: {cleared_bad}")

    # Backfill gaps from Stanice when MIMIT/etc. was rejected as implausible
    backfill = 0
    path = ROOT / "apk" / "stations_api.json"
    if path.exists():
        raw = json.loads(path.read_text(encoding="utf-8"))
        by_id = {}
        for item in raw.get("stations") or []:
            if len(item) >= 12:
                by_id[item[0]] = (item[11] or "").strip()
        for s in stations:
            if (s.get("price") or "").strip():
                continue
            cena = by_id.get(s.get("staniceId"))
            val = parse_cena_eur(cena or "")
            if val is None or not plausible_cng_eur_kg(val):
                continue
            s["price"] = f"{val:.3f} €/kg"
            s["priceSource"] = "stanice-fallback"
            s["priceUpdated"] = date.today().isoformat()
            backfill += 1
    print(f"stanice fallback fills: {backfill}")

    only_petrol = sum(1 for s in stations if s.get("hasPetrol") and not (s.get("price") or "").strip())
    print("petrol-without-cng-price", only_petrol)

    data["note"] = (
        "Prices via Petroly, TankerKönig, Spritpreisrechner, "
        "Prezzi Benzina, TankyTank, Rifuel (official feeds)."
    )
    data["priceVendors"] = [
        "Petroly",
        "TankerKönig",
        "Spritpreisrechner",
        "Prezzi Benzina",
        "TankyTank",
        "Rifuel",
    ]
    data["pricesRefreshed"] = date.today().isoformat()
    STATIONS.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    print(
        f"IT CNG {it_u}/{it_miss} miss (+mappa {mappa_cng}), "
        f"IT petrol {it_petrol}+{mappa_petrol}, DE TankerKönig {de_petrol}, "
        f"GR petrol {gr_petrol}, GR CNG(fuelgr) {gr_cng}, "
        f"AT Spritpreisrechner petrol {at_petrol} CNG {at_cng}, zeros {zeros}"
    )
    print(
        "hasPetrol",
        sum(1 for s in stations if s.get("hasPetrol")),
        {
            c: sum(1 for s in stations if s.get("hasPetrol") and s.get("country") == c)
            for c in ("DE", "AT", "IT", "GR")
        },
    )
    for s in stations:
        if "νθού" in (s.get("name") or "") or "Παιανία" in (s.get("name") or ""):
            print(s.get("name"), s.get("price"), s.get("priceSource"), s.get("petrolPrice"))


if __name__ == "__main__":
    main()
