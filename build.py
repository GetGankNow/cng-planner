from pathlib import Path
import json
import re

root = Path(__file__).resolve().parent
data = json.loads((root / "stations.json").read_text(encoding="utf-8"))
stations_js = json.dumps(data["stations"], ensure_ascii=False, separators=(",", ":"))
meta_js = json.dumps(
    {k: data[k] for k in ("car", "cngKg", "petrolL", "defaults", "note") if k in data},
    ensure_ascii=False,
    separators=(",", ":"),
)

html = r'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover" />
<meta name="apple-mobile-web-app-capable" content="yes" />
<meta name="theme-color" content="#F2F2F7" media="(prefers-color-scheme: light)" />
<meta name="theme-color" content="#000000" media="(prefers-color-scheme: dark)" />
<meta name="apple-mobile-web-app-status-bar-style" content="black-translucent" />
<title>CNG Planner</title>
<link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css" integrity="sha256-p4NxAoJBhIIN+hmNHrzRCf9tD/miZyoHS5obTRR9BMY=" crossorigin="" />
<style>
/* iOS 27 Liquid Glass — HIG: glass ONLY on floating chrome; content stays opaque */
:root{
  --ground:#F2F2F7; --ground-2:#E5E5EA; --surface:#FFFFFF; --surface-2:#F2F2F7;
  --label:#000000; --label-2:rgba(60,60,67,.6); --label-3:rgba(60,60,67,.3);
  --separator:rgba(60,60,67,.29); --fill:rgba(120,120,128,.12);
  --tint:#007AFF; --on-tint:#fff;
  --sys-green:#34C759; --sys-orange:#FF9500; --sys-yellow:#FFCC00; --sys-blue:#007AFF;
  /* Liquid Glass Regular tokens (web recreation of WWDC25 material) */
  --lg-blur:18px; --lg-sat:190%; --lg-bright:1.1;
  --lg-tint-rgb:255 255 255;
  --lg-fill-a:.18; --lg-fill-a-lo:.07; --lg-fill-a-hi:.30; --lg-rim-a:.95;
  --lg-solid:#F2F2F7;
  --lg-shadow:0 34px 70px -30px rgba(0,0,0,.28), 0 12px 26px -16px rgba(0,0,0,.18);
  --lg-inner:
    inset 0 1.5px 0 rgba(255,255,255,.78),
    inset 0 -1px 0 rgba(255,255,255,.16),
    inset 1px 0 0 rgba(255,255,255,.24),
    inset -1px 0 0 rgba(255,255,255,.24),
    inset 0 -24px 36px -26px rgba(0,0,0,.18),
    inset 0 22px 32px -26px rgba(255,255,255,.5);
  --r-xl:34px; --r-lg:26px; --r-md:20px; --r-sm:14px; --r-pill:999px;
  --font:-apple-system,BlinkMacSystemFont,"SF Pro Text","SF Pro Display","Helvetica Neue",system-ui,sans-serif;
  --safe-b:env(safe-area-inset-bottom,0px); --safe-t:env(safe-area-inset-top,0px);
  --pad:16px; --bar-h:64px;
  color-scheme:light dark;
}
@media (prefers-color-scheme:dark){
  :root{
    --ground:#000000; --ground-2:#0A0A0C; --surface:#1C1C1E; --surface-2:#2C2C2E;
    --label:#F5F5F7; --label-2:rgba(235,235,245,.6); --label-3:rgba(235,235,245,.3);
    --separator:rgba(84,84,88,.65); --fill:rgba(120,120,128,.24);
    --tint:#0A84FF; --on-tint:#fff;
    --sys-green:#30D158; --sys-orange:#FF9F0A; --sys-yellow:#FFD60A; --sys-blue:#0A84FF;
    --lg-tint-rgb:28 28 30; --lg-bright:1;
    --lg-fill-a:.32; --lg-fill-a-lo:.18; --lg-fill-a-hi:.42; --lg-rim-a:.5;
    --lg-solid:#1C1C1E;
    --lg-shadow:0 40px 80px -34px rgba(0,0,0,.85), 0 14px 30px -18px rgba(0,0,0,.6);
    --lg-inner:
      inset 0 1px 0 rgba(255,255,255,.3),
      inset 0 -1px 0 rgba(255,255,255,.05),
      inset 1px 0 0 rgba(255,255,255,.12),
      inset -1px 0 0 rgba(255,255,255,.12),
      inset 0 -24px 36px -26px rgba(0,0,0,.5),
      inset 0 22px 32px -26px rgba(255,255,255,.14);
  }
}
*{box-sizing:border-box;-webkit-tap-highlight-color:transparent}
html,body{margin:0;padding:0;background:var(--ground);color:var(--label);font-family:var(--font);
  -webkit-font-smoothing:antialiased;letter-spacing:-.022em}
