# Price vendors (apps → official feeds)

Consumer apps do not expose public APIs. This planner uses the **same official open feeds** those apps display, and labels stations with the vendor name.

| Vendor | Region | What we pull | Official feed |
|--------|--------|--------------|---------------|
| **TankerKönig** | DE | Petrol (E10/E5) near CNG | MTS-K via `creativecommons.tankerkoenig.de` (`tk_*.json` or live radius if `TANKERKOENIG_API_KEY`) |
| **Spritpreisrechner** | AT | Super 95 + CNG (GAS) | E-Control `api.e-control.at/sprit/1.0/...` |
| **Prezzi Benzina** | IT | Metano + Benzina | MIMIT Osservaprezzi daily CSV |
| **Rifuel** / **TankyTank** / **Petroly** (IT) | IT | Metano + Benzina fallback | Same MIMIT data via [mappacarburanti.it](https://mappacarburanti.it) CSV |

CNG sites still use Stanice / FuelGR / Fisikon where those vendors have no coverage.

## Rebuild

```bat
python apk\refresh_feeds.py
python update_prices.py
python build.py
```

Optional: set `TANKERKOENIG_API_KEY` in `.env` so refresh pulls live DE petrol around corridor cities.
