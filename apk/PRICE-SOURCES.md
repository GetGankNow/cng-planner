# Price vendors (apps → official feeds)

Consumer apps do not expose public APIs. This planner uses the **same official open feeds** those apps display, and labels stations with the vendor name.

| Vendor | Region | What we pull | Official feed |
|--------|--------|--------------|---------------|
| **TankerKönig** | DE | Petrol (E10/E5) near CNG | MTS-K via `creativecommons.tankerkoenig.de` (`tk_*.json` or live radius if `TANKERKOENIG_API_KEY`) |
| **Spritpreisrechner** | AT | Super 95 + CNG (GAS) | E-Control `api.e-control.at/sprit/1.0/...` |
| **Prezzi Benzina** | IT | Metano + Benzina | MIMIT Osservaprezzi daily CSV |
| **Rifuel** / **TankyTank** / **Petroly** (IT) | IT | Metano + Benzina fallback | Same MIMIT data via [mappacarburanti.it](https://mappacarburanti.it) CSV |

## Freshest-price pick

For each corridor station we collect every plausible CNG quote (≥ **€1.25/kg**, ≤ €3.40/kg) from the feeds above plus Stanice / FuelGR / Fisikon, parse each `priceUpdated`, and keep the **newest**. Near-ties (≤36h) prefer the official vendor over Stanice.

Stanice CNG on this corridor is mostly **>1 year stale** (e.g. Bamberg €1.099 from 2025-01-01). Quotes older than **120 days** from Stanice are dropped rather than shown as current.

**AT Autobahn exception:** E-Control often returns the station (e.g. Matrei A13 ENI Ost/West) with an **empty `prices[]`** — no live CNG in Spritpreisrechner. For those co-located pins we keep the last plausible Stanice quote (up to ~800 days) with an explicit `priceNote`, instead of leaving the stop blank or copying a 6 km-away price.

## Rebuild

```bat
python apk\refresh_feeds.py
python update_prices.py
python build.py
```

Optional: set `TANKERKOENIG_API_KEY` in `.env` so refresh pulls live DE petrol around corridor cities.
