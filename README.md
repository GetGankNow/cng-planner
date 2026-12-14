# Leon TGI · CNG Planner

Single-page planner for a SEAT Leon 1.5 TGI trip (DE → AT → IT → GR ferry).

## Features

- Rank reachable CNG stations from your GPS / coords
- CNG + petrol range with safety reserve
- Highway / corridor preference
- **Map with pins** for the found stations (OpenStreetMap by default; optional Google Maps API key)
- Tap a station → Google Maps directions

## Use

Open `index.html` over **HTTPS** (GitHub Pages) for GPS, or use **Enter coords**.

### Optional Google Maps tiles

1. Google Cloud → enable **Maps JavaScript API**
2. Create an API key, restrict to your GitHub Pages URL
3. In the app: expand **Google Maps API key** → paste → Save  
   Or add `?mapsKey=YOUR_KEY` once (stored in that browser only)

Without a key, pins still show on OpenStreetMap.

## Rebuild

```bash
python update_prices.py   # optional price refresh
python build.py           # writes index.html from stations.json
```

Data: `stations.json` (DE / AT / IT / GR CNG corridor set).
