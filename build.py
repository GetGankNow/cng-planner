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
/* ============================================================
   iOS 27 Liquid Glass — matched to WWDC25 HIG Materials
   Glass = floating chrome only. Content = opaque standard materials.
   ============================================================ */
:root{
  --ground:#F2F2F7; --surface:#FFFFFF; --surface-elevated:#FFFFFF; --fill:rgba(120,120,128,.12);
  --label:#000; --label-2:rgba(60,60,67,.6); --label-3:rgba(60,60,67,.3);
  --separator:rgba(60,60,67,.29); --hairline:rgba(0,0,0,.08);
  --tint:#007AFF; --on-tint:#fff;
  --sys-green:#34C759; --sys-orange:#FF9500; --sys-yellow:#FFCC00; --sys-blue:#007AFF; --sys-red:#FF3B30;
  /* Regular Liquid Glass */
  --lg-blur:20px; --lg-sat:180%; --lg-bright:1.08;
  --lg-tint:255 255 255; --lg-a:.22; --lg-a-lo:.08; --lg-rim:1;
  --lg-solid:#F2F2F7;
  --lg-drop:0 18px 48px -18px rgba(0,0,0,.28), 0 6px 16px -8px rgba(0,0,0,.16);
  --lg-bevel:
    inset 0 1px 0 rgba(255,255,255,.85),
    inset 0 -1px 0 rgba(255,255,255,.12),
    inset 1px 0 0 rgba(255,255,255,.28),
    inset -1px 0 0 rgba(255,255,255,.18),
    inset 0 -18px 28px -20px rgba(0,0,0,.16),
    inset 0 16px 24px -18px rgba(255,255,255,.45);
  /* Concentric radii (device corner → sheet → control) */
  --r-sheet:28px; --r-group:26px; --r-control:22px; --r-capsule:999px;
  --dock-pad:6px; --dock-r:34px; --btn-r:calc(var(--dock-r) - var(--dock-pad));
  --font:-apple-system,BlinkMacSystemFont,"SF Pro Text","SF Pro Display","Helvetica Neue",system-ui,sans-serif;
  --safe-b:env(safe-area-inset-bottom,0px); --safe-t:env(safe-area-inset-top,0px);
  --pad:16px; --dock-h:76px;
  --spring:cubic-bezier(.2,.9,.3,1);
  color-scheme:light dark;
}
@media (prefers-color-scheme:dark){
  :root{
    --ground:#000; --surface:#1C1C1E; --surface-elevated:#2C2C2E; --fill:rgba(120,120,128,.24);
    --label:#F5F5F7; --label-2:rgba(235,235,245,.6); --label-3:rgba(235,235,245,.3);
    --separator:rgba(84,84,88,.65); --hairline:rgba(255,255,255,.12);
    --tint:#0A84FF;
    --sys-green:#30D158; --sys-orange:#FF9F0A; --sys-yellow:#FFD60A; --sys-blue:#0A84FF; --sys-red:#FF453A;
    --lg-tint:44 44 46; --lg-bright:1.02; --lg-a:.38; --lg-a-lo:.18; --lg-rim:.55;
    --lg-solid:#1C1C1E;
    --lg-drop:0 22px 56px -20px rgba(0,0,0,.72), 0 8px 20px -10px rgba(0,0,0,.5);
    --lg-bevel:
      inset 0 1px 0 rgba(255,255,255,.32),
      inset 0 -1px 0 rgba(255,255,255,.04),
      inset 1px 0 0 rgba(255,255,255,.12),
      inset -1px 0 0 rgba(255,255,255,.08),
      inset 0 -18px 28px -20px rgba(0,0,0,.55),
      inset 0 16px 24px -18px rgba(255,255,255,.12);
  }
}
*{box-sizing:border-box;-webkit-tap-highlight-color:transparent}
html{background:var(--ground)}
html,body{margin:0;padding:0;color:var(--label);font-family:var(--font);
  -webkit-font-smoothing:antialiased;text-rendering:optimizeLegibility}
body{
  min-height:100dvh;
  padding:calc(10px + var(--safe-t)) var(--pad) calc(var(--dock-h) + var(--safe-b) + 28px);
  background:var(--ground);
  letter-spacing:-.022em;
}