body{min-height:100dvh;padding:calc(8px + var(--safe-t)) var(--pad) calc(108px + var(--safe-b))}
/* Content atmosphere — not glass; lets floating chrome have something to refract */
body::before{
  content:"";position:fixed;inset:0;z-index:-1;pointer-events:none;
  background:
    radial-gradient(1200px 700px at 8% -8%, rgba(0,122,255,.14), transparent 55%),
    radial-gradient(900px 600px at 100% 0%, rgba(52,199,89,.10), transparent 52%),
    radial-gradient(700px 500px at 50% 110%, rgba(255,149,0,.06), transparent 50%),
    linear-gradient(180deg, var(--ground) 0%, var(--ground-2) 100%);
}
@media (prefers-color-scheme:dark){
  body::before{
    background:
      radial-gradient(1000px 600px at 12% -4%, rgba(10,132,255,.22), transparent 55%),
      radial-gradient(800px 500px at 96% 4%, rgba(48,209,88,.12), transparent 50%),
      radial-gradient(700px 480px at 50% 105%, rgba(255,159,10,.08), transparent 48%),
      linear-gradient(180deg, #000 0%, #0A0A0C 100%);
  }
}

/* Large Title (SF Pro Display Bold / emphasized largeTitle) */
.page-title{font-size:34px;line-height:41px;font-weight:700;letter-spacing:.37px;margin:4px 0 4px}
.page-sub{margin:0 0 18px;font-size:15px;line-height:20px;font-weight:400;color:var(--label-2);letter-spacing:-.24px}

/* Content-layer surfaces — standard materials, NEVER Liquid Glass (HIG) */
.section-label{
  margin:18px 4px 8px;font-size:13px;line-height:18px;font-weight:400;
  color:var(--label-2);text-transform:uppercase;letter-spacing:-.08px}
.group{
  background:var(--surface);border-radius:var(--r-lg);overflow:hidden;
  box-shadow:0 1px 2px rgba(0,0,0,.04);margin:0 0 12px}
.row{display:grid;grid-template-columns:1fr 1fr}
.field{padding:12px 16px;min-width:0}
.field + .field{border-left:.5px solid var(--separator)}
.field-row{display:flex;align-items:center;justify-content:space-between;gap:12px;
  padding:14px 16px;border-top:.5px solid var(--separator);min-height:52px}
.field-row:first-child{border-top:0}
label{display:block;font-size:13px;line-height:18px;color:var(--label-2);margin:0 0 4px;font-weight:400}
.field-row label{margin:0;flex:1;font-size:17px;line-height:22px;color:var(--label);letter-spacing:-.41px}
input,select,button{font:inherit;color:var(--label)}
input[type=number],input[type=password],input[type=text],select{
  width:100%;padding:0;border:0;background:transparent;outline:none;
  font-size:17px;line-height:22px;letter-spacing:-.41px;
  color:var(--label);-webkit-appearance:none;appearance:none}
.field-row input,.field-row select{width:auto;max-width:55%;text-align:right;color:var(--label-2)}
select{background-image:none}
.footer-note{padding:8px 16px 14px;font-size:13px;line-height:18px;color:var(--label-2)}
#status{min-height:1.2em;margin:0;font-size:13px;line-height:18px;color:var(--label-2);
  padding:4px 4px 0}

