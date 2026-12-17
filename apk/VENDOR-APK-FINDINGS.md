# Vendor apps — APK / API findings

Checked 2026-12-17 from APKs you dropped (APKPure XAPKs → `apk/vendors/`).

| App | Package | Version | Artifact |
|-----|---------|---------|----------|
| **Petroly** | `tech.pertiller.petroly` | 67.0.0 | `Petroly_+Gas+Prices+Near+Me_67.0.0_APKPure.xapk` |
| **Spritpreis Ö + DE** (`sprit.preis`) | `sprit.preis` | 4.144 | `Gas+Stations+Austria+&+Germany_4.144_APKPure.xapk` |
| **Tankerkönig²** | `de.bbapplications.tankerkoenig` | 1.2.1 | `Tankerkönig²++günstig+&+direkt_1.2.1_APKPure.xapk` |

Still missing (not in this drop): Prezzi Benzina, Rifuel, Tanky / TankyTank.

## 1. Tankerkönig² (Flutter)

Native strings in `config.arm64_v8a.apk` → `lib/arm64-v8a/libapp.so`.

Backend host (private Tankerkönig “Datenschleuder” API v4):

| Method area | Path |
|-------------|------|
| Station search | `https://datenschleuder.tankerkoenig.de/api/v4/stations/search` |
| Station ids | `https://datenschleuder.tankerkoenig.de/api/v4/stations/ids` |
| Price history | `https://datenschleuder.tankerkoenig.de/api/v4/history` |
| Stats | `https://datenschleuder.tankerkoenig.de/api/v4/stats` |
| MTS-K complaint | `https://datenschleuder.tankerkoenig.de/api/v4/complaint` |

- App embeds a client `apikey=` in the binary (not reproduced here).
- Product site: `https://www.tankerkoenig.de`
- UI mentions forwarding feedback to **MTS-K** (Markttransparenzstelle).
- Fuels in UI: Super E5 / E10 / Diesel — **no CNG**.

**Planner:** keep using the **public** Creative Commons API  
`https://creativecommons.tankerkoenig.de/json/list.php` with your own `TANKERKOENIG_API_KEY`.  
Do **not** ship or call the embedded Datenschleuder key.

## 2. Spritpreis Ö + DE (`sprit.preis` / Tankpirat / Faxxe)

Native Android (multiple dex). Clear endpoints:

| Role | URL |
|------|-----|
| Official E-Control API | `https://api.e-control.at/sprit/1.0/` |
| Legacy spritpreisrechner servlet | `http://www.spritpreisrechner.at/ts/GasStationServlet` |
| Faxxe proxy (DE stations?) | `https://proxy.faxxe.at/stations/stationRequest` |
| Faxxe by id | `https://proxy.faxxe.at/getTankeById/{id}` |
| Geocode | `https://photon.faxxe.at` |
| App / legal | `https://app.tankpirat.at/spritpreis/` |

Copy in APK: prices come from E-Control; empty responses expected ~12:00–12:05.

**Planner:** already hits `api.e-control.at` for SUP + GAS at AT CNG pins. Correct. Skip Faxxe private proxy.

## 3. Petroly 67 (Ionic / Capacitor + InstantDB)

Private app backends:

| Host | Use |
|------|-----|
| `https://db.petroly.app` (+ `wss://db.petroly.app`) | InstantDB data layer |
| `https://route.petroly.app/api/car/stations` | Stations along car route |
| `https://route.petroly.app/api/routes` | Routing |
| `https://route.petroly.app/api/d` | (short path; routing helper) |
| `https://route.petroly.app/api/stats/currency-rates` | FX |
| `https://route.petroly.app/api/stats/weekday` | Stats |
| `https://geocode.petroly.app/api?q=` | Geocode |
| `https://alert.petroly.app/price-alerts` | Alerts |
| `https://report.petroly.app/reports` | Reports |

In-app **government source map** (same feeds we already use):

| Country | Attribution in APK |
|---------|---------------------|
| **AT** | E-Control Spritpreisrechner — `https://www.e-control.at/spritpreisrechner` |
| **DE** | Markttransparenzstelle für Kraftstoffe (MTS-K) |
| **IT** | Osservaprezzi Carburanti, **MIMIT** — `https://carburanti.mise.gov.it/ospzSearch/home` |
| FR / ES / PT / DK / GR / … | respective national portals |

Also mentions Creative Commons / OSM for brands & hours; MTS-K CC BY 4.0 for DE prices.

**Planner:** do **not** call Petroly’s private InstantDB/route hosts. Keep MIMIT CSV + E-Control + Tankerkönig public API.

## 4. Fuel Flash / Benzinpreis-Blitz 1.40.4

Package `de.mwwebwork.benzinpreisblitz` — APK you dropped 2026-12-17.

| Item | Value |
|------|--------|
| Private API base | `https://api.benzinpreis-blitz.de/app/v10` (was v9 in older builds) |
| Auth header name | `x-api-key` / `api-key` (client key not a usable open feed) |
| Other hosts | `https://www.benzinpreis-blitz.de`, `https://www.fuelflash.eu`, Ryd pay deep-link |
| Static asset | `assets/json/config.json` → brands / services / payments / per-country fuel ids |
| Website search | Server-rendered HTML (`?land=at&sorte=cng&suchfeld=…`); bulk fetch gets **403** |

Paths seen in binary (not a documented public station-price API):

- `/app/faqnew/?lang=`
- `/app/news/?lang=`
- `/newstation/`
- `/auth/login`

**CNG:** Austria searchable fuel set includes id **12** (matches website `sorte=cng`). FAQ: AT CNG/Super/Diesel from **E-Control**; DE Super/Diesel/E10 from **MTS-K**. No direct `api.e-control.at` / Tankerkönig / MIMIT URLs in the APK — the app talks only to their private backend, which redistributes those sources.

**Probed:** unauthenticated `/stations`, `/search`, `/list`, `/prices` → **404**. Do **not** wire `api.benzinpreis-blitz.de` into the planner.

**Useful extract:** brand taxonomy saved as `apk/fuelflash_brands.json` (168 brands) to improve station brand labels — not for live prices.

## APKMirror note

These packages are still **not** listed on APKMirror. You used APKPure XAPKs successfully.

## What this changes for CNG Planner

Price correctness unchanged — keep official feeds:

- DE petrol → Tankerkönig public API (already)
- AT petrol + CNG → E-Control (already)
- IT Metano + Benzina → MIMIT (already; Prezzi Benzina / Petroly IT attribution)

Brand display: fill `station.brand` from Google place name / MIMIT Bandiera / Tankerkönig brand / Fuel Flash brand list.

Optional later: live Tankerkönig refresh when `TANKERKOENIG_API_KEY` is set (already supported in `apk/refresh_feeds.py`).

## Manual next

When you have Prezzi Benzina / Rifuel / Tanky XAPKs, drop them the same way under Downloads (or `apk/vendors/`) and we can dissect those next.
