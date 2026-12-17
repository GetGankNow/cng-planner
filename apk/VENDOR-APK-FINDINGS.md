# Vendor apps — deep check (APK / APIs)

Checked 2026-12-17. Goal: learn which backends Petroly, TankerKönig, Spritpreisrechner, Prezzi Benzina, TankyTank, Rifuel hit, then keep our planner on the same official feeds.

## Download status (this machine)

| App | Package / store ID | APK download |
|-----|--------------------|--------------|
| **Petroly** | `tech.pertiller.petroly` | APKPure / APKCombo **403** (bot block) |
| **Tankerkönig²** | `de.bbapplications.tankerkoenig` | same 403 |
| **Spritpreis Österreich & DE** (3rd-party UI for spritpreisrechner.at) | `sprit.preis` | same 403 |
| **Prezzi Benzina** | `org.vernazza.androidfuel` | same 403; Uptodown gateway 502 |
| **Rifuel** (ex PienoSmart) | `com.pienosmart` | same 403 |
| **TankyTank** | iOS only (`id6777515281`) | **no Android APK** |
| **Tanky** (Android stand-in for Italy fuel map) | `com.navicomp.fuelgas` | same 403 |

APKs were **not** pulled in this session. Disassembly (jadx/apktool) is pending a manual download into `apk/vendors/`. Until then, findings below are from **Play / App Store disclosures** + our live feed probes (already wired in `update_prices.py`).

## What each app says it uses (authoritative for our mapping)

| App | Region | Published upstream | Our planner feed | CNG? |
|-----|--------|--------------------|------------------|------|
| **TankerKönig** | DE | MTS-K via Tankerkönig API (`creativecommons.tankerkoenig.de`) | `tk_*.json` / optional `TANKERKOENIG_API_KEY` | **No** (petrol only) |
| **Spritpreisrechner** / `sprit.preis` | AT (+ DE petrol in 3rd-party) | E-Control `spritpreisrechner.at` / `api.e-control.at` | Live SUP + GAS | **Yes (GAS)** |
| **Prezzi Benzina** | IT | MIMIT Osservaprezzi (+ community reports) | MIMIT CSV | **Yes (Metano)** |
| **Petroly** | Multi-EU | Explicitly: UK Fuel Finder, DE MTS-K, IT MIMIT, station operators | Same country feeds | CNG only where upstream has it |
| **TankyTank** (iOS) | Multi-EU | App Store: Tankerkönig, FR gov, E-Control, **MIMIT**, ES/PT/SI/HR/DK portals | Same | Petrol-focused; IT Metano via MIMIT |
| **Rifuel** | Multi-EU | Independent aggregator; IT heavy → MIMIT-class open data | MIMIT + mappacarburanti | Claims CNG |
| **Tanky** Android | IT+ | Not fully disclosed; Italy → MIMIT-class | MIMIT | Metano listed in Play text |

## API notes (known without fresh APK)

### TankerKönig
Public documented API — no APK required:

```
GET https://creativecommons.tankerkoenig.de/json/list.php
  ?lat=&lng=&rad=&sort=dist&type=all&apikey=
```

Fuel types: `e5`, `e10`, `diesel`. **No CNG field.**

### Spritpreisrechner / E-Control
Public HTTP JSON (used live in `update_prices.py`):

```
GET https://api.e-control.at/sprit/1.0/search/gas-stations/by-address
  ?latitude=&longitude=&fuelType=SUP|DIE|GAS&includeClosed=true
```

`GAS` → CNG €/kg. Third-party apps wrapping this feed are restricted by E-Control ToS for redistribution; we only query at our own AT CNG pins for personal trip planning.

### Prezzi Benzina / Petroly IT / Rifuel IT / TankyTank IT
Official bulk:

```
https://www.mimit.gov.it/images/exportCSV/anagrafica_impianti_attivi.csv
https://www.mimit.gov.it/images/exportCSV/prezzo_alle_8.csv
```

`descCarburante=Metano` / `L-GNC`. Community apps may add user-reported prices on private backends — those are **not** open; do not scrape private app APIs without ToS clearance. Prefer MIMIT.

### Petroly
Play text: multi-country official sources. Likely a private BFF in front of those feeds (typical for Flutter/RN apps). Without APK strings we do **not** call Petroly’s private host — we call the same official sources.

## Manual next step (when you can download)

1. Save APKs under `apk/vendors/{name}.apk` (gitignored via `apk/**` except scripts).
2. `jadx -d apk/vendors/{name}_src apk/vendors/{name}.apk`
3. Grep: `https://`, `api.`, `Authorization`, `apikey`, `mimit`, `tankerkoenig`, `e-control`, `baseUrl`.
4. Append endpoint tables here; only adopt feeds that are **official / documented / ToS-ok**.

## Conclusion for the planner

No private app API is required for correct corridor prices. The €1.10 bug was stale Stanice, not a missing vendor API. Keep freshest-pick on MIMIT / E-Control / Tankerkönig / FuelGR as implemented.