/* —— Large Title —— */
.page-title{
  font-size:34px;line-height:41px;font-weight:700;letter-spacing:.37px;
  margin:2px 0 2px;font-family:"SF Pro Display",var(--font);
}
.page-sub{margin:0 0 20px;font-size:15px;line-height:20px;font-weight:400;color:var(--label-2);letter-spacing:-.24px}

/* —— Content layer (standard materials — never glass) —— */
/* iOS 26+: title-case section headers, more padding, rounder groups */
.section-label{
  margin:22px 4px 8px;font-size:20px;line-height:25px;font-weight:700;
  letter-spacing:.38px;color:var(--label)}
.section-label.sub{
  margin:16px 4px 6px;font-size:13px;line-height:18px;font-weight:400;
  letter-spacing:-.08px;color:var(--label-2);text-transform:none}
.group,.list,.card.msg{
  background:var(--surface);border-radius:var(--r-group);overflow:hidden;
  box-shadow:0 0 0 .5px var(--hairline);margin:0 0 14px}
.row{display:grid;grid-template-columns:1fr 1fr}
.field{padding:14px 16px;min-width:0}
.field + .field{border-left:.5px solid var(--separator)}
.field-row{
  display:flex;align-items:center;justify-content:space-between;gap:12px;
  padding:14px 16px;border-top:.5px solid var(--separator);min-height:54px}
.field-row:first-child{border-top:0}
label{display:block;font-size:13px;line-height:18px;color:var(--label-2);margin:0 0 4px}
.field-row label{margin:0;flex:1;font-size:17px;line-height:22px;color:var(--label);letter-spacing:-.41px}
input,select,button{font:inherit;color:var(--label)}
input[type=number],input[type=password],input[type=text],select{
  width:100%;padding:0;border:0;background:transparent;outline:none;
  font-size:17px;line-height:22px;letter-spacing:-.41px;
  color:var(--label);-webkit-appearance:none;appearance:none}
.field-row input,.field-row select{width:auto;max-width:58%;text-align:right;color:var(--tint);font-weight:400}
select{background-image:none}
.footer-note{padding:8px 16px 14px;font-size:13px;line-height:18px;color:var(--label-2)}
#status{
  min-height:1.2em;margin:2px 4px 0;font-size:13px;line-height:18px;color:var(--label-2);
  transition:opacity .25s var(--spring)}
#status:empty{opacity:0}

