"""Download fresh price/hours source files used by update_prices.py.

Vendors (apps) → feeds:
  TankerKönig       → MTS-K radius JSON (needs TANKERKOENIG_API_KEY) + cached tk_*.json
  Spritpreisrechner → live E-Control in update_prices.py (no dump)
  Prezzi Benzina    → MIMIT Osservaprezzi CSV
  Rifuel/TankyTank/Petroly (IT) → mappacarburanti.it CSV (MIMIT-derived)
"""
from __future__ import annotations

import base64
import json
import os
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PRICES = ROOT / "apk" / "prices"
APK = ROOT / "apk"

UA = {"User-Agent": "Mozilla/5.0 CNG-Planner/1.0"}

# Corridor hubs for TankerKönig radius pulls (DE petrol near CNG)
TK_HUBS = [
    ("nue", 49.45, 11.08),
    ("ing", 48.76, 11.42),
    ("muc", 48.14, 11.58),
    ("augs", 48.37, 10.90),
    ("ros", 47.86, 12.12),
]


def load_dotenv() -> dict[str, str]:
    env: dict[str, str] = {}
    path = ROOT / ".env"
    if not path.exists():
        return env
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, _, v = line.partition("=")
        env[k.strip()] = v.strip().strip('"').strip("'")
    return env


def fetch(url: str, dest: Path, timeout: int = 120) -> None:
    print("GET", url)
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = resp.read()
    dest.write_bytes(data)
    print(" ->", dest.name, len(data), "bytes")


def fetch_stanice() -> None:
    token = base64.b64encode(b"cngcng:numt$Ogyaknyn0").decode()
    url = "https://cngcng.cz/api/stations/all/0"
    print("GET", url)
    req = urllib.request.Request(url, headers={**UA, "Authorization": f"Basic {token}"})
    with urllib.request.urlopen(req, timeout=120) as resp:
        data = resp.read()
    (APK / "stations_api.json").write_bytes(data)
    raw = json.loads(data.decode("utf-8"))
    print(
        " -> stations_api.json",
        len(data),
        "bytes, version",
        raw.get("version"),
        "n",
        len(raw.get("stations") or []),
    )


def fetch_tankerkoenig(api_key: str) -> None:
    """Live TankerKönig (MTS-K) radius dumps around DE corridor cities."""
    if not api_key:
        print("TankerKönig: no TANKERKOENIG_API_KEY — keeping cached tk_*.json")
        return
    for name, lat, lon in TK_HUBS:
        qs = urllib.parse.urlencode(
            {
                "lat": f"{lat:.5f}",
                "lng": f"{lon:.5f}",
                "rad": "25",
                "sort": "dist",
                "type": "all",
                "apikey": api_key,
            }
        )
        url = f"https://creativecommons.tankerkoenig.de/json/list.php?{qs}"
        dest = PRICES / f"tk_{name}.json"
        try:
            fetch(url, dest, timeout=60)
            data = json.loads(dest.read_text(encoding="utf-8"))
            if not data.get("ok"):
                print("  WARN TankerKönig", name, data.get("message") or data)
        except Exception as e:
            print("  FAIL TankerKönig", name, e)


def main() -> None:
    PRICES.mkdir(parents=True, exist_ok=True)
    env = load_dotenv()
    env.update({k: v for k, v in os.environ.items() if k not in env})

    fetch_stanice()

    # Prezzi Benzina / Petroly IT — official MIMIT Osservaprezzi
    fetch(
        "https://www.mimit.gov.it/images/exportCSV/anagrafica_impianti_attivi.csv",
        PRICES / "anagrafica.csv",
    )
    fetch(
        "https://www.mimit.gov.it/images/exportCSV/prezzo_alle_8.csv",
        PRICES / "prezzo_alle_8.csv",
    )

    # Rifuel / TankyTank / Petroly-style IT dump (MIMIT-derived, includes metano)
    fetch(
        "https://mappacarburanti.it/data/stazioni-italia.csv",
        PRICES / "mappacarburanti.csv",
    )

    # Greece FuelGR scraper dump (not in the vendor list; corridor ferry leg)
    fetch(
        "https://github.com/athanasso/fuelGR-scraper/releases/latest/download/stations_latest.min.json",
        PRICES / "gr_stations_latest.min.json",
    )

    fetch("https://www.fisikon.gr/", PRICES / "fisikon.html")

    # TankerKönig live DE petrol (optional key)
    fetch_tankerkoenig(env.get("TANKERKOENIG_API_KEY") or "")

    print("Done feeds. Run: python update_prices.py && python build.py")
    print(
        "Vendors: Petroly, TankerKönig, Spritpreisrechner, Prezzi Benzina, TankyTank, Rifuel"
    )


if __name__ == "__main__":
    main()
