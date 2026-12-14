# Leon TGI · CNG Planner

Password-protected CNG trip planner (DE → AT → IT → GR) with map pins for reachable stations.

## Two ways to run

### A) Password server (recommended — Maps key stays in backend env)

```bash
cp .env.example .env
# set SITE_PASSWORD, GOOGLE_MAPS_API_KEY, SESSION_SECRET
npm install
npm start
```

Open http://127.0.0.1:3080 → login with `SITE_PASSWORD`.

The Google Maps key is read from `GOOGLE_MAPS_API_KEY` and injected only after login. It is **not** committed to git.

Deploy (e.g. [Render](https://render.com)): connect this repo, use `render.yaml`, set the same env vars in the dashboard.

### B) Static GitHub Pages (public, no password)

https://getganknow.github.io/cng-planner/

Public static host — no secret storage. Map uses OpenStreetMap unless you paste a key locally in the browser (not recommended).

## Features

- Rank reachable CNG stations from GPS / coords
- CNG + petrol range with safety reserve
- Map pins colored by **toll exit risk** (green = stay on network / no casello)
- Tap station → Google Maps directions

### Toll exit logic

| Pin | Meaning |
|---|---|
| **Green** | No paid exit/re-enter (IT official autostrada ADS, or DE no car toll) |
| **Orange** | Exit + re-enter closed toll (IT/GR casello — usually costs more) |

Italy green pins = official Osservatorio Carburanti motorway Metano list (`carburanti.mise.gov.it`).

## Rebuild station HTML

```bash
python enrich_toll_access.py   # refresh MISE autostrada Metano tags
python build.py
```

## Security notes

- Never commit `.env`
- Restrict the Maps API key by HTTP referrer to your deployed domain
- Maps JavaScript still runs in the browser after login (Google’s model); the backend keeps the key out of the repo and off the public Pages site