/* —— Liquid Glass Regular (floating chrome) —— */
.glass{
  --lg-mx:50%; --lg-my:18%;
  position:relative;isolation:isolate;
  border-radius:var(--dock-r);
  color:var(--label);
  background:
    radial-gradient(120% 90% at 10% -15%, rgba(180,210,255,calc(var(--lg-a)*.55)), transparent 52%),
    radial-gradient(90% 80% at 95% 120%, rgba(255,230,200,calc(var(--lg-a)*.35)), transparent 55%),
    linear-gradient(155deg,
      rgb(var(--lg-tint) / calc(var(--lg-a) + .1)) 0%,
      rgb(var(--lg-tint) / var(--lg-a-lo)) 48%,
      rgb(var(--lg-tint) / var(--lg-a)) 100%);
  -webkit-backdrop-filter:blur(var(--lg-blur)) saturate(var(--lg-sat)) brightness(var(--lg-bright));
  backdrop-filter:
    var(--lg-refraction, )
    blur(var(--lg-blur)) saturate(var(--lg-sat)) brightness(var(--lg-bright));
  box-shadow:var(--lg-drop), var(--lg-bevel);
  transition:box-shadow .4s ease, background .4s ease;
}
/* Specular rim (lensing edge definition) */
.glass::before{
  content:"";position:absolute;inset:0;border-radius:inherit;padding:1.25px;
  pointer-events:none;z-index:2;
  background:
    linear-gradient(145deg,
      rgba(255,255,255,calc(var(--lg-rim)*1)) 0%,
      rgba(255,255,255,calc(var(--lg-rim)*.45)) 16%,
      rgba(255,255,255,0) 42%,
      rgba(255,255,255,calc(var(--lg-rim)*.12)) 72%,
      rgba(255,255,255,calc(var(--lg-rim)*.7)) 100%),
    conic-gradient(from 210deg at 50% 50%,
      rgba(255,255,255,.32) 0deg, transparent 55deg,
      rgba(255,255,255,.08) 140deg, transparent 220deg,
      rgba(255,255,255,.22) 310deg, rgba(255,255,255,.32) 360deg);
  -webkit-mask:linear-gradient(#000 0 0) content-box, linear-gradient(#000 0 0);
  mask:linear-gradient(#000 0 0) content-box, linear-gradient(#000 0 0);
  -webkit-mask-composite:xor; mask-composite:exclude;
}
/* Sky sheen + live specular */
.glass::after{
  content:"";position:absolute;inset:0;border-radius:inherit;pointer-events:none;z-index:1;
  background:
    radial-gradient(120% 70% at 50% -30%, rgba(255,255,255,.55), rgba(255,255,255,.1) 42%, transparent 65%),
    radial-gradient(28% 20% at 12% 8%, rgba(255,255,255,.5), transparent 70%),
    radial-gradient(42% 42% at var(--lg-mx) var(--lg-my), rgba(255,255,255,.28), transparent 70%);
  mix-blend-mode:screen;opacity:.75;
  transition:opacity .3s ease;
}
@media (prefers-color-scheme:dark){ .glass::after{opacity:.4} }
.glass > *{position:relative;z-index:3}

html.lg-no-refract .glass{
  -webkit-backdrop-filter:blur(var(--lg-blur)) saturate(var(--lg-sat)) brightness(var(--lg-bright));
  backdrop-filter:blur(var(--lg-blur)) saturate(var(--lg-sat)) brightness(var(--lg-bright));
}

@media (prefers-reduced-transparency:reduce){
  .glass,.glass-pill{
    background:var(--lg-solid)!important;
    -webkit-backdrop-filter:none!important;backdrop-filter:none!important;
    box-shadow:0 12px 32px -16px rgba(0,0,0,.35), inset 0 0 0 .5px var(--separator)!important;
  }
  .glass::before,.glass::after,.glass-pill::before,.glass-pill::after{display:none!important}
  .scroll-edge{display:none!important}
}
@media (prefers-contrast:more){
  .glass{background:color-mix(in srgb,var(--lg-solid) 86%, var(--label) 14%)!important;
    -webkit-backdrop-filter:blur(8px) saturate(120%)!important;
    backdrop-filter:blur(8px) saturate(120%)!important}
}
@media (prefers-reduced-motion:reduce){
  .glass,.action-dock button,.glass-pill,#searchHereBtn,.station{transition-duration:.001ms!important}
}
@supports not ((backdrop-filter:blur(1px)) or (-webkit-backdrop-filter:blur(1px))){
  .glass,.glass-pill{background:var(--lg-solid)}
}

/* Soft scroll-edge under floating dock (iOS soft style) */
.scroll-edge{
  position:fixed;left:0;right:0;bottom:0;height:calc(var(--dock-h) + var(--safe-b) + 48px);
  z-index:90;pointer-events:none;
  background:linear-gradient(180deg,
    transparent 0%,
    color-mix(in srgb, var(--ground) 35%, transparent) 45%,
    color-mix(in srgb, var(--ground) 78%, transparent) 100%);
  -webkit-mask-image:linear-gradient(180deg, transparent 0%, #000 55%, #000 100%);
  mask-image:linear-gradient(180deg, transparent 0%, #000 55%, #000 100%);
}
.scroll-edge::before,.scroll-edge::after{
  content:"";position:absolute;left:0;right:0;bottom:0;top:0;
  -webkit-backdrop-filter:blur(var(--b)) saturate(140%);
  backdrop-filter:blur(var(--b)) saturate(140%);
  -webkit-mask-image:linear-gradient(180deg, transparent var(--a), #000 var(--z));
  mask-image:linear-gradient(180deg, transparent var(--a), #000 var(--z));
}
.scroll-edge::before{--b:4px; --a:20%; --z:70%}
.scroll-edge::after{--b:12px; --a:35%; --z:100%}

/* Floating action capsule — one glass group, concentric buttons */
.action-dock{
  position:fixed;left:max(var(--pad), calc(50% - 220px));right:max(var(--pad), calc(50% - 220px));
  bottom:calc(16px + var(--safe-b));
  z-index:100;display:grid;grid-template-columns:1.15fr 1fr;gap:4px;
  padding:var(--dock-pad);border-radius:var(--dock-r);
  max-width:440px;margin:0 auto;
}
.action-dock button{
  appearance:none;border:0;border-radius:var(--btn-r);
  height:52px;padding:0 16px;font-size:17px;line-height:22px;font-weight:600;
  letter-spacing:-.41px;cursor:pointer;
  transition:transform .18s var(--spring), filter .18s ease, background .2s ease;
}
.action-dock button:active{transform:scale(.96)}
.primary{
  background:var(--tint);color:var(--on-tint);
  box-shadow:inset 0 1px 0 rgba(255,255,255,.28), 0 1px 0 rgba(0,0,0,.04);
}
.ghost{
  background:transparent;color:var(--tint);
}
.ghost:active{background:var(--fill)}

/* Compact glass pill (Search Here over map) */
.glass-pill{
  --lg-mx:50%; --lg-my:30%;
  position:relative;isolation:isolate;
  display:inline-flex;align-items:center;justify-content:center;
  border:0;border-radius:var(--r-capsule);
  padding:12px 20px;font-size:15px;line-height:20px;font-weight:600;
  letter-spacing:-.24px;color:var(--label);cursor:pointer;
  background:
    linear-gradient(160deg,
      rgb(var(--lg-tint) / calc(var(--lg-a) + .14)) 0%,
      rgb(var(--lg-tint) / var(--lg-a-lo)) 100%);
  -webkit-backdrop-filter:blur(16px) saturate(var(--lg-sat)) brightness(var(--lg-bright));
  backdrop-filter:
    var(--lg-refraction, )
    blur(16px) saturate(var(--lg-sat)) brightness(var(--lg-bright));
  box-shadow:var(--lg-drop), var(--lg-bevel);
  transition:transform .18s var(--spring), opacity .25s ease;
}
.glass-pill::before{
  content:"";position:absolute;inset:0;border-radius:inherit;padding:1px;pointer-events:none;
  background:linear-gradient(145deg, rgba(255,255,255,calc(var(--lg-rim)*.95)), transparent 40%, rgba(255,255,255,calc(var(--lg-rim)*.55)));
  -webkit-mask:linear-gradient(#000 0 0) content-box, linear-gradient(#000 0 0);
  mask:linear-gradient(#000 0 0) content-box, linear-gradient(#000 0 0);
  -webkit-mask-composite:xor; mask-composite:exclude;
}
.glass-pill:active{transform:scale(.97)}

.pill{display:inline-flex;align-items:center;font-size:12px;line-height:16px;font-weight:600;
  padding:3px 8px;border-radius:var(--r-capsule);background:var(--fill);color:var(--label-2)}
.pill.ok{background:rgba(52,199,89,.16);color:var(--sys-green)}
.pill.warn{background:rgba(255,204,0,.2);color:#9A6700}
.pill.off{background:rgba(255,149,0,.18);color:var(--sys-orange)}
@media (prefers-color-scheme:dark){
  .pill.ok{background:rgba(48,209,88,.2);color:var(--sys-green)}
  .pill.warn{background:rgba(255,214,10,.16);color:var(--sys-yellow)}
  .pill.off{background:rgba(255,159,10,.2);color:var(--sys-orange)}
}

/* Map sheet */
#mapCard{display:none;margin:0 0 14px;border-radius:var(--r-sheet);overflow:hidden;background:var(--surface);
  box-shadow:0 0 0 .5px var(--hairline)}
#mapCard.show{display:block;animation:ios-in .42s var(--spring) both}
#mapWrap{position:relative}
#map{height:min(46vh,420px);width:100%;background:var(--surface-elevated)}
#searchHereBar{
  display:none;position:absolute;left:0;right:0;top:14px;z-index:5;
  justify-content:center;pointer-events:none}
#searchHereBar.show{display:flex;animation:ios-in .32s var(--spring) both}
#searchHereBtn{pointer-events:auto;color:var(--tint)}
#mapMeta{display:flex;justify-content:space-between;gap:8px;align-items:center;
  padding:11px 16px;border-top:.5px solid var(--separator);font-size:13px;color:var(--label-2);background:var(--surface)}
#mapMeta a{color:var(--tint);text-decoration:none;font-weight:500}

.list:empty{display:none}
.station{display:block;text-decoration:none;color:inherit;padding:15px 16px;
  border-top:.5px solid var(--separator);background:var(--surface);
  transition:background .15s ease}
.station:first-child{border-top:0}
.station:active{background:var(--fill)}
.station h2{margin:0 0 5px;font-size:17px;line-height:22px;font-weight:600;letter-spacing:-.41px}
.meta{color:var(--label-2);font-size:13px;line-height:18px;margin:0 0 6px}
.price{font-size:15px;line-height:20px;margin:2px 0;color:var(--sys-green);font-weight:600}
.petrol{font-size:13px;line-height:18px;margin:0 0 6px;color:var(--label-2)}
.petrol strong{color:var(--label);font-weight:600}
.tags{display:flex;flex-wrap:wrap;gap:6px;margin:0 0 4px}
.advice{font-size:13px;line-height:18px;margin:6px 0 0;color:var(--label-2)}
.card.msg{padding:18px 16px}
.card.msg strong{font-size:17px;font-weight:600;display:block;margin:0 0 4px}
.leaflet-container{font:inherit;background:var(--surface-elevated)}
.pin{
  width:28px;height:28px;border-radius:50% 50% 50% 0;transform:rotate(-45deg);
  border:2px solid #fff;box-shadow:0 2px 8px rgba(0,0,0,.28);
  display:flex;align-items:center;justify-content:center}
.pin span{transform:rotate(45deg);font-size:11px;font-weight:700;color:#fff}
.pin.hwy{background:var(--sys-green)}
.pin.off{background:var(--sys-orange)}
.pin.you{background:var(--sys-blue);border-radius:50%;transform:none}
.pin.you span{transform:none;color:#fff;font-size:10px}
.gm-style .gm-style-iw-c{border-radius:16px!important}
details.map-key{border-top:.5px solid var(--separator)}
details.map-key summary{
  cursor:pointer;color:var(--label);font-size:17px;line-height:22px;
  padding:14px 16px;list-style:none;display:flex;justify-content:space-between;align-items:center}
details.map-key summary::-webkit-details-marker{display:none}
details.map-key summary::after{content:"›";color:var(--label-3);font-size:22px;transform:rotate(90deg);transition:transform .2s var(--spring)}
details.map-key[open] summary::after{transform:rotate(-90deg)}
#logoutRow{margin:8px 4px 0}
#logoutRow a{color:var(--tint);text-decoration:none;font-size:15px;font-weight:500}
#mapsKeyPanel .btns{display:grid;grid-template-columns:1fr 1fr;gap:8px;padding:0 16px 14px}
#mapsKeyPanel .btns button{
  appearance:none;border:0;border-radius:var(--r-capsule);padding:12px;font-weight:600;
  background:var(--fill);color:var(--tint);font-size:15px}
#mapsKeyPanel .row{display:block;padding:0 16px 8px}

@keyframes ios-in{
  from{opacity:0;transform:translateY(8px) scale(.985)}
  to{opacity:1;transform:none}
}
@media (max-width:420px){
  .action-dock{left:var(--pad);right:var(--pad);max-width:none}
  .action-dock button{font-size:16px}
}
</style>
</head>
<body>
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
      <label for="reserve">Safety reserve %</label>
      <input id="reserve" type="number" inputmode="decimal" min="0" max="30" step="1" value="5" />
    </div>
    <details class="map-key" id="mapsKeyPanel">
      <summary>Google Maps API key</summary>
      <div class="row" style="display:block;padding:0 16px 8px">
        <input id="gmapsKey" type="password" autocomplete="off" placeholder="Local only" />
      </div>
      <div class="btns">
        <button type="button" id="saveKeyBtn">Save</button>
        <button type="button" id="clearKeyBtn">Clear</button>
      </div>
      <p class="footer-note">Hidden when the password server injects the key.</p>
    </details>
  </div>
  <p id="status"></p>
  <p class="meta" id="logoutRow" style="display:none"><a href="/logout">Log Out</a></p>

  <div id="mapCard">
    <div id="mapWrap">
      <div id="map" role="img" aria-label="Map of reachable CNG stations"></div>
      <div id="searchHereBar">
        <button type="button" class="glass-pill lg-refract" id="searchHereBtn" data-lg-bezel="12" data-lg-disp="14">Search Here</button>
      </div>
    </div>
    <div id="mapMeta">
      <span id="mapEngine">Map</span>
      <a id="openAllMaps" href="#" target="_blank" rel="noopener">Open in Maps</a>
    </div>
  </div>

  <div class="section-label" id="resultsLabel" style="display:none">Stations</div>
  <div id="results" class="list"></div>

  <div class="scroll-edge" aria-hidden="true"></div>
  <div class="action-dock glass lg-refract" id="actionDock" data-lg-bezel="14" data-lg-disp="18" role="toolbar" aria-label="Location">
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
  if (show && window.LiquidGlass) setTimeout(function () { window.LiquidGlass.refresh(); }, 40);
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
/* —— Liquid Glass: rounded-rect lens refraction (Chromium) + live sheen —— */
(function () {
  "use strict";
  var NS = "http://www.w3.org/2000/svg";
  var XLINK = "http://www.w3.org/1999/xlink";
  var clamp = function (v, a, b) { return Math.min(b, Math.max(a, v)); };
  var isChromium = /Chrome\/|Chromium\/|Edg\//.test(navigator.userAgent);
  var supported = false;
  try {
    supported = isChromium && (CSS.supports("backdrop-filter", "url(#lg-probe)") || CSS.supports("-webkit-backdrop-filter", "url(#lg-probe)"));
  } catch (_) { supported = false; }
  if (!supported) document.documentElement.classList.add("lg-no-refract");

  var NEUTRAL = 128, svg = null, uid = 0;
  var filterCache = new Map(), applied = new WeakMap(), observed = new WeakSet();
  var pending = new Set(), flushScheduled = false, observer = null;

  function sdRoundRect(px, py, hw, hh, r) {
    var qx = Math.abs(px) - (hw - r), qy = Math.abs(py) - (hh - r);
    return Math.hypot(Math.max(qx, 0), Math.max(qy, 0)) + Math.min(Math.max(qx, qy), 0) - r;
  }
  function profile(u) { var s = 1 - u; return s * s * (3 - 2 * s); }

  function buildMap(w, h, radius, bezel) {
    var W = Math.max(2, Math.round(w)), H = Math.max(2, Math.round(h));
    var canvas = document.createElement("canvas");
    canvas.width = W; canvas.height = H;
    var ctx = canvas.getContext("2d");
    var image = ctx.createImageData(W, H);
    var data = image.data;
    for (var i = 0; i < data.length; i += 4) { data[i] = NEUTRAL; data[i + 1] = NEUTRAL; data[i + 2] = NEUTRAL; data[i + 3] = 255; }
    var hw = w / 2, hh = h / 2, eps = 1;
    var sd = function (x, y) { return sdRoundRect(x - hw, y - hh, hw, hh, radius); };
    for (var y = 0; y < H; y++) {
      var py = y + 0.5;
      for (var x = 0; x < W; x++) {
        var px = x + 0.5;
        var depth = -sd(px, py);
        if (depth <= 0 || depth >= bezel) continue;
        var magnitude = profile(depth / bezel);
        if (magnitude < 0.004) continue;
        var gx = (sd(px + eps, py) - sd(px - eps, py)) / (2 * eps);
        var gy = (sd(px, py + eps) - sd(px, py - eps)) / (2 * eps);
        var len = Math.hypot(gx, gy) || 1;
        var idx = (y * W + x) * 4;
        data[idx] = clamp(NEUTRAL + (-gx / len) * magnitude * 127, 0, 255);
        data[idx + 1] = clamp(NEUTRAL + (-gy / len) * magnitude * 127, 0, 255);
      }
    }
    ctx.putImageData(image, 0, 0);
    return canvas.toDataURL("image/png");
  }

  function ensureSvg() {
    if (svg) return svg;
    svg = document.createElementNS(NS, "svg");
    svg.setAttribute("width", "0"); svg.setAttribute("height", "0");
    svg.setAttribute("aria-hidden", "true");
    svg.style.cssText = "position:fixed;top:0;left:0;width:0;height:0;overflow:hidden;pointer-events:none;";
    document.body.appendChild(svg);
    return svg;
  }

  function createFilter(w, h, radius, bezel, maxDisp) {
    var W = Math.round(w), H = Math.round(h);
    var id = "lg-filter-" + (++uid);
    var mapUrl = buildMap(W, H, radius, bezel);
    var filter = document.createElementNS(NS, "filter");
    filter.setAttribute("id", id);
    filter.setAttribute("filterUnits", "userSpaceOnUse");
    filter.setAttribute("x", "0"); filter.setAttribute("y", "0");
    filter.setAttribute("width", String(W)); filter.setAttribute("height", String(H));
    filter.setAttribute("color-interpolation-filters", "sRGB");
    var feImage = document.createElementNS(NS, "feImage");
    feImage.setAttribute("x", "0"); feImage.setAttribute("y", "0");
    feImage.setAttribute("width", String(W)); feImage.setAttribute("height", String(H));
    feImage.setAttribute("preserveAspectRatio", "none");
    feImage.setAttribute("result", "map");
    feImage.setAttribute("href", mapUrl);
    feImage.setAttributeNS(XLINK, "xlink:href", mapUrl);
    var disp = document.createElementNS(NS, "feDisplacementMap");
    disp.setAttribute("in", "SourceGraphic"); disp.setAttribute("in2", "map");
    disp.setAttribute("scale", String(maxDisp * 2));
    disp.setAttribute("xChannelSelector", "R"); disp.setAttribute("yChannelSelector", "G");
    filter.appendChild(feImage); filter.appendChild(disp);
    ensureSvg().appendChild(filter);
    return { id: id };
  }

  function apply(el) {
    if (!supported) return;
    var rect = el.getBoundingClientRect();
    var w = rect.width, h = rect.height;
    if (w < 10 || h < 10) return;
    var cs = getComputedStyle(el);
    var radius = Math.min(parseFloat(cs.borderTopLeftRadius) || 0, Math.min(w, h) / 2);
    var autoBezel = clamp(Math.min(w, h) * 0.05, 8, 20);
    var bezel = clamp(Number(el.dataset.lgBezel) || autoBezel, 6, 30);
    var maxDisp = clamp(Number(el.dataset.lgDisp) || bezel * 1.2, 4, 44);
    var key = Math.round(w) + "x" + Math.round(h) + ":" + Math.round(radius) + ":" + Math.round(bezel) + ":" + Math.round(maxDisp);
    if (applied.get(el) === key) return;
    var entry = filterCache.get(key);
    if (!entry) { entry = createFilter(w, h, radius, bezel, maxDisp); filterCache.set(key, entry); }
    el.style.setProperty("--lg-refraction", "url(#" + entry.id + ")");
    applied.set(el, key);
  }

  function schedule(el) {
    pending.add(el);
    if (flushScheduled) return;
    flushScheduled = true;
    requestAnimationFrame(function () {
      flushScheduled = false;
      var list = Array.from(pending); pending.clear();
      for (var i = 0; i < list.length; i++) {
        try { apply(list[i]); } catch (e) { console.warn("liquid-glass", e); }
      }
    });
  }

  function initGlass() {
    if (!supported) return;
    if (!observer) {
      observer = new ResizeObserver(function (entries) {
        for (var i = 0; i < entries.length; i++) schedule(entries[i].target);
      });
    }
    document.querySelectorAll(".lg-refract").forEach(function (el) {
      if (observed.has(el)) return;
      observed.add(el); observer.observe(el); schedule(el);
    });
  }

  function bindSheen(el) {
    if (!el) return;
    function setSheen(e) {
      var r = el.getBoundingClientRect();
      var pt = e.touches && e.touches[0] ? e.touches[0] : e;
      el.style.setProperty("--lg-mx", clamp(((pt.clientX - r.left) / r.width) * 100, 0, 100) + "%");
      el.style.setProperty("--lg-my", clamp(((pt.clientY - r.top) / r.height) * 100, 0, 100) + "%");
    }
    el.addEventListener("pointermove", setSheen, { passive: true });
  }

  /* Device tilt specular (subtle) */
  if (window.DeviceOrientationEvent && !window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
    window.addEventListener("deviceorientation", function (e) {
      if (e.gamma == null || e.beta == null) return;
      var mx = clamp(50 + e.gamma * 1.2, 5, 95);
      var my = clamp(30 + (e.beta - 45) * 0.6, 5, 90);
      document.querySelectorAll(".glass, .glass-pill").forEach(function (el) {
        if (el.matches(":hover")) return;
        el.style.setProperty("--lg-mx", mx + "%");
        el.style.setProperty("--lg-my", my + "%");
      });
    }, { passive: true });
  }

  bindSheen(document.getElementById("actionDock"));
  bindSheen(document.getElementById("searchHereBtn"));
  if (document.readyState === "complete") requestAnimationFrame(initGlass);
  else window.addEventListener("load", function () { requestAnimationFrame(initGlass); }, { once: true });
  window.LiquidGlass = { refresh: function () { document.querySelectorAll(".lg-refract").forEach(schedule); } };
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
