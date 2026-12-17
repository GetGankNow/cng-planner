# Where the latest CNG prices come from

Consumer apps do **not** expose public APIs. This planner hits the **same official open feeds** those apps display (or the closest open substitute), then keeps the **freshest plausible** quote per stop.

## By country (corridor)

| Country | Freshest usable source | Cadence | Notes |
|---------|------------------------|---------|-------|
| **IT** | **MIMIT Osservaprezzi** — `prezzo_alle_8.csv` + `anagrafica_impianti_attivi.csv` | Daily (~08:00 prior day in CSV); live per-station via Osservatorio | **Metano included** (€/kg). Apps Prezzi Benzina / Petroly / Rifuel / TankyTank all show this. Undocumented zone API exists; CSV is the durable open path. |
| **AT** | **E-Control Spritpreisrechner** — `api.e-control.at/sprit/1.0/...&fuelType=GAS` | Near-real-time for reported prices | **CNG reporting is voluntary.** Public API returns ~10 nearest stations but only attaches amounts for the **~5 cheapest** in that set. Expensive Autobahn pins (e.g. Matrei A13 ENI) come back with `prices: []` at their own coords, yet return a live amount when searched from a **sparse southern center** (Bolzano → Matrei **1.744 €/kg**). Official redistribution is limited to ARBÖ/ÖAMTC; the public endpoint is widely used anyway. |
| **DE** | **No official live CNG** | — | MTS-K / **TankerKönig** = Super E5/E10 + Diesel only. CNG is crowd/operator data: **gibgas** (commercial Europe DB + XML for licensees, no free public API), Stanice, app user reports. We use TankerKönig only for nearby **petrol**. |
| **GR** | **Fisikon / ΔΕΠΑ** weekly retail for owned sites; FuelGR mirrors the recommended price | Weekly | Greece fuel observatory does **not** track CNG. Fisikon publishes the weekly €/kg for Anthousa / Ano Liosia; other sites may diverge. |

## Vendor → feed map

| Vendor | Region | What we pull | Official / open feed |
|--------|--------|--------------|----------------------|
| **TankerKönig** | DE | Petrol (E10/E5) near CNG | MTS-K via `creativecommons.tankerkoenig.de` |
| **Spritpreisrechner** | AT | Super 95 + CNG (GAS) | E-Control sprit API (+ **offset recovery** for top-5-stripped Autobahn pins) |
| **Prezzi Benzina** | IT | Metano + Benzina | MIMIT Osservaprezzi daily CSV |
| **Rifuel** / **TankyTank** / **Petroly** (IT) | IT | Metano + Benzina fallback | Same MIMIT data via [mappacarburanti.it](https://mappacarburanti.it) CSV |
| **gibgas** | EU | CNG locations + prices | Commercial; not wired (no free API) |
| **Fuel Flash** (fuelflash.eu / Benzinpreis-Blitz) | DE/AT/IT/… | Aggregator UI only | APK 1.40.4 → private `api.benzinpreis-blitz.de/app/v10` + `x-api-key` (not for planner). Redistributes MTS-K / E-Control / national feeds. Brand taxonomy from APK `config.json` → `apk/fuelflash_brands.json`. |
| **mycar.net / tanken24.at** | AT | Mirror E-Control | Same 1.744 Matrei figure once recovered; not a separate fresher feed |

## Matrei A13 lesson (Dec 2026)

- Local E-Control search at Matrei: station **present**, `prices: []`.
- Same IDs (`1474069` / `1474071`) from Bolzano: **1.744 €/kg**.
- Aggregators showing 1.744 are echoing that E-Control amount, not a secret better feed.
- `update_prices.py` now re-queries from southern/east/west offsets when a co-located Autobahn pin has an empty price list.

## Freshest-price pick

For each corridor station we collect every plausible CNG quote (≥ **€1.25/kg**, ≤ €3.40/kg), parse each `priceUpdated`, and keep the **newest**. Near-ties (≤36h) prefer the official vendor over Stanice.

Stanice CNG on this corridor is mostly **>1 year stale**. Quotes older than **120 days** from Stanice are dropped. Only if E-Control truly has no recoverable amount for an AT Autobahn pin do we keep a longer Stanice last-known (up to ~800 days) with an explicit `priceNote`.

## Rebuild

```bat
python apk\refresh_feeds.py
python update_prices.py
python build.py
```

Optional: set `TANKERKOENIG_API_KEY` in `.env` so refresh pulls live DE petrol around corridor cities.