/*
  Liquid Glass Regular — floating chrome only
  Tier 1: blur + saturate + brightness + specular rim + sheen (Safari + all)
  Tier 2: SVG displacement on Chromium when .glass-refract present
*/
.glass{
  --lg-mx:50%; --lg-my:0%;
  position:relative;isolation:isolate;overflow:hidden;
  border-radius:var(--r-xl);
  color:var(--label);
  background:
    radial-gradient(120% 90% at 8% -10%, rgba(214,238,255,calc(var(--lg-fill-a)*.9)), transparent 55%),
    radial-gradient(90% 80% at 100% 115%, rgba(255,246,222,calc(var(--lg-fill-a)*.7)), transparent 60%),
    linear-gradient(152deg,
      rgb(var(--lg-tint-rgb) / calc(var(--lg-fill-a) + .12)) 0%,
      rgb(var(--lg-tint-rgb) / var(--lg-fill-a-lo)) 52%,
      rgb(var(--lg-tint-rgb) / var(--lg-fill-a)) 100%),
    rgb(var(--lg-tint-rgb) / var(--lg-fill-a));
  -webkit-backdrop-filter:blur(var(--lg-blur)) saturate(var(--lg-sat)) brightness(var(--lg-bright));
  backdrop-filter:blur(var(--lg-blur)) saturate(var(--lg-sat)) brightness(var(--lg-bright));
  box-shadow:var(--lg-shadow), var(--lg-inner);
}
/* Specular rim — gradient stroke, brightest top-left (Apple lensing cue) */
.glass::before{
  content:"";position:absolute;inset:0;border-radius:inherit;padding:1.5px;pointer-events:none;z-index:2;
  background:
    linear-gradient(154deg,
      rgba(255,255,255,calc(var(--lg-rim-a)*1)) 0%,
      rgba(255,255,255,calc(var(--lg-rim-a)*.5)) 18%,
      rgba(255,255,255,0) 44%,
      rgba(255,255,255,calc(var(--lg-rim-a)*.14)) 74%,
      rgba(255,255,255,calc(var(--lg-rim-a)*.66)) 100%),
    conic-gradient(from 218deg at 50% 50%,
      rgba(255,255,255,.28) 0deg, rgba(255,255,255,0) 60deg,
      rgba(255,255,255,.1) 150deg, rgba(255,255,255,0) 230deg,
      rgba(255,255,255,.22) 330deg, rgba(255,255,255,.28) 360deg);
  -webkit-mask:linear-gradient(#000 0 0) content-box, linear-gradient(#000 0 0);
  mask:linear-gradient(#000 0 0) content-box, linear-gradient(#000 0 0);
  -webkit-mask-composite:xor; mask-composite:exclude;
}
/* Surface sheen + pointer-following highlight */
.glass::after{
  content:"";position:absolute;inset:0;border-radius:inherit;pointer-events:none;z-index:1;
  background:
    radial-gradient(130% 85% at 50% -22%, rgba(255,255,255,.44), rgba(255,255,255,.08) 48%, transparent 68%),
    radial-gradient(26% 18% at 14% 6%, rgba(255,255,255,.42), transparent 70%),
    radial-gradient(46% 46% at var(--lg-mx) var(--lg-my), rgba(255,255,255,.24), transparent 72%);
  mix-blend-mode:screen;opacity:.7;
}
@media (prefers-color-scheme:dark){
  .glass::after{opacity:.42}
}
.glass > *{position:relative;z-index:3}

/* Chromium edge refraction (Safari silently ignores url() in backdrop-filter) */
@supports (backdrop-filter:url(#lg-probe)){
  .glass.glass-refract{
    -webkit-backdrop-filter:blur(3px) saturate(var(--lg-sat)) brightness(var(--lg-bright)) url(#glass-refract);
    backdrop-filter:blur(3px) saturate(var(--lg-sat)) brightness(var(--lg-bright)) url(#glass-refract);
  }
}

@media (prefers-reduced-transparency:reduce){
  .glass{
    background:var(--lg-solid)!important;
    -webkit-backdrop-filter:none!important;backdrop-filter:none!important;
    box-shadow:0 18px 40px -24px rgba(0,0,0,.35), inset 0 0 0 .5px var(--separator);
  }
  .glass::before,.glass::after{display:none}
}
@media (prefers-contrast:more){
  .glass{
    background:color-mix(in srgb, var(--lg-solid) 82%, var(--label) 18%)!important;
    -webkit-backdrop-filter:blur(10px) saturate(120%)!important;
    backdrop-filter:blur(10px) saturate(120%)!important;
  }
  .glass::before{--lg-rim-a:1}
}
@media (prefers-reduced-motion:reduce){
  .action-dock button,.glass{transition-duration:.001ms!important}
}
@supports not ((backdrop-filter:blur(1px)) or (-webkit-backdrop-filter:blur(1px))){
  .glass{background:var(--lg-solid)}
}

.action-dock{
  position:fixed;left:var(--pad);right:var(--pad);bottom:calc(14px + var(--safe-b));
  z-index:100;display:grid;grid-template-columns:1fr 1fr;gap:8px;padding:10px;
  border-radius:var(--r-xl);
}
.action-dock button{
  appearance:none;border:0;border-radius:var(--r-pill);
  height:50px;padding:0 14px;font-size:17px;line-height:22px;font-weight:600;cursor:pointer;
  letter-spacing:-.41px;
  transition:transform .18s cubic-bezier(.2,.9,.3,1), background-color .2s ease, box-shadow .2s ease;
}
.action-dock button:active{transform:scale(.965)}
.primary{
  background:linear-gradient(180deg, color-mix(in srgb, var(--tint) 92%, #fff) 0%, var(--tint) 100%);
  color:var(--on-tint);
  box-shadow:0 8px 18px -10px rgba(0,122,255,.55), inset 0 1px 0 rgba(255,255,255,.35);
}
.ghost{
  background:rgba(255,255,255,.22);color:var(--tint);
  box-shadow:inset 0 1px 0 rgba(255,255,255,.55), inset 0 0 0 .5px rgba(255,255,255,.25);
}
@media (prefers-color-scheme:dark){
  .ghost{background:rgba(255,255,255,.1);box-shadow:inset 0 1px 0 rgba(255,255,255,.18), inset 0 0 0 .5px rgba(255,255,255,.1)}
  .primary{box-shadow:0 10px 22px -10px rgba(10,132,255,.65), inset 0 1px 0 rgba(255,255,255,.28)}
}

.pill{display:inline-flex;align-items:center;font-size:12px;line-height:16px;font-weight:600;
  padding:4px 9px;border-radius:var(--r-pill);background:var(--fill);color:var(--label-2)}
.pill.ok{background:rgba(52,199,89,.18);color:var(--sys-green)}
.pill.warn{background:rgba(255,204,0,.22);color:#A05A00}
.pill.off{background:rgba(255,149,0,.20);color:var(--sys-orange)}
@media (prefers-color-scheme:dark){
  .pill.ok{background:rgba(48,209,88,.22);color:var(--sys-green)}
  .pill.warn{background:rgba(255,214,10,.18);color:var(--sys-yellow)}
  .pill.off{background:rgba(255,159,10,.22);color:var(--sys-orange)}
}

/* Map content card */
#mapCard{display:none;margin:0 0 12px;border-radius:var(--r-lg);overflow:hidden;background:var(--surface);
  box-shadow:0 1px 2px rgba(0,0,0,.04)}
#mapCard.show{display:block}
#mapWrap{position:relative}
#map{height:min(48vh,400px);width:100%;background:var(--surface-2)}
#searchHereBar{display:none;padding:10px 12px;border-top:.5px solid var(--separator);background:var(--surface)}
#searchHereBar.show{display:block}
#searchHereBtn{
  width:100%;border:0;border-radius:var(--r-pill);padding:12px 14px;font-size:17px;font-weight:600;
  background:var(--tint);color:var(--on-tint);cursor:pointer}
#mapMeta{display:flex;justify-content:space-between;gap:8px;align-items:center;
  padding:10px 14px;border-top:.5px solid var(--separator);font-size:13px;color:var(--label-2);background:var(--surface)}
#mapMeta a{color:var(--tint);text-decoration:none;font-weight:500}

/* Inset grouped results */
.list{display:flex;flex-direction:column;gap:0;background:var(--surface);border-radius:var(--r-lg);
  overflow:hidden;box-shadow:0 1px 2px rgba(0,0,0,.04);margin:0 0 12px}
.list:empty{display:none}
.station{display:block;text-decoration:none;color:inherit;padding:14px 16px;
  border-top:.5px solid var(--separator);background:var(--surface);
  transition:background 120ms ease}
.station:first-child{border-top:0}
.station:active{background:var(--fill)}
.station h2{margin:0 0 6px;font-size:17px;line-height:22px;font-weight:600;letter-spacing:-.41px}
.meta{color:var(--label-2);font-size:13px;line-height:18px;margin:0 0 6px}
.price{font-size:15px;line-height:20px;margin:2px 0;color:var(--sys-green);font-weight:600}
.petrol{font-size:13px;line-height:18px;margin:0 0 6px;color:var(--label-2)}
.petrol strong{color:var(--label);font-weight:600}
.tags{display:flex;flex-wrap:wrap;gap:6px;margin:0 0 6px}
.advice{font-size:13px;line-height:18px;margin:6px 0 0;color:var(--label-2)}
.card.msg{background:var(--surface);border-radius:var(--r-lg);padding:16px;margin:0 0 12px;
  box-shadow:0 1px 2px rgba(0,0,0,.04)}
.card.msg strong{font-size:17px;font-weight:600}
.leaflet-container{font:inherit;background:var(--surface-2)}
.pin{
  width:28px;height:28px;border-radius:50% 50% 50% 0;transform:rotate(-45deg);
  border:2px solid #fff;box-shadow:0 2px 6px rgba(0,0,0,.25);
  display:flex;align-items:center;justify-content:center}
.pin span{transform:rotate(45deg);font-size:11px;font-weight:700;color:#fff}
.pin.hwy{background:var(--sys-green)}
.pin.off{background:var(--sys-orange)}
.pin.you{background:var(--sys-blue);border-radius:50%;transform:none}
.pin.you span{transform:none;color:#fff;font-size:10px}
.gm-style .gm-style-iw-c{border-radius:14px}
details.map-key{margin-top:4px}
details.map-key summary{cursor:pointer;color:var(--label-2);font-size:13px;padding:8px 4px}
#logoutRow a{color:var(--tint);text-decoration:none;font-size:13px;font-weight:500}
#mapsKeyPanel .btns{display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-top:8px;padding:0 0 8px}
#mapsKeyPanel .btns button{
  appearance:none;border:0;border-radius:var(--r-pill);padding:12px;font-weight:600;
  background:var(--fill);color:var(--tint);font-size:15px}
#mapsKeyPanel .row{display:block;padding:0 0 8px}
</style>
</head>
<body>
  <!-- Chromium Liquid Glass edge refraction (ignored on Safari/WebKit) -->
  <svg width="0" height="0" aria-hidden="true" style="position:absolute">
    <filter id="glass-refract" x="-20%" y="-20%" width="140%" height="140%" color-interpolation-filters="sRGB">
      <feTurbulence type="fractalNoise" baseFrequency="0.009 0.013" numOctaves="2" seed="9" result="noise"/>
      <feDisplacementMap in="SourceGraphic" in2="noise" scale="28" xChannelSelector="R" yChannelSelector="G"/>
    </filter>
  </svg>

  <h1 class="page-title">CNG Planner</h1>
  <p class="page-sub">Green = no toll exit · Orange = exit + re-enter</p>

  <div class="section-label">Range</div>
  <div class="group">
    <div class="row">
      <div class="field">
        <label for="cngKm">CNG remaining</label>
        <input id="cngKm" type="number" inputmode="decimal" min="0" max="600" step="1" value="370" />
      </div>
      <div class="field">
        <label for="petrolKm">Petrol remaining</label>
        <input id="petrolKm" type="number" inputmode="decimal" min="0" max="200" step="1" value="140" />
      </div>
    </div>
    <div class="field-row">
      <label for="mode">Preference</label>
      <select id="mode">
        <option value="nearest">Nearest reachable</option>
        <option value="highway">Prefer no toll exit</option>
      </select>
    </div>
    <div class="field-row">
      <label for="reserve">Safety reserve</label>
      <input id="reserve" type="number" inputmode="decimal" min="0" max="30" step="1" value="5" />
    </div>
    <details class="map-key" id="mapsKeyPanel">
      <summary>Google Maps API key</summary>
      <div class="row" style="display:block;padding:0 16px 8px">
        <input id="gmapsKey" type="password" autocomplete="off" placeholder="Local only" />
      </div>
      <div class="btns" style="padding:0 16px 12px">
        <button class="ghost" id="saveKeyBtn" type="button">Save</button>
        <button class="ghost" id="clearKeyBtn" type="button">Clear</button>
      </div>
      <p class="footer-note">Hidden when the password server injects the key.</p>
    </details>
  </div>
  <p id="status"></p>
  <p class="meta" id="logoutRow" style="display:none;margin:0 4px 12px"><a href="/logout">Log Out</a></p>

  <div id="mapCard">
    <div id="mapWrap">
      <div id="map" role="img" aria-label="Map of reachable CNG stations"></div>
    </div>
    <div id="searchHereBar">
      <button type="button" id="searchHereBtn">Search Here</button>
    </div>
    <div id="mapMeta">
      <span id="mapEngine">Map</span>
      <a id="openAllMaps" href="#" target="_blank" rel="noopener">Open in Maps</a>
    </div>
  </div>

  <div class="section-label" id="resultsLabel" style="display:none">Stations</div>
  <div id="results" class="list"></div>

  <div class="action-dock glass glass-refract" id="actionDock">
    <button class="primary" id="locBtn" type="button">Use Location</button>
    <button class="ghost" id="manualBtn" type="button">Enter Coords</button>
  </div>

<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js" integrity="sha256-20nQCchB9co0qIjJZsMN4qlbv32uBAVcUyW6ZgRuMQ=" crossorigin=""></script>
<script>
/*__GMAPS_INJECT__*/
const META = __META__;
const STATIONS = __STATIONS__;
const KEY_STORAGE = "cngPlanner.gmapsKey";
if (window.__CNG_SERVER__) {
  var _panel = document.getElementById("mapsKeyPanel");
  if (_panel) _panel.style.display = "none";
  var _logout = document.getElementById("logoutRow");
  if (_logout) _logout.style.display = "block";
}

function havKm(a, b) {
  const R = 6371, to = Math.PI / 180;
  const dLat = (b.lat - a.lat) * to, dLon = (b.lon - a.lon) * to;
  const lat1 = a.lat * to, lat2 = b.lat * to;
  const h = Math.sin(dLat / 2) ** 2 + Math.cos(lat1) * Math.cos(lat2) * Math.sin(dLon / 2) ** 2;
  return 2 * R * Math.asin(Math.min(1, Math.sqrt(h)));
}
function mapsUrl(s) {
  return "https://www.google.com/maps/dir/?api=1&destination=" +
    encodeURIComponent(s.lat + "," + s.lon) + "&travelmode=driving";
}
function multiMapsUrl(pos, list) {
  const parts = [pos.lat + "," + pos.lon];
  list.slice(0, 8).forEach(function (r) { parts.push(r.s.lat + "," + r.s.lon); });
  return "https://www.google.com/maps/dir/" + parts.map(encodeURIComponent).join("/");
}
function usable(km, reservePct) {
  return Math.max(0, km * (1 - reservePct / 100));
}
function rankStations(pos, cngKm, petrolKm, reservePct, preferHighway) {
  const cng = usable(cngKm, reservePct);
  const petrol = usable(petrolKm, reservePct);
  const total = cng + petrol;
  const out = [];
  for (const s of STATIONS) {
    const d = havKm(pos, s);
    if (d > total + 5) continue;
    let fuel = "cng";
    if (d > cng) {
      if (d > total) continue;
      fuel = "petrol-bridge";
    }
    const hwy = s.highwayScore >= 50;
    const noExit = s.tollAccess === "on_network" || s.tollAccess === "no_toll";
    let score = (fuel === "cng" ? 100000 : 0) - d * 100;
    // Strongly prefer official motorway ADS (no casello exit/re-enter)
    if (s.tollAccess === "on_network") score += preferHighway ? 25000 : 4000;
    else if (s.tollAccess === "no_toll") score += preferHighway ? 2000 : 400;
    else if (s.tollAccess === "exit_reenter") score -= preferHighway ? 8000 : 500;
    if (preferHighway) score += Math.min(8, s.highwayScore / 20) * 100;
    else if (hwy) score += 150;
    out.push({
      s: s, d: d, fuel: fuel, hwy: hwy, noExit: noExit, score: score,
      petrolNeeded: fuel === "petrol-bridge" ? Math.max(0, d - cng) : 0
    });
  }
  out.sort(function (a, b) { return b.score - a.score || a.d - b.d; });
  return out.slice(0, 12);
}
function esc(t) {
  return String(t).replace(/[&<>"']/g, function (c) {
    return ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c];
  });
}
/** Green = no paid casello exit/re-enter; orange = exit toll network. */
function noTollExit(s) {
  return s.tollAccess === "on_network" || s.tollAccess === "no_toll";
}
function pinKind(r) {
  return noTollExit(r.s) ? "hwy" : "off";
}
function pinColor(r) {
  return noTollExit(r.s) ? "#34C759" : "#FF9500";
}
function tollLabel(s) {
  return s.tollLabel || (noTollExit(s) ? "No toll exit" : "Exit + re-enter toll");
}
function render(list) {
  const box = document.getElementById("results");
  const label = document.getElementById("resultsLabel");
  if (!list.length) {
    if (label) label.style.display = "none";
    box.className = "";
    box.innerHTML = '<div class="card msg"><strong>No reachable CNG in range.</strong><p class="meta">Add petrol km, lower reserve, or move closer to the corridor.</p></div>';
    return;
  }
  if (label) label.style.display = "block";
  box.className = "list";
  box.innerHTML = list.map(function (r, i) {
    const s = r.s;
    const title = esc(s.name) + (s.street ? " · " + esc(s.street) : "");
    const pills = [];
    if (noTollExit(s)) pills.push('<span class="pill ok">' + esc(tollLabel(s)) + "</span>");
    else pills.push('<span class="pill off">' + esc(tollLabel(s)) + "</span>");
    if (s.miseHighway) pills.push('<span class="pill">' + esc(s.miseHighway) + "</span>");
    if (r.fuel === "cng") pills.push('<span class="pill ok">Reachable on CNG</span>');
    else pills.push('<span class="pill warn">Need ~' + Math.ceil(r.petrolNeeded) + " km petrol</span>");
    pills.push('<span class="pill">' + r.d.toFixed(0) + " km</span>");
    if (s.country) pills.push('<span class="pill">' + esc(s.country) + "</span>");
    var advice;
    if (s.tollNote) {
      advice = (i === 0 ? "Recommended: " : "") + s.tollNote;
    } else if (r.fuel === "cng") {
      advice = (i === 0 ? "Recommended: " : "") + "Reachable on CNG only. Tap to open Google Maps.";
    } else {
      advice = "Drive ~" + Math.ceil(r.petrolNeeded) + " km on petrol after CNG empty, then refill CNG. Tap for Maps.";
    }
    const hintBits = [];
    if (s.miseName) hintBits.push("ADS " + esc(s.miseName));
    if (s.highwayHint) hintBits.push(esc(s.highwayHint));
    if (s.hours) hintBits.push(esc(s.hours));
    if (s.payment) hintBits.push(esc(s.payment));
    const hint = hintBits.length ? '<div class="meta">' + hintBits.join(" · ") + "</div>" : "";
    var priceHtml = '<div class="price">CNG ' + (s.price ? esc(s.price) : "—") + "</div>";
    if (s.hasPetrol && s.petrolPrice) {
      priceHtml += '<div class="petrol">Petrol <strong>' + esc(s.petrolPrice) + "</strong></div>";
      pills.push('<span class="pill ok">Has petrol</span>');
    }
    return '<a class="station" href="' + mapsUrl(s) + '" target="_blank" rel="noopener">' +
      "<h2>" + (i + 1) + ". " + title + "</h2>" +
      '<div class="tags">' + pills.join("") + "</div>" +
      priceHtml +
      hint +
      '<div class="advice">' + esc(advice) + "</div></a>";
  }).join("");
}
function setStatus(msg) { document.getElementById("status").textContent = msg; }

/* ---------- Map (Google Maps if key, else Leaflet/OSM) ---------- */
var lastPos = null;
var lastList = [];
var leafletMap = null;
var leafletLayer = null;
var googleMap = null;
var googleMarkers = [];
var googleMapsLoading = false;
var mapMoveQuiet = false;
var leafletSearchWired = false;
var googleSearchWired = false;
var pendingMapCenter = null;
var mapAnchor = null; // map center after last search/fit — compare pans to this

function showSearchHere(show) {
  var bar = document.getElementById("searchHereBar");
  if (!bar) return;
  if (show) bar.classList.add("show");
  else bar.classList.remove("show");
}
function currentMapCenter() {
  if (googleMap && googleMap.getCenter) {
    var gc = googleMap.getCenter();
    if (gc) return { lat: gc.lat(), lon: gc.lng() };
  }
  if (leafletMap) {
    var lc = leafletMap.getCenter();
    if (lc) return { lat: lc.lat, lon: lc.lng };
  }
  return null;
}
function onMapViewChanged(center) {
  if (mapMoveQuiet || !center) return;
  var anchor = mapAnchor || lastPos;
  if (!anchor) return;
  var moved = havKm(anchor, center);
  if (moved < 0.35) {
    showSearchHere(false);
    pendingMapCenter = null;
    return;
  }
  pendingMapCenter = center;
  showSearchHere(true);
}
function withQuietMapMove(fn) {
  mapMoveQuiet = true;
  showSearchHere(false);
  try { fn(); } finally {
    setTimeout(function () {
      mapMoveQuiet = false;
      mapAnchor = currentMapCenter() || lastPos;
      showSearchHere(false);
      pendingMapCenter = null;
    }, 700);
  }
}

function getMapsKey() {
  if (window.__GMAPS_KEY__) return String(window.__GMAPS_KEY__);
  try {
    return localStorage.getItem(KEY_STORAGE) || "";
  } catch (e) { return ""; }
}

function pinHtml(label, kind) {
  return '<div class="pin ' + kind + '"><span>' + label + "</span></div>";
}

function showMapCard() {
  document.getElementById("mapCard").classList.add("show");
}

function updateMapMeta(engineLabel, pos, list) {
  document.getElementById("mapEngine").textContent = engineLabel;
  var a = document.getElementById("openAllMaps");
  a.href = multiMapsUrl(pos, list);
}

function clearLeaflet() {
  if (leafletLayer) {
    leafletLayer.clearLayers();
  }
}
function ensureLeaflet() {
  if (leafletMap) return leafletMap;
  leafletMap = L.map("map", { zoomControl: true, attributionControl: true });
  L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
    maxZoom: 18,
    attribution: "&copy; OpenStreetMap"
  }).addTo(leafletMap);
  leafletLayer = L.layerGroup().addTo(leafletMap);
  if (!leafletSearchWired) {
    leafletSearchWired = true;
    function leafMoved() {
      var c = leafletMap.getCenter();
      onMapViewChanged({ lat: c.lat, lon: c.lng });
    }
    leafletMap.on("moveend", leafMoved);
    leafletMap.on("dragend", leafMoved);
  }
  return leafletMap;
}
function renderLeaflet(pos, list) {
  showMapCard();
  showSearchHere(false);
  var map = ensureLeaflet();
  clearLeaflet();
  var bounds = [];
  var youIcon = L.divIcon({ className: "", html: pinHtml("●", "you"), iconSize: [28, 28], iconAnchor: [14, 14] });
  L.marker([pos.lat, pos.lon], { icon: youIcon, title: "You" })
    .bindPopup("<strong>Your position</strong>")
    .addTo(leafletLayer);
  bounds.push([pos.lat, pos.lon]);
  list.forEach(function (r, i) {
    var icon = L.divIcon({
      className: "",
      html: pinHtml(String(i + 1), pinKind(r)),
      iconSize: [28, 28],
      iconAnchor: [14, 28]
    });
    var s = r.s;
    var hwyLabel = tollLabel(s);
    var html = "<strong>" + (i + 1) + ". " + esc(s.name) + "</strong><br>" +
      esc(s.street || "") + "<br>CNG " + esc(s.price || "—") +
      "<br>" + r.d.toFixed(0) + " km · " + esc(hwyLabel) +
      (s.miseHighway ? "<br>" + esc(s.miseHighway) : "") +
      "<br>" + (r.fuel === "cng" ? "CNG only" : "needs petrol bridge") +
      '<br><a href="' + mapsUrl(s) + '" target="_blank" rel="noopener">Directions</a>';
    L.marker([s.lat, s.lon], { icon: icon, title: s.name })
      .bindPopup(html)
      .addTo(leafletLayer);
    bounds.push([s.lat, s.lon]);
  });
  setTimeout(function () {
    withQuietMapMove(function () {
      map.invalidateSize();
      if (bounds.length === 1) map.setView(bounds[0], 11);
      else map.fitBounds(bounds, { padding: [36, 36], maxZoom: 12 });
    });
  }, 50);
  updateMapMeta("Green = no casello · Orange = exit+reenter toll", pos, list);
}

function clearGoogleMarkers() {
  googleMarkers.forEach(function (m) { m.setMap(null); });
  googleMarkers = [];
}
function renderGoogle(pos, list) {
  showMapCard();
  showSearchHere(false);
  if (!googleMap) {
    googleMap = new google.maps.Map(document.getElementById("map"), {
      mapTypeControl: false,
      streetViewControl: false,
      fullscreenControl: true,
      zoom: 10,
      center: { lat: pos.lat, lng: pos.lon },
      styles: window.matchMedia("(prefers-color-scheme: dark)").matches ? [
        { elementType: "geometry", stylers: [{ color: "#1c1c1e" }] },
        { elementType: "labels.text.fill", stylers: [{ color: "#aeaeb2" }] },
        { featureType: "road", elementType: "geometry", stylers: [{ color: "#2c2c2e" }] },
        { featureType: "water", elementType: "geometry", stylers: [{ color: "#000000" }] }
      ] : [
        { elementType: "geometry", stylers: [{ color: "#f2f2f7" }] },
        { elementType: "labels.text.fill", stylers: [{ color: "#3c3c43" }] },
        { featureType: "road", elementType: "geometry", stylers: [{ color: "#ffffff" }] },
        { featureType: "water", elementType: "geometry", stylers: [{ color: "#a2d2ff" }] }
      ]
    });
  }
  if (!googleSearchWired) {
    googleSearchWired = true;
    googleMap.addListener("idle", function () {
      var c = googleMap.getCenter();
      if (!c) return;
      onMapViewChanged({ lat: c.lat(), lon: c.lng() });
    });
    googleMap.addListener("dragend", function () {
      var c = googleMap.getCenter();
      if (!c) return;
      onMapViewChanged({ lat: c.lat(), lon: c.lng() });
    });
  }
  clearGoogleMarkers();
  var bounds = new google.maps.LatLngBounds();
  var you = new google.maps.Marker({
    position: { lat: pos.lat, lng: pos.lon },
    map: googleMap,
    title: "You",
    label: { text: "●", color: "#041018", fontWeight: "700" },
    icon: {
      path: google.maps.SymbolPath.CIRCLE,
      scale: 10,
      fillColor: "#4da3ff",
      fillOpacity: 1,
      strokeColor: "#fff",
      strokeWeight: 2
    }
  });
  googleMarkers.push(you);
  bounds.extend(you.getPosition());
  list.forEach(function (r, i) {
    var s = r.s;
    var color = pinColor(r);
    var hwyLabel = tollLabel(s);
    var m = new google.maps.Marker({
      position: { lat: s.lat, lng: s.lon },
      map: googleMap,
      title: s.name + " — " + hwyLabel,
      label: { text: String(i + 1), color: "#062016", fontWeight: "700" },
      icon: {
        path: google.maps.SymbolPath.CIRCLE,
        scale: 12,
        fillColor: color,
        fillOpacity: 1,
        strokeColor: "#fff",
        strokeWeight: 2
      }
    });
    var info = new google.maps.InfoWindow({
      content: "<div style='color:#111;max-width:240px'><strong>" + (i + 1) + ". " + esc(s.name) +
        "</strong><br>" + esc(s.street || "") + "<br>CNG " + esc(s.price || "—") +
        "<br>" + r.d.toFixed(0) + " km · " + esc(hwyLabel) +
        (s.miseHighway ? "<br>" + esc(s.miseHighway + (s.miseName ? " · " + s.miseName : "")) : "") +
        (s.tollNote ? "<br><small>" + esc(s.tollNote) + "</small>" : "") +
        "<br><a href='" + mapsUrl(s) +
        "' target='_blank' rel='noopener'>Directions</a></div>"
    });
    m.addListener("click", function () { info.open({ map: googleMap, anchor: m }); });
    googleMarkers.push(m);
    bounds.extend(m.getPosition());
  });
  withQuietMapMove(function () { googleMap.fitBounds(bounds, 48); });
  updateMapMeta("Google · green = ADS no casello · orange = exit+reenter", pos, list);
}

function loadGoogleMaps(key, cb) {
  if (window.google && google.maps) { cb(null); return; }
  if (googleMapsLoading) return;
  googleMapsLoading = true;
  var s = document.createElement("script");
  s.src = "https://maps.googleapis.com/maps/api/js?key=" + encodeURIComponent(key);
  s.async = true;
  s.onload = function () { googleMapsLoading = false; cb(null); };
  s.onerror = function () { googleMapsLoading = false; cb(new Error("Google Maps failed to load")); };
  document.head.appendChild(s);
}

function renderMap(pos, list) {
  lastList = list || [];
  if (!list || !list.length) {
    document.getElementById("mapCard").classList.remove("show");
    return;
  }
  var key = getMapsKey();
  if (key) {
    loadGoogleMaps(key, function (err) {
      if (err || !(window.google && google.maps)) {
        setStatus((err && err.message) || "Google Maps unavailable — using OpenStreetMap pins.");
        renderLeaflet(pos, list);
        return;
      }
      // Hide Leaflet if it was shown before
      if (leafletMap) {
        try { leafletMap.remove(); } catch (e) {}
        leafletMap = null;
        leafletLayer = null;
        leafletSearchWired = false;
        document.getElementById("map").innerHTML = "";
      }
      renderGoogle(pos, list);
    });
  } else {
    renderLeaflet(pos, list);
  }
}

function run(pos) {
  const cng = +document.getElementById("cngKm").value;
  const petrol = +document.getElementById("petrolKm").value;
  const reserve = +document.getElementById("reserve").value;
  const prefer = document.getElementById("mode").value === "highway";
  const list = rankStations(pos, cng, petrol, reserve, prefer);
  setStatus("From " + pos.lat.toFixed(4) + ", " + pos.lon.toFixed(4) + " · " + list.length + " options");
  render(list);
  renderMap(pos, list);
  lastPos = pos;
  pendingMapCenter = null;
  showSearchHere(false);
}
document.getElementById("searchHereBtn").onclick = function () {
  var center = pendingMapCenter || currentMapCenter();
  if (!center) return;
  showSearchHere(false);
  setStatus("Searching map area…");
  run(center);
};
/* Liquid Glass pointer sheen — follows finger/cursor on the dock */
(function () {
  var dock = document.getElementById("actionDock");
  if (!dock) return;
  function setSheen(e) {
    var r = dock.getBoundingClientRect();
    var x = (("touches" in e && e.touches[0]) ? e.touches[0].clientX : e.clientX) - r.left;
    var y = (("touches" in e && e.touches[0]) ? e.touches[0].clientY : e.clientY) - r.top;
    dock.style.setProperty("--lg-mx", Math.max(0, Math.min(100, (x / r.width) * 100)) + "%");
    dock.style.setProperty("--lg-my", Math.max(0, Math.min(100, (y / r.height) * 100)) + "%");
  }
  dock.addEventListener("pointermove", setSheen, { passive: true });
  dock.addEventListener("touchmove", setSheen, { passive: true });
})();

document.getElementById("locBtn").onclick = function () {
  setStatus("Getting GPS…");
  if (!navigator.geolocation) {
    setStatus("GPS not available on this browser — use Enter coords.");
    return;
  }
  navigator.geolocation.getCurrentPosition(
    function (p) { run({ lat: p.coords.latitude, lon: p.coords.longitude }); },
    function (err) {
      var code = err && err.code;
      // 1 = PERMISSION_DENIED, 2 = POSITION_UNAVAILABLE, 3 = TIMEOUT
      if (code === 1) {
        setStatus("Location blocked in Safari. iPhone: Settings → Privacy → Location Services → ON, then Safari → While Using. On this site: aA → Website Settings → Location → Allow. Then reload and tap again. Or use Enter coords.");
      } else if (code === 3) {
        setStatus("GPS timed out — try again outdoors, or use Enter coords.");
      } else {
        setStatus("GPS failed (" + (err && err.message ? err.message : "unavailable") + "). Use Enter coords, or allow Location for Safari.");
      }
    },
    { enableHighAccuracy: true, timeout: 20000, maximumAge: 15000 }
  );
};
document.getElementById("manualBtn").onclick = function () {
  const lat = prompt("Latitude (e.g. 49.45)");
  const lon = prompt("Longitude (e.g. 11.08)");
  if (lat == null || lon == null) return;
  const a = +lat, b = +lon;
  if (!isFinite(a) || !isFinite(b)) { setStatus("Invalid coordinates"); return; }
  run({ lat: a, lon: b });
};
["cngKm", "petrolKm", "reserve", "mode"].forEach(function (id) {
  document.getElementById(id).addEventListener("change", function () { if (lastPos) run(lastPos); });
});

(function initKeyUi() {
  var input = document.getElementById("gmapsKey");
  var existing = getMapsKey();
  if (existing) input.value = existing;
  document.getElementById("saveKeyBtn").onclick = function () {
    var k = input.value.trim();
    if (!k) { setStatus("Paste a Maps JavaScript API key first."); return; }
    localStorage.setItem(KEY_STORAGE, k);
    setStatus("Google Maps key saved in this browser.");
    if (lastPos) run(lastPos);
  };
  document.getElementById("clearKeyBtn").onclick = function () {
    localStorage.removeItem(KEY_STORAGE);
    input.value = "";
    setStatus("Google Maps key cleared — using OpenStreetMap pins.");
    if (lastPos) run(lastPos);
  };
})();
</script>
</body>
</html>
'''

html = html.replace("__META__", meta_js).replace("__STATIONS__", stations_js)
out = root / "index.html"
out.write_text(html, encoding="utf-8")
print("wrote", out, out.stat().st_size)

m = re.search(r"const META = (\{.*?\});\nconst STATIONS = (\[.*?\]);\n", html, re.S)
assert m, "embed markers missing"
json.loads(m.group(1))
st = json.loads(m.group(2))
print("JSON OK, stations", len(st))
assert st and "price" in st[0]
assert "mapsUrl(s)" in html
assert "renderMap" in html
print("HTML sanity OK")
