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
/* iOS 26/27 Settings + Liquid Glass Regular
   Specs: WWDC25/HIG Materials; list metrics (26pt radius, 52pt rows, 20pt inset);
   glass tint/blur calibrated to macOS 26 Control Center (regular: blur 12, tint ~66%).
   Glass ONLY on floating toolbar. Content = opaque inset-grouped. */
:root{
  --ground:#F2F2F7;
  --surface:#FFFFFF;
  --fill:rgba(120,120,128,.12);
  --label:#000000;
  --label-2:rgba(60,60,67,.6);
  --label-3:rgba(60,60,67,.3);
  --separator:rgba(60,60,67,.29);
  --tint:#007AFF;
  --on-tint:#FFFFFF;
  --sys-green:#34C759;
  --sys-orange:#FF9500;
  --sys-yellow:#FFCC00;
  --sys-blue:#007AFF;
  --sys-red:#FF3B30;
  --list-inset:20px;
  --list-radius:26px;
  --row-pad-x:16px;
  --row-pad-y:14px;
  --row-min:52px;
  --header:17px;
  --footer:13px;
  --section-gap:28px;
  /* Liquid Glass Regular — measured Control Center */
  --lg-blur:12px;
  --lg-sat:180%;
  --lg-bright:1.06;
  --lg-contrast:1.04;
  --lg-tint:rgba(248,248,250,.66);
  --lg-shadow:0 8px 28px rgba(0,0,0,.12), 0 2px 6px rgba(0,0,0,.06);
  --lg-rim-t:rgba(255,255,255,.92);
  --lg-rim-b:rgba(255,255,255,.55);
  --lg-rim-side:rgba(0,0,0,.10);
  --font:-apple-system,BlinkMacSystemFont,"SF Pro Text","SF Pro Display","Helvetica Neue",Helvetica,Arial,sans-serif;
  --safe-b:env(safe-area-inset-bottom,0px);
  --safe-t:env(safe-area-inset-top,0px);
  --toolbar-h:64px;
  color-scheme:light dark;
}
@media (prefers-color-scheme:dark){
  :root{
    --ground:#000000;
    --surface:#1C1C1E;
    --fill:rgba(120,120,128,.24);
    --label:#F5F5F7;
    --label-2:rgba(235,235,245,.6);
    --label-3:rgba(235,235,245,.3);
    --separator:rgba(84,84,88,.65);
    --tint:#0A84FF;
    --sys-green:#30D158;
    --sys-orange:#FF9F0A;
    --sys-yellow:#FFD60A;
    --sys-blue:#0A84FF;
    --sys-red:#FF453A;
    --lg-tint:rgba(34,34,38,.62);
    --lg-shadow:0 10px 32px rgba(0,0,0,.55), 0 2px 8px rgba(0,0,0,.35);
    --lg-rim-t:rgba(255,255,255,.38);
    --lg-rim-b:rgba(255,255,255,.18);
    --lg-rim-side:rgba(255,255,255,.08);
  }
}
*{box-sizing:border-box;-webkit-tap-highlight-color:transparent}
html,body{margin:0;padding:0;background:var(--ground);color:var(--label);font-family:var(--font);
  -webkit-font-smoothing:antialiased;-moz-osx-font-smoothing:grayscale}
body{
  min-height:100dvh;
  padding:calc(8px + var(--safe-t)) var(--list-inset) calc(var(--toolbar-h) + var(--safe-b) + 28px);
  letter-spacing:-.022em;
}

.page-title{
  margin:4px 0 2px;
  font-size:34px;line-height:41px;font-weight:700;letter-spacing:.37px;
}
.page-sub{
  margin:0 0 8px;
  font-size:15px;line-height:20px;color:var(--label-2);letter-spacing:-.24px;
}

.section-label{
  margin:var(--section-gap) 4px 8px;
  font-size:var(--header);line-height:22px;font-weight:600;
  letter-spacing:-.41px;color:var(--label-2);
}
.group,.list,.card.msg{
  background:var(--surface);
  border-radius:var(--list-radius);
  overflow:hidden;
}
#status{margin:10px 4px 0;min-height:18px;font-size:var(--footer);line-height:18px;color:var(--label-2)}
#status:empty{display:none}
#logoutRow{margin:12px 4px 0}
#logoutRow a{color:var(--tint);text-decoration:none;font-size:17px}

.row{display:grid;grid-template-columns:1fr 1fr}
.field{padding:var(--row-pad-y) var(--row-pad-x);min-width:0}
.field + .field{border-left:.5px solid var(--separator)}
.field-row{
  display:flex;align-items:center;justify-content:space-between;gap:12px;
  min-height:var(--row-min);
  padding:var(--row-pad-y) var(--row-pad-x);
  border-top:.5px solid var(--separator);
}
label{display:block;font-size:13px;line-height:18px;color:var(--label-2);margin:0 0 4px}
.field-row label{margin:0;flex:1;font-size:17px;line-height:22px;color:var(--label);letter-spacing:-.41px}
input,select,button{font:inherit;color:var(--label)}
input[type=number],input[type=password],input[type=text],select{
  width:100%;border:0;padding:0;background:transparent;outline:none;
  font-size:17px;line-height:22px;letter-spacing:-.41px;
  color:var(--label);-webkit-appearance:none;appearance:none;
}
.field-row input[type=checkbox]{
  width:22px;height:22px;margin:0;flex-shrink:0;accent-color:var(--tint);cursor:pointer;
}
.field-row input,.field-row select{
  width:auto;max-width:58%;text-align:right;color:var(--label-2);
}
.footer-note{padding:8px var(--row-pad-x) 14px;font-size:var(--footer);line-height:18px;color:var(--label-2)}

/* Liquid Glass Regular — 4-layer toolbar only */
.toolbar{
  position:fixed;
  left:50%;
  bottom:calc(14px + var(--safe-b));
  transform:translateX(-50%);
  z-index:100;
  width:min(calc(100% - 40px), 420px);
  height:56px;
  border-radius:999px;
  isolation:isolate;
}
.toolbar-fx,.toolbar-tint,.toolbar-shine{
  position:absolute;inset:0;border-radius:inherit;pointer-events:none;
}
.toolbar-fx{
  z-index:0;
  -webkit-backdrop-filter:blur(var(--lg-blur)) saturate(var(--lg-sat)) brightness(var(--lg-bright)) contrast(var(--lg-contrast));
  backdrop-filter:blur(var(--lg-blur)) saturate(var(--lg-sat)) brightness(var(--lg-bright)) contrast(var(--lg-contrast));
}
.toolbar-tint{
  z-index:1;
  background:var(--lg-tint);
  box-shadow:var(--lg-shadow);
}
.toolbar-shine{
  z-index:2;
  box-shadow:
    inset 0 1px 0 var(--lg-rim-t),
    inset 0 -1px 0 var(--lg-rim-b),
    inset 0 0 0 .5px var(--lg-rim-side);
  background:linear-gradient(180deg, rgba(255,255,255,.22) 0%, rgba(255,255,255,0) 42%);
}
@media (prefers-color-scheme:dark){
  .toolbar-shine{background:linear-gradient(180deg, rgba(255,255,255,.10) 0%, rgba(255,255,255,0) 40%)}
}
.toolbar-inner{
  position:relative;z-index:3;
  display:grid;grid-template-columns:1.2fr 1fr;gap:4px;
  height:100%;padding:4px;
}
.toolbar-inner button{
  appearance:none;border:0;border-radius:999px;
  height:100%;padding:0 14px;
  font-size:17px;line-height:22px;font-weight:600;letter-spacing:-.41px;
  cursor:pointer;
  transition:transform .16s cubic-bezier(.2,.9,.3,1), background-color .15s ease;
}
.toolbar-inner button:active{transform:scale(.97)}
.primary{background:var(--tint);color:var(--on-tint)}
.ghost{background:transparent;color:var(--tint)}
.ghost:active{background:var(--fill)}

@media (prefers-reduced-transparency:reduce){
  .toolbar-fx{-webkit-backdrop-filter:none!important;backdrop-filter:none!important}
  .toolbar-tint{background:var(--surface)!important}
  .toolbar-shine{display:none}
  .scroll-edge{display:none!important}
}
@supports not ((backdrop-filter:blur(1px)) or (-webkit-backdrop-filter:blur(1px))){
  .toolbar-tint{background:var(--surface)}
}

.scroll-edge{
  position:fixed;left:0;right:0;bottom:0;height:calc(88px + var(--safe-b));
  z-index:90;pointer-events:none;
  background:linear-gradient(180deg, transparent, color-mix(in srgb, var(--ground) 55%, transparent));
}

#mapCard{
  display:none;margin:var(--section-gap) 0 0;
  border-radius:var(--list-radius);overflow:hidden;background:var(--surface);
  /* Avoid subpixel gaps under Google Maps tiles on iOS Safari */
  transform:translateZ(0);
}
#mapCard.show{display:block}
#mapWrap{position:relative;background:var(--surface)}
#map{
  width:100%;
  height:min(42dvh, 380px);
  min-height:240px;
  max-height:420px;
  background:#E5E5EA;
  position:relative;
  overflow:hidden;
  /* Force a compositing layer — fixes black strip under tiles on iOS */
  -webkit-transform:translateZ(0);
  transform:translateZ(0);
}
@supports not (height:1dvh){
  #map{height:min(42vh, 380px)}
}
@media (max-width:480px){
  /* Fixed height on phones — Safari dynamic toolbars break vh/dvh map sizing */
  #map{height:260px;min-height:260px;max-height:260px}
}
@media (prefers-color-scheme:dark){#map{background:#1C1C1E}}
#map .gm-style{border:0!important}
#map .gm-bundled-control,#map .gmnoprint{margin:0!important}
#searchHereBar{
  display:none;position:absolute;left:0;right:0;top:12px;z-index:5;
  justify-content:center;pointer-events:none;
}
#searchHereBar.show{display:flex}
#searchHereBtn{
  pointer-events:auto;
  appearance:none;border:0;border-radius:999px;
  padding:10px 18px;font-size:15px;font-weight:600;letter-spacing:-.24px;
  background:var(--surface);color:var(--tint);
  box-shadow:0 4px 16px rgba(0,0,0,.14), 0 0 0 .5px rgba(0,0,0,.06);
}
#searchHereBtn:active{transform:scale(.97)}
#mapMeta{
  display:flex;justify-content:space-between;align-items:center;gap:8px;
  padding:12px var(--row-pad-x);border-top:.5px solid var(--separator);
  font-size:13px;color:var(--label-2);background:var(--surface);
}
#mapMeta a{color:var(--tint);text-decoration:none;font-weight:500}

#resultsLabel{display:none}
#resultsLabel.show{display:block}
.list:empty{display:none}
.station{
  display:block;text-decoration:none;color:inherit;
  padding:15px var(--row-pad-x);
  border-top:.5px solid var(--separator);background:var(--surface);
}
.station:first-child{border-top:0}
.station:active,.station.selected{background:var(--fill)}
.station h2{margin:0 0 4px;font-size:17px;line-height:22px;font-weight:600;letter-spacing:-.41px}
.station-actions,.deal-actions{display:flex;flex-wrap:wrap;gap:8px;align-items:center}
.station-actions{margin-top:10px}
.station-actions button,.station-actions a,
.deal-actions button{
  appearance:none;border:0;border-radius:999px;padding:8px 14px;font:600 14px/1.2 var(--font);
  text-decoration:none;cursor:pointer;
  transition:transform .16s cubic-bezier(.2,.9,.3,1), opacity .15s ease;
}
.station-actions button:active,.station-actions a:active,
.deal-actions button:active{transform:scale(.97)}
.station-actions .pick{background:var(--tint);color:var(--on-tint)}
.station-actions .maps{background:var(--fill);color:var(--tint)}
.use-alt{background:var(--sys-green);color:#fff}
.revert-stop{background:var(--fill);color:var(--label)}
.pill.custom{background:rgba(0,122,255,.14);color:var(--tint)}
.advice.deal .deal-actions{margin-top:0}
.next-hop{
  display:none;margin:10px var(--list-inset) 0;padding:14px var(--row-pad-x);
  background:var(--surface);border-radius:var(--list-radius);
  border:.5px solid color-mix(in srgb, var(--tint) 28%, var(--separator));
}
.next-hop.show{display:block}
.next-hop strong{font-size:17px;line-height:22px}
.next-hop .meta{margin:6px 0 0;font-size:13px;line-height:18px;color:var(--label-2)}
.next-hop .hop-line{margin:10px 0 0;font-size:15px;line-height:20px}
.station.selected .pick{opacity:.72}
.pill.closed{background:rgba(255,59,48,.14);color:var(--sys-red)}
.pill.unknown{background:var(--fill);color:var(--label-2)}
.meta{color:var(--label-2);font-size:13px;line-height:18px;margin:0 0 6px}
.price{font-size:15px;line-height:20px;margin:2px 0;color:var(--sys-green);font-weight:600}
.petrol{font-size:13px;line-height:18px;margin:0 0 6px;color:var(--label-2)}
.petrol strong{color:var(--label);font-weight:600}
.tags{display:flex;flex-wrap:wrap;gap:6px;margin:0 0 4px}
.advice{font-size:13px;line-height:18px;margin:6px 0 0;color:var(--label-2)}
.advice.deal{
  display:flex;flex-direction:column;gap:10px;
  margin-top:8px;padding:10px 12px;border-radius:12px;
  background:rgba(52,199,89,.12);color:var(--sys-green);font-weight:500;
}
.advice.deal .deal-text{margin:0;font-size:inherit;line-height:inherit;font-weight:inherit}
.pill.deal{background:rgba(52,199,89,.18);color:var(--sys-green)}
.next-hop .advice.deal{font-size:14px;line-height:19px}
@media (prefers-color-scheme:dark){
  .advice.deal{background:rgba(48,209,88,.16)}
}
.card.msg{padding:16px;margin-top:var(--section-gap)}
.card.msg strong{display:block;font-size:17px;font-weight:600;margin:0 0 4px}

.pill{
  display:inline-flex;align-items:center;
  font-size:12px;line-height:16px;font-weight:600;
  padding:3px 8px;border-radius:999px;background:var(--fill);color:var(--label-2);
}
.pill.ok{background:rgba(52,199,89,.15);color:var(--sys-green)}
.pill.warn{background:rgba(255,204,0,.18);color:#9A6700}
.pill.off{background:rgba(255,149,0,.16);color:var(--sys-orange)}
@media (prefers-color-scheme:dark){
  .pill.ok{background:rgba(48,209,88,.18);color:var(--sys-green)}
  .pill.warn{background:rgba(255,214,10,.14);color:var(--sys-yellow)}
  .pill.off{background:rgba(255,159,10,.18);color:var(--sys-orange)}
}

.leaflet-container{font:inherit}
.pin{
  width:28px;height:28px;border-radius:50% 50% 50% 0;transform:rotate(-45deg);
  border:2px solid #fff;box-shadow:0 2px 6px rgba(0,0,0,.25);
  display:flex;align-items:center;justify-content:center;
}
.pin span{transform:rotate(45deg);font-size:11px;font-weight:700;color:#fff}
.pin.hwy{background:var(--sys-green)}
.pin.off{background:var(--sys-orange)}
.pin.you{background:var(--sys-blue);border-radius:50%;transform:none}
.pin.you span{transform:none;font-size:10px}
.gm-style .gm-style-iw-c{border-radius:14px!important}

details.map-key{border-top:.5px solid var(--separator)}
#rangePanel.map-key{border-top:0;margin-top:var(--section-gap)}
details.map-key summary{
  list-style:none;cursor:pointer;
  min-height:var(--row-min);
  padding:var(--row-pad-y) var(--row-pad-x);
  font-size:17px;line-height:22px;color:var(--label);
  display:flex;align-items:center;justify-content:space-between;
}
details.map-key summary::-webkit-details-marker{display:none}
details.map-key summary::after{content:"›";color:var(--label-3);font-size:20px;transform:rotate(90deg)}
details.map-key[open] summary::after{transform:rotate(-90deg)}
#mapsKeyPanel .btns,#rangePanel > .btns{display:grid;grid-template-columns:1fr 1fr;gap:8px;padding:0 var(--row-pad-x) 14px}
#mapsKeyPanel .btns button,#rangePanel > .btns button{
  appearance:none;border:0;border-radius:999px;padding:12px;
  font-size:15px;font-weight:600;background:var(--fill);color:var(--tint);
}
#mapsKeyPanel .row{display:block;padding:0 var(--row-pad-x) 8px}

.place-search-wrap{position:relative;padding:10px var(--row-pad-x) 4px}
.place-search-wrap > label{display:block;font-size:13px;line-height:18px;color:var(--label-2);margin:0 0 2px}
.start-gps-row{
  border-top:0!important;min-height:36px;padding-top:0;padding-bottom:8px;
}
.start-gps-row label{font-size:15px;line-height:20px;color:var(--label-2)}
.place-query:disabled,.place-search-btn:disabled{opacity:.45;cursor:not-allowed}
.place-search-row{display:flex;gap:8px;align-items:center}
.place-query{
  flex:1;width:100%;border:0;padding:8px 0;background:transparent;outline:none;
  font-size:17px;line-height:22px;letter-spacing:-.41px;color:var(--label);
}
.place-search-btn{
  appearance:none;border:0;border-radius:999px;padding:8px 14px;background:var(--fill);color:var(--tint);
  font:600 14px/1.2 var(--font);cursor:pointer;flex-shrink:0;
}
.place-picked{
  display:none;margin:0 var(--row-pad-x) 8px;font-size:13px;line-height:18px;color:var(--label-2);
}
.place-picked.show{display:block}
.place-results{
  display:none;margin:0 var(--row-pad-x) 10px;border-radius:12px;overflow:hidden;
  background:var(--fill);border:.5px solid var(--separator);
}
.place-results.show{display:block}
.place-results button{
  display:block;width:100%;text-align:left;appearance:none;border:0;border-bottom:.5px solid var(--separator);
  background:transparent;padding:12px 14px;font:400 15px/20px var(--font);color:var(--label);cursor:pointer;
}
.place-results button:last-child{border-bottom:0}
.place-results button:active{background:var(--surface)}
.place-results .dest-sub{display:block;margin-top:2px;font-size:12px;line-height:16px;color:var(--label-2)}
</style>
</head>
<body>
  <h1 class="page-title">CNG Planner</h1>
  <p class="page-sub">Green = no toll exit · Orange = exit + re-enter</p>

  <details class="map-key group" id="rangePanel">
    <summary>Range</summary>
    <div class="row">
      <div class="field">
        <label for="cngKm">CNG remaining</label>
        <input id="cngKm" type="number" inputmode="decimal" min="0" max="600" step="1" value="400" />
      </div>
      <div class="field">
        <label for="petrolKm">Petrol remaining</label>
        <input id="petrolKm" type="number" inputmode="decimal" min="0" max="200" step="1" value="120" />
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
    <div class="field-row">
      <label for="avgSpeed">Avg speed (km/h)</label>
      <input id="avgSpeed" type="number" inputmode="decimal" min="40" max="130" step="5" value="110" />
    </div>
    <div class="field-row">
      <label for="openOnly">Open now only</label>
      <select id="openOnly">
        <option value="0">Show all</option>
        <option value="1">Hide closed</option>
      </select>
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
    <div class="btns">
      <button type="button" id="saveRangeBtn">Save</button>
      <button type="button" id="clearRangeBtn">Reset</button>
    </div>
    <p class="footer-note">Settings and open/closed state are saved in this browser. Tap the Range header to hide.</p>
  </details>

  <div class="section-label">Along route</div>
  <div class="group">
    <form class="place-search-wrap" id="startSearchWrap" action="#" method="get">
      <label for="startQuery">Start point</label>
      <div class="place-search-row">
        <input id="startQuery" class="place-query" type="search" enterkeyhint="search" autocomplete="off" spellcheck="false"
          placeholder="e.g. Athens, Igoumenitsa" />
        <button type="submit" id="startSearchBtn" class="place-search-btn">Search</button>
      </div>
    </form>
    <div class="field-row start-gps-row">
      <label for="startUseGps">Use current location</label>
      <input id="startUseGps" type="checkbox" />
    </div>
    <p id="startPicked" class="place-picked"></p>
    <div id="startResults" class="place-results" role="listbox" aria-label="Start point matches"></div>
    <form class="place-search-wrap" id="destSearchWrap" action="#" method="get">
      <label for="destQuery">Destination</label>
      <div class="place-search-row">
        <input id="destQuery" class="place-query" type="search" enterkeyhint="search" autocomplete="off" spellcheck="false"
          placeholder="e.g. Bari port, Ancona" />
        <button type="submit" id="destSearchBtn" class="place-search-btn">Search</button>
      </div>
    </form>
    <p id="destPicked" class="place-picked"></p>
    <div id="destResults" class="place-results" role="listbox" aria-label="Destination matches"></div>
    <div class="field-row">
      <label for="corridorKm">Corridor width (km)</label>
      <input id="corridorKm" type="number" inputmode="decimal" min="1" max="25" step="1" value="5" />
    </div>
    <div class="field-row">
      <label for="planFullTrip">Plan full trip</label>
      <input id="planFullTrip" type="checkbox" />
    </div>
    <div class="field-row" style="border-top:.5px solid var(--separator)">
      <button type="button" id="routeAlongBtn" class="pick" style="width:100%;margin:8px var(--row-pad-x) 12px;border-radius:12px;padding:12px;background:var(--tint);color:#fff;font:600 16px/1.2 var(--font);border:0;cursor:pointer">
        CNG along route
      </button>
    </div>
    <p class="footer-note">Start + destination: tap Search or press Enter (iPhone keyboard Search) — no live autosuggest. Plan full trip chains CNG stops ~one tank apart. Uses Google Places if enabled; otherwise Photon/OpenStreetMap. Prices from Petroly, TankerKönig, Spritpreisrechner, Prezzi Benzina, TankyTank, Rifuel (official feeds).</p>
  </div>
  <p id="status"></p>
  <p class="meta" id="logoutRow" style="display:none"><a href="/logout">Log Out</a></p>

  <div id="mapCard">
    <div id="mapWrap">
      <div id="map" role="img" aria-label="Map of reachable CNG stations"></div>
      <div id="searchHereBar">
        <button type="button" id="searchHereBtn">Search Here</button>
      </div>
    </div>
    <div id="mapMeta">
      <span id="mapEngine">Map</span>
      <a id="openAllMaps" href="#" target="_blank" rel="noopener">Open in Maps</a>
    </div>
  </div>

  <div class="section-label" id="resultsLabel" style="display:none">Stations</div>
  <div id="nextHop" class="next-hop" style="display:none" aria-live="polite"></div>
  <div id="results" class="list"></div>

  <div class="scroll-edge" aria-hidden="true"></div>
  <div class="toolbar" id="actionDock" role="toolbar" aria-label="Location">
    <div class="toolbar-fx" aria-hidden="true"></div>
    <div class="toolbar-tint" aria-hidden="true"></div>
    <div class="toolbar-shine" aria-hidden="true"></div>
    <div class="toolbar-inner">
      <button class="primary" id="locBtn" type="button">Use Location</button>
      <button class="ghost" id="manualBtn" type="button">Enter Coords</button>
    </div>
  </div>

<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js" integrity="sha256-20nQCchB9co0qIjJZRGuk2/Z9VM+kNiyxNV1lvTlZBo=" crossorigin=""></script>
<script>
/*__GMAPS_INJECT__*/
const META = __META__;
const STATIONS = __STATIONS__;
const KEY_STORAGE = "cngPlanner.gmapsKey";
const RANGE_STORAGE = "cngPlanner.range";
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
/** Origin → stop → destination (Google Maps add-stop style). */
function addStopMapsUrl(origin, stop, dest) {
  var parts = [
    origin.lat + "," + origin.lon,
    stop.lat + "," + stop.lon,
    dest.lat + "," + dest.lon
  ];
  return "https://www.google.com/maps/dir/" + parts.map(encodeURIComponent).join("/");
}
/** Origin → itinerary stops → destination (cap waypoints for Maps URL length). */
function itineraryMapsUrl(origin, stops, dest) {
  var parts = [origin.lat + "," + origin.lon];
  (stops || []).forEach(function (r) {
    if (r && r.s) parts.push(r.s.lat + "," + r.s.lon);
  });
  if (dest) parts.push(dest.lat + "," + dest.lon);
  return "https://www.google.com/maps/dir/" + parts.slice(0, 10).map(encodeURIComponent).join("/");
}
function usable(km, reservePct) {
  return Math.max(0, km * (1 - reservePct / 100));
}
/** Full CNG tank after a refill (defaults), not current remaining. */
function tankFullKm() {
  var full = (META.defaults && META.defaults.cngKmFull) || 400;
  var cur = +document.getElementById("cngKm").value;
  if (isFinite(cur) && cur > full) return cur;
  return full;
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
/**
 * Score bump when “Prefer no toll exit” is on.
 * Must be large vs tank-range scoring (~1e9 / abs(left)*1000) or exit+re-enter
 * stations still win purely on mileage.
 */
function tollPreferScore(s, preferHighway) {
  if (!preferHighway || !s) return 0;
  if (s.tollAccess === "on_network") return 2500000;
  if (s.tollAccess === "no_toll") return 1000000;
  if (s.tollAccess === "exit_reenter") return -2500000;
  return 0;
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

/* ---------- Price deals: cheaper exit / petrol bridge to cheaper CNG ---------- */
var PRICE_SAVE_EUR_MIN = 4;   // net € saved to call it significant
var PRICE_SAVE_PCT_MIN = 0.10; // or ≥10% cheaper fill
var PRICE_FALLBACK_PETROL_EUR_L = 1.85;
var pricedStationsCache = null;

function parsePriceNum(str) {
  if (str == null || str === "") return null;
  var m = String(str).replace(",", ".").match(/(\d+(?:\.\d+)?)\s*€/);
  if (!m) return null;
  var n = +m[1];
  // Reject MIMIT-style sentinels / typos (e.g. 0.100, 4.999 €/kg)
  if (!isFinite(n) || n < 1.25 || n > 3.40) return null;
  return n;
}

function cngKgFull() {
  if (META && META.cngKg != null && +META.cngKg > 0) return +META.cngKg;
  var per100 = (META.defaults && META.defaults.cngPer100) || 4.7;
  var km = (META.defaults && META.defaults.cngKmFull) || 400;
  return per100 * km / 100;
}

function petrolLitersPerKm() {
  var per100 = (META.defaults && META.defaults.petrolPer100) || 6.0;
  return per100 / 100;
}

function fillCostEur(s) {
  var p = parsePriceNum(s && s.price);
  if (p == null) return null;
  return p * cngKgFull();
}

function petrolEuroPerLiter(s) {
  var p = parsePriceNum(s && s.petrolPrice);
  return p != null ? p : PRICE_FALLBACK_PETROL_EUR_L;
}

function pricedStations() {
  if (pricedStationsCache) return pricedStationsCache;
  pricedStationsCache = [];
  for (var i = 0; i < STATIONS.length; i++) {
    if (parsePriceNum(STATIONS[i].price) != null) pricedStationsCache.push(STATIONS[i]);
  }
  return pricedStationsCache;
}

function isSignificantSave(saveFill, fillHere, net) {
  if (!(net > 0) || !(saveFill > 0) || !(fillHere > 0)) return false;
  if (net >= PRICE_SAVE_EUR_MIN) return true;
  if (saveFill / fillHere >= PRICE_SAVE_PCT_MIN && net >= 2) return true;
  return false;
}

/**
 * Suggest a significantly cheaper CNG fill than `row.s`, either by exiting
 * (still on CNG) or by burning petrol after CNG usable range hits reserve.
 * @returns {null|{kind, alt, saveFill, net, pct, petrolNeeded, d, text}}
 */
function priceDealForStop(from, row, opts) {
  opts = opts || {};
  if (!from || !row || !row.s) return null;
  var here = row.s;
  var fillHere = fillCostEur(here);
  var priceHere = parsePriceNum(here.price);
  if (fillHere == null || priceHere == null) return null;

  var reserve = opts.reservePct != null ? +opts.reservePct : (+document.getElementById("reserve").value || 0);
  var tankKm = opts.tankKm != null ? +opts.tankKm : (+document.getElementById("cngKm").value || tankFullKm());
  var petrolKm = opts.petrolKm != null ? +opts.petrolKm : (+document.getElementById("petrolKm").value || 0);
  if (!(tankKm > 0)) return null;

  var cngU = usable(tankKm, reserve);
  var petU = usable(petrolKm, reserve);
  if (cngU + petU < 1) return null;

  var speed = opts.speed != null ? +opts.speed : (+document.getElementById("avgSpeed").value || 85);
  var leaveAt = opts.leaveAt instanceof Date
    ? opts.leaveAt
    : (row.leaveAt instanceof Date ? row.leaveAt : new Date());
  var corridorKm = opts.corridorKm != null
    ? +opts.corridorKm
    : (+document.getElementById("corridorKm").value || CORRIDOR_DEFAULT_KM);
  if (!(corridorKm > 0)) corridorKm = CORRIDOR_DEFAULT_KM;
  var fromAlong = opts.fromAlong != null ? +opts.fromAlong
    : (typeof row.legFromAlong === "number" ? row.legFromAlong : null);
  var hereAlong = typeof row.alongKm === "number" ? row.alongKm : null;
  var routeCum = (lastRoute && lastRoute.path) ? buildPathCumKm(lastRoute.path) : null;
  // How far along-route an alt may sit from this stop (still a substitute, not a leap abroad)
  var alongSlack = Math.max(35, Math.min(cngU * 0.35, 90));

  var selfKey = stationKey(here);
  var best = null;

  var list = pricedStations();
  for (var i = 0; i < list.length; i++) {
    var alt = list[i];
    if (stationKey(alt) === selfKey) continue;
    var priceAlt = parsePriceNum(alt.price);
    var fillAlt = fillCostEur(alt);
    if (priceAlt == null || fillAlt == null) continue;
    if (!(priceAlt < priceHere * (1 - PRICE_SAVE_PCT_MIN * 0.5))) continue; // at least ~5% cheaper/kg

    var d = havKm(from, alt);
    if (!(d > 1)) continue;

    var altOff = null;
    var altAlong = null;
    if (routeCum) {
      var proj = projectOnRoute(lastRoute.path, routeCum, alt);
      // Corridor width = max km off the planned road — hard limit for deals
      if (proj.offKm > corridorKm) continue;
      altOff = proj.offKm;
      altAlong = proj.alongKm;
      if (fromAlong != null && !(altAlong > fromAlong + 1)) continue;
      if (hereAlong != null) {
        if (altAlong > hereAlong + alongSlack) continue;
        if (altAlong < hereAlong - alongSlack) continue;
      }
    } else {
      // No route: only suggest stations near this stop (corridor width as radius)
      if (havKm(here, alt) > corridorKm) continue;
    }

    // Don't suggest a deal that would be closed when you arrive
    var etaAlt = new Date(leaveAt.getTime() + driveMinutes(d, speed) * 60000);
    var openAlt = stationOpenAt(alt, etaAlt);
    if (openAlt && openAlt.open === false) continue;

    var fuel = "cng";
    var petrolNeeded = 0;
    if (d > cngU + 0.5) {
      if (d > cngU + petU + 0.5) continue;
      fuel = "petrol-bridge";
      petrolNeeded = d - cngU;
    }

    var saveFill = fillHere - fillAlt;
    if (!(saveFill > 0)) continue;
    var petrolCost = 0;
    if (fuel === "petrol-bridge") {
      petrolCost = petrolNeeded * petrolLitersPerKm() * petrolEuroPerLiter(alt);
    }
    var net = saveFill - petrolCost;
    if (!isSignificantSave(saveFill, fillHere, net)) continue;

    var offPenalty = altOff != null ? altOff * 8 : 0;
    if (hereAlong != null && altAlong != null) {
      offPenalty += Math.abs(altAlong - hereAlong) * 0.05;
    }

    var kind;
    if (fuel === "petrol-bridge") kind = "petrol_bridge";
    else if (noTollExit(here) && !noTollExit(alt)) kind = "cheaper_exit";
    else kind = "cheaper_cng";

    var score = net * 100 - (fuel === "petrol-bridge" ? 40 : 0) - d * 0.15 - offPenalty;
    // Prefer network/no_toll alts when user prefers no exit — but still allow exit deals
    var prefer = document.getElementById("mode") && document.getElementById("mode").value === "highway";
    if (prefer && noTollExit(alt)) score += 15;
    if (prefer && kind === "cheaper_exit") score -= 8;

    if (!best || score > best.score) {
      best = {
        kind: kind,
        alt: alt,
        d: d,
        fuel: fuel,
        petrolNeeded: petrolNeeded,
        saveFill: saveFill,
        petrolCost: petrolCost,
        net: net,
        pct: saveFill / fillHere,
        priceHere: priceHere,
        priceAlt: priceAlt,
        score: score
      };
    }
  }

  if (!best) return null;
  best.text = formatPriceDeal(best, here);
  return best;
}

function formatPriceDeal(deal, here) {
  var alt = deal.alt;
  var brand = stationBrand(alt);
  var name;
  if (brand && alt.street) name = brand + " · " + alt.street;
  else if (brand && alt.name) name = brand + " · " + alt.name;
  else name = (alt.name || "") + (alt.street ? " · " + alt.street : "");
  var save = "Save ~€" + Math.round(deal.net);
  var prices = "€" + deal.priceAlt.toFixed(2) + "/kg vs €" + deal.priceHere.toFixed(2) + "/kg here";
  if (deal.kind === "petrol_bridge") {
    return save + " net: run ~" + Math.ceil(deal.petrolNeeded) +
      " km on petrol after CNG reserve to fill at " + name + " (" + prices +
      "). Petrol bridge ~€" + deal.petrolCost.toFixed(1) + ".";
  }
  if (deal.kind === "cheaper_exit") {
    return save + ": exit for " + name + " (" + prices + ", " + deal.d.toFixed(0) +
      " km, still on CNG). Toll exit/re-enter may add a casello ticket.";
  }
  return save + ": fill at " + name + " instead (" + prices + ", " + deal.d.toFixed(0) + " km on CNG).";
}

function dealOriginForRow(r, idx, list) {
  if (list && idx > 0 && list[idx - 1] && list[idx - 1].s) return list[idx - 1].s;
  // Nearby / radius results: always from current position
  if (r && r.alongKm == null && lastPos) return lastPos;
  if (lastRoute && lastRoute.origin) return lastRoute.origin;
  return lastPos;
}

function dealOptsForRow(r, idx, list) {
  var opts = {};
  if (typeof r.legFromAlong === "number") opts.fromAlong = r.legFromAlong;
  if (r.leaveAt instanceof Date) opts.leaveAt = r.leaveAt;
  if (idx > 0) {
    // After a prior refill the car leaves with a full CNG tank
    opts.tankKm = tankFullKm();
    var prev = list && list[idx - 1];
    if (prev && typeof prev.petrolLeftAfter === "number") opts.petrolKm = prev.petrolLeftAfter;
    if (opts.fromAlong == null && prev && typeof prev.alongKm === "number") {
      opts.fromAlong = prev.alongKm;
    }
    if (!(opts.leaveAt instanceof Date) && prev && prev.eta instanceof Date) {
      opts.leaveAt = new Date(prev.eta.getTime() + REFILL_MIN * 60000);
    }
  } else if (opts.fromAlong == null) {
    opts.fromAlong = 0;
  }
  return opts;
}

function altUsedOnOtherStop(stopIdx, altKey) {
  if (!lastItinerary || !lastItinerary.stops || !altKey) return false;
  for (var i = 0; i < lastItinerary.stops.length; i++) {
    if (i === stopIdx) continue;
    if (stationKey(lastItinerary.stops[i].s) === altKey) return true;
  }
  return false;
}

function priceDealHtml(deal, stopIdx) {
  if (!deal || !deal.text) return "";
  var actions = "";
  if (
    lastItinerary && lastItinerary.stops &&
    stopIdx != null && stopIdx >= 0 && stopIdx < lastItinerary.stops.length &&
    deal.alt
  ) {
    var altKey = stationKey(deal.alt);
    var curKey = stationKey(lastItinerary.stops[stopIdx].s);
    if (altKey !== curKey && !altUsedOnOtherStop(stopIdx, altKey)) {
      actions =
        '<div class="deal-actions">' +
          '<button type="button" class="use-alt" data-stop-idx="' + stopIdx +
          '" data-alt-key="' + esc(altKey) +
          '" onclick="return window.cngUseCheaperStop(event,this)">Use cheaper stop</button>' +
        "</div>";
    }
  }
  return (
    '<div class="advice deal">' +
      '<p class="deal-text">' + esc(deal.text) + "</p>" +
      actions +
    "</div>"
  );
}

function findStationByKey(key) {
  if (!key) return null;
  for (var i = 0; i < STATIONS.length; i++) {
    if (stationKey(STATIONS[i]) === key) return STATIONS[i];
  }
  // Tolerant parse of "lat,lon" if fixed-precision key drifted
  var parts = String(key).split(",");
  if (parts.length === 2) {
    var lat = parseFloat(parts[0]);
    var lon = parseFloat(parts[1]);
    if (isFinite(lat) && isFinite(lon)) {
      var best = null;
      var bestD = 1e9;
      for (var j = 0; j < STATIONS.length; j++) {
        var d = Math.abs(STATIONS[j].lat - lat) + Math.abs(STATIONS[j].lon - lon);
        if (d < bestD) {
          bestD = d;
          best = STATIONS[j];
        }
      }
      if (best && bestD < 0.0002) return best;
    }
  }
  return null;
}

function ensureItineraryAutoSnapshot(plan) {
  if (!plan || !plan.stops) return;
  if (!plan.autoKeys || plan.autoKeys.length !== plan.stops.length) {
    plan.autoKeys = plan.stops.map(function (r) { return stationKey(r.s); });
  }
  if (!plan.overrides) plan.overrides = {};
}

function itineraryLegContext(plan, stopIdx) {
  var speed = +document.getElementById("avgSpeed").value || 110;
  var reserve = +document.getElementById("reserve").value || 0;
  var prefer = document.getElementById("mode") && document.getElementById("mode").value === "highway";
  var fromAlong = 0;
  var tank = +document.getElementById("cngKm").value || tankFullKm();
  var petrolLeft = +document.getElementById("petrolKm").value || 0;
  var leaveAt = new Date();
  var fromPos = lastRoute && lastRoute.origin ? lastRoute.origin : lastPos;
  if (stopIdx > 0 && plan.stops[stopIdx - 1]) {
    var prev = plan.stops[stopIdx - 1];
    fromAlong = prev.alongKm;
    fromPos = prev.s || fromPos;
    tank = tankFullKm();
    petrolLeft = typeof prev.petrolLeftAfter === "number" ? prev.petrolLeftAfter : petrolLeft;
    leaveAt = prev.eta instanceof Date
      ? new Date(prev.eta.getTime() + REFILL_MIN * 60000)
      : leaveAt;
  }
  return {
    speed: speed,
    reserve: reserve,
    prefer: prefer,
    fromAlong: fromAlong,
    fromPos: fromPos,
    tank: tank,
    petrolLeft: petrolLeft,
    leaveAt: leaveAt
  };
}

/**
 * Build a hop for an explicit user pick (Use cheaper stop).
 * Must stay within Corridor width (km) of the route, same as deal suggestions.
 */
function buildUserPickStopRow(station, ctx) {
  if (!lastRoute || !lastRoute.path || !station) return { error: "unreachable" };
  var fromPos = ctx.fromPos || lastRoute.origin || lastPos;
  if (!fromPos) return { error: "unreachable" };

  var air = havKm(fromPos, station);
  var cngU = usable(ctx.tank, ctx.reserve);
  var petU = usable(ctx.petrolLeft, ctx.reserve);
  if (!(air > 1)) return { error: "not_ahead" };
  if (air > cngU + petU + 1) return { error: "unreachable" };

  var cum = buildPathCumKm(lastRoute.path);
  var proj = projectOnRoute(lastRoute.path, cum, station);
  var corridorKm = +document.getElementById("corridorKm").value || CORRIDOR_DEFAULT_KM;
  if (proj.offKm > corridorKm) return { error: "too_far_off_route" };
  var routeKm = lastRoute.distanceKm || 0;
  var alongKm = proj.alongKm;
  // Keep stop ordered after the previous one on the route timeline
  if (!(alongKm > ctx.fromAlong + 1)) {
    alongKm = ctx.fromAlong + Math.max(air, 2);
  }
  if (routeKm > 0) {
    alongKm = Math.min(alongKm, Math.max(ctx.fromAlong + 2, routeKm - 2.5));
  }
  if (!(alongKm > ctx.fromAlong + 1)) return { error: "not_ahead" };
  if (routeKm > 0 && alongKm >= routeKm - 2) return { error: "past_destination" };

  var fuel = air <= cngU + 0.5 ? "cng" : "petrol-bridge";
  var petrolNeeded = fuel === "petrol-bridge" ? Math.max(0, air - cngU) : 0;
  var cngReserveKm = ctx.tank * (ctx.reserve / 100);
  var petrolReserveKm = ctx.petrolLeft * (ctx.reserve / 100);
  var hop = {
    s: station,
    d: Math.max(air, alongKm - ctx.fromAlong),
    alongKm: alongKm,
    offKm: proj.offKm,
    fuel: fuel,
    petrolNeeded: petrolNeeded,
    petrolLeftAfter: Math.max(0, ctx.petrolLeft - petrolNeeded),
    cngLeft: fuel === "cng" ? Math.max(0, ctx.tank - air) : cngReserveKm,
    cngUsedFrac: cngU > 0 ? Math.min(1, (fuel === "cng" ? air : cngU) / cngU) : 0,
    cngUsable: cngU,
    petrolUsable: petU,
    totalUsable: cngU + petU,
    cngReserveKm: cngReserveKm,
    petrolReserveKm: petrolReserveKm,
    hwy: station.highwayScore >= 50,
    noExit: noTollExit(station),
    score: 0,
    userPick: true
  };
  var eta = new Date(ctx.leaveAt.getTime() + driveMinutes(hop.d, ctx.speed) * 60000);
  hop.eta = eta;
  hop.openAt = stationOpenAt(hop.s, eta);
  hop.legFromAlong = ctx.fromAlong;
  hop.leaveAt = ctx.leaveAt;
  hop.airKm = lastRoute.origin ? havKm(lastRoute.origin, hop.s) : air;
  return { hop: hop };
}

function buildForcedStopRow(station, ctx, opts) {
  opts = opts || {};
  if (opts.userPick) return buildUserPickStopRow(station, ctx);

  if (!lastRoute || !lastRoute.path || !station) return null;
  var cum = buildPathCumKm(lastRoute.path);
  var proj = projectOnRoute(lastRoute.path, cum, station);
  var corridorKm = +document.getElementById("corridorKm").value || CORRIDOR_DEFAULT_KM;
  if (proj.offKm > Math.max(corridorKm, 12)) return { error: "too_far_off_route" };
  if (!(proj.alongKm > ctx.fromAlong + 5)) return { error: "not_ahead" };
  if (lastRoute.distanceKm > 0 && proj.alongKm >= lastRoute.distanceKm - 2) {
    return { error: "past_destination" };
  }
  var cand = {
    s: station,
    alongKm: proj.alongKm,
    offKm: proj.offKm,
    hwy: station.highwayScore >= 50,
    noExit: noTollExit(station)
  };
  var hop = scoreCorridorHop(
    cand, ctx.fromAlong, ctx.tank, ctx.petrolLeft, ctx.reserve, ctx.prefer
  );
  if (!hop && ctx.fromPos) {
    var air = havKm(ctx.fromPos, station);
    var cngU = usable(ctx.tank, ctx.reserve);
    var petU = usable(ctx.petrolLeft, ctx.reserve);
    if (air > 1 && air <= cngU + petU + 0.5) {
      var fuel = air <= cngU + 0.5 ? "cng" : "petrol-bridge";
      var petrolNeeded = fuel === "petrol-bridge" ? Math.max(0, air - cngU) : 0;
      hop = {
        s: station,
        d: Math.max(air, proj.alongKm - ctx.fromAlong),
        alongKm: proj.alongKm,
        offKm: proj.offKm,
        fuel: fuel,
        petrolNeeded: petrolNeeded,
        petrolLeftAfter: Math.max(0, ctx.petrolLeft - petrolNeeded),
        cngLeft: fuel === "cng" ? Math.max(0, ctx.tank - air) : ctx.tank * (ctx.reserve / 100),
        cngUsedFrac: cngU > 0 ? Math.min(1, (fuel === "cng" ? air : cngU) / cngU) : 0,
        cngUsable: cngU,
        petrolUsable: petU,
        totalUsable: cngU + petU,
        cngReserveKm: ctx.tank * (ctx.reserve / 100),
        petrolReserveKm: ctx.petrolLeft * (ctx.reserve / 100),
        hwy: cand.hwy,
        noExit: cand.noExit,
        score: 0
      };
    }
  }
  if (!hop) return { error: "unreachable" };
  var eta = new Date(ctx.leaveAt.getTime() + driveMinutes(hop.d, ctx.speed) * 60000);
  hop.eta = eta;
  hop.openAt = stationOpenAt(hop.s, eta);
  hop.legFromAlong = ctx.fromAlong;
  hop.leaveAt = ctx.leaveAt;
  hop.airKm = lastRoute.origin ? havKm(lastRoute.origin, hop.s) : hop.d;
  return { hop: hop };
}

function recomputeItineraryTail(plan, fromIdx) {
  /** Keep stations from fromIdx onward when reachable; otherwise replan the rest. */
  if (!plan || !lastRoute) return { ok: false, reason: "no_route" };
  var speed = +document.getElementById("avgSpeed").value || 110;
  var reserve = +document.getElementById("reserve").value || 0;
  var prefer = document.getElementById("mode") && document.getElementById("mode").value === "highway";
  var requireOpen = document.getElementById("openOnly") && document.getElementById("openOnly").value === "1";
  var corridorKm = +document.getElementById("corridorKm").value || CORRIDOR_DEFAULT_KM;
  var fullTank = tankFullKm();

  var along = 0;
  var tank = +document.getElementById("cngKm").value || fullTank;
  var petrolLeft = +document.getElementById("petrolKm").value || 0;
  var leaveAt = new Date();
  if (fromIdx > 0 && plan.stops[fromIdx - 1]) {
    var prev = plan.stops[fromIdx - 1];
    along = prev.alongKm;
    tank = fullTank;
    petrolLeft = typeof prev.petrolLeftAfter === "number" ? prev.petrolLeftAfter : petrolLeft;
    leaveAt = prev.eta instanceof Date
      ? new Date(prev.eta.getTime() + REFILL_MIN * 60000)
      : leaveAt;
  }

  var kept = plan.stops.slice(0, fromIdx);
  var used = {};
  kept.forEach(function (r) { used[stationKey(r.s)] = true; });

  // Try to keep remaining chosen stops (including later overrides) in order
  for (var j = fromIdx; j < plan.stops.length; j++) {
    var wantKey = (plan.overrides && plan.overrides[j]) || stationKey(plan.stops[j].s);
    // After an override at fromIdx-1, autoKeys for later indices still refer to original plan
    if (plan.overrides && plan.overrides[j]) wantKey = plan.overrides[j];
    var st = findStationByKey(wantKey) || plan.stops[j].s;
    var fromPos = lastRoute.origin;
    if (kept.length && kept[kept.length - 1] && kept[kept.length - 1].s) {
      fromPos = kept[kept.length - 1].s;
    }
    var ctx = {
      speed: speed,
      reserve: reserve,
      prefer: prefer,
      fromAlong: along,
      fromPos: fromPos,
      tank: tank,
      petrolLeft: petrolLeft,
      leaveAt: leaveAt
    };
    var built = buildForcedStopRow(st, ctx);
    if (!built || !built.hop) {
      // Cannot keep this stop — replan greedy tail from here
      var replanned = planFullItineraryFromAlong(
        lastRoute.origin,
        lastRoute.dest,
        lastRoute.path,
        lastRoute.distanceKm,
        corridorKm,
        along,
        leaveAt,
        tank,
        petrolLeft,
        reserve,
        prefer,
        speed,
        requireOpen,
        used
      );
      kept = kept.concat(replanned.stops);
      if (plan.overrides) {
        Object.keys(plan.overrides).forEach(function (k) {
          if (+k >= j) delete plan.overrides[k];
        });
      }
      plan.stops = kept;
      plan.destReachable = replanned.destReachable;
      plan.destEta = replanned.destEta;
      plan.stuck = replanned.stuck;
      plan.finalAlong = replanned.finalAlong;
      plan.routeKm = lastRoute.distanceKm;
      plan.tankFull = fullTank;
      plan.tailReplannedFrom = j;
      // Keep autoKeys for stops before the break (so Custom can still revert);
      // new greedy tail becomes the auto baseline from j onward.
      plan.autoKeys = (plan.autoKeys || []).slice(0, j).concat(
        replanned.stops.map(function (r) { return stationKey(r.s); })
      );
      return { ok: true, replannedFrom: j };
    }
    var hop = built.hop;
    if (requireOpen && hop.openAt && hop.openAt.open === false) {
      var replannedClosed = planFullItineraryFromAlong(
        lastRoute.origin, lastRoute.dest, lastRoute.path, lastRoute.distanceKm, corridorKm,
        along, leaveAt, tank, petrolLeft, reserve, prefer, speed, requireOpen, used
      );
      kept = kept.concat(replannedClosed.stops);
      if (plan.overrides) {
        Object.keys(plan.overrides).forEach(function (k) {
          if (+k >= j) delete plan.overrides[k];
        });
      }
      plan.stops = kept;
      plan.destReachable = replannedClosed.destReachable;
      plan.destEta = replannedClosed.destEta;
      plan.stuck = replannedClosed.stuck;
      plan.finalAlong = replannedClosed.finalAlong;
      plan.routeKm = lastRoute.distanceKm;
      plan.tankFull = fullTank;
      plan.tailReplannedFrom = j;
      plan.autoKeys = (plan.autoKeys || []).slice(0, j).concat(
        replannedClosed.stops.map(function (r) { return stationKey(r.s); })
      );
      return { ok: true, replannedFrom: j };
    }
    used[stationKey(hop.s)] = true;
    kept.push(hop);
    along = hop.alongKm;
    petrolLeft = hop.petrolLeftAfter;
    tank = fullTank;
    leaveAt = new Date(hop.eta.getTime() + REFILL_MIN * 60000);
  }

  var rem = Math.max(0, lastRoute.distanceKm - along);
  var destReachable = rem <= usable(tank, reserve) + usable(petrolLeft, reserve) + 5;
  plan.stops = kept;
  plan.destReachable = destReachable;
  plan.destEta = destReachable
    ? new Date(leaveAt.getTime() + driveMinutes(rem, speed) * 60000)
    : null;
  plan.stuck = destReachable ? null : {
    alongKm: along,
    remainingKm: rem,
    cngUsable: usable(tank, reserve),
    petrolUsable: usable(petrolLeft, reserve)
  };
  plan.finalAlong = along;
  plan.routeKm = lastRoute.distanceKm;
  plan.tankFull = fullTank;
  plan.tailReplannedFrom = null;
  return { ok: true, replannedFrom: null };
}

function planFullItineraryFromAlong(
  origin, dest, path, routeKm, corridorKm,
  startAlong, startLeaveAt, cngKm, petrolKm, reservePct, preferHighway, speed, requireOpen, usedIn
) {
  var corridor = corridorStationsSorted(path, routeKm, corridorKm);
  var stops = [];
  var along = startAlong;
  var leaveAt = startLeaveAt instanceof Date ? new Date(startLeaveAt.getTime()) : new Date();
  var tank = Math.max(0, +cngKm || 0);
  var petrolLeft = Math.max(0, +petrolKm || 0);
  var fullTank = tankFullKm();
  var used = {};
  if (usedIn) {
    Object.keys(usedIn).forEach(function (k) { used[k] = true; });
  }
  var maxStops = 24;
  var stuck = null;

  function canReachDest(fromAlong, tankNow, petrolNow) {
    var rem = Math.max(0, routeKm - fromAlong);
    return rem <= usable(tankNow, reservePct) + usable(petrolNow, reservePct) + 5;
  }

  while (stops.length < maxStops) {
    if (canReachDest(along, tank, petrolLeft)) break;
    var pool = [];
    for (var i = 0; i < corridor.length; i++) {
      var c = corridor[i];
      var key = stationKey(c.s);
      if (used[key]) continue;
      if (c.alongKm <= along + 5) continue;
      if (routeKm > 0 && c.alongKm >= routeKm - 2) continue;
      var hop = scoreCorridorHop(c, along, tank, petrolLeft, reservePct, preferHighway);
      if (!hop) continue;
      pool.push(hop);
    }
    if (!pool.length) {
      stuck = {
        alongKm: along,
        remainingKm: Math.max(0, routeKm - along),
        cngUsable: usable(tank, reservePct),
        petrolUsable: usable(petrolLeft, reservePct)
      };
      break;
    }
    pool.sort(function (a, b) { return b.score - a.score || a.offKm - b.offKm; });
    var bestCng = null;
    for (var j = 0; j < pool.length; j++) {
      if (pool[j].fuel === "cng") { bestCng = pool[j]; break; }
    }
    var usesMostTank = !!(bestCng && bestCng.cngUsedFrac >= 0.75);
    var ranked;
    if (usesMostTank) {
      ranked = pool.filter(function (p) { return p.fuel === "cng"; });
      ranked.sort(function (a, b) { return b.score - a.score || a.offKm - b.offKm; });
    } else {
      var stretch = pool.filter(function (p) {
        return p.fuel === "petrol-bridge" && (!bestCng || p.d >= bestCng.d + 25);
      });
      ranked = (stretch.length ? stretch : pool.slice()).concat(
        stretch.length ? pool.filter(function (p) { return p.fuel === "cng"; }) : []
      );
      ranked.sort(function (a, b) { return b.score - a.score || a.offKm - b.offKm; });
    }
    var picked = null;
    var closedFallback = null;
    function tryPickFrom(list, onlyNoExit) {
      for (var k = 0; k < list.length; k++) {
        var cand = list[k];
        if (onlyNoExit && !cand.noExit) continue;
        var eta = new Date(leaveAt.getTime() + driveMinutes(cand.d, speed) * 60000);
        var openSt = stationOpenAt(cand.s, eta);
        cand.eta = eta;
        cand.openAt = openSt;
        if (openSt.open === false) {
          if (!closedFallback) closedFallback = cand;
          continue;
        }
        return cand;
      }
      return null;
    }
    if (preferHighway) picked = tryPickFrom(ranked, true);
    if (!picked) picked = tryPickFrom(ranked, false);
    if (!picked && !requireOpen) picked = closedFallback;
    if (!picked) {
      stuck = {
        alongKm: along,
        remainingKm: Math.max(0, routeKm - along),
        cngUsable: usable(tank, reservePct),
        petrolUsable: usable(petrolLeft, reservePct),
        reason: requireOpen ? "no_open_station" : "no_candidate"
      };
      break;
    }
    used[stationKey(picked.s)] = true;
    picked.legFromAlong = along;
    picked.leaveAt = leaveAt;
    picked.airKm = havKm(origin, picked.s);
    stops.push(picked);
    along = picked.alongKm;
    petrolLeft = picked.petrolLeftAfter;
    tank = fullTank;
    leaveAt = new Date(picked.eta.getTime() + REFILL_MIN * 60000);
  }

  var destReachable = canReachDest(along, tank, petrolLeft);
  var destEta = null;
  if (destReachable) {
    destEta = new Date(leaveAt.getTime() + driveMinutes(Math.max(0, routeKm - along), speed) * 60000);
  }
  return {
    stops: stops,
    corridorCount: corridor.length,
    destReachable: destReachable,
    destEta: destEta,
    stuck: stuck,
    finalAlong: along,
    routeKm: routeKm,
    tankFull: fullTank
  };
}

function refreshItineraryUi(msg) {
  if (!lastItinerary) return;
  lastList = lastItinerary.stops;
  showNextHop(buildFullItineraryHtml(lastItinerary, lastRoute && lastRoute.dest));
  render(lastList);
  if (lastPos) {
    try {
      renderMap(lastPos, lastList);
    } catch (err) {
      console.warn("renderMap after itinerary update", err);
    }
  }
  if (msg) setStatus(msg);
}

function overrideFeedback(msg, ok) {
  setStatus(msg);
  var hop = document.getElementById("nextHop");
  if (!hop) return;
  var el = hop.querySelector(".override-msg");
  if (!el) {
    el = document.createElement("p");
    el.className = "override-msg";
    hop.insertBefore(el, hop.firstChild);
  }
  el.textContent = msg;
  el.style.cssText = ok
    ? "margin:0 0 10px;font:600 14px/1.3 var(--font);color:var(--sys-green)"
    : "margin:0 0 10px;font:600 14px/1.3 var(--font);color:var(--sys-red,#FF3B30)";
}

function applyItineraryStopOverride(stopIdx, altKey) {
  try {
    if (!lastItinerary || !lastRoute || !lastItinerary.stops) {
      overrideFeedback("Plan a full trip first (enable Plan full trip, then route).", false);
      return false;
    }
    stopIdx = +stopIdx;
    if (!(stopIdx >= 0) || stopIdx >= lastItinerary.stops.length) {
      overrideFeedback("That stop is no longer on the trip plan.", false);
      return false;
    }
    var alt = findStationByKey(altKey);
    if (!alt) {
      overrideFeedback("Could not find that alternative station in the dataset.", false);
      return false;
    }
    ensureItineraryAutoSnapshot(lastItinerary);
    if (stationKey(lastItinerary.stops[stopIdx].s) === stationKey(alt)) {
      overrideFeedback("That station is already stop " + (stopIdx + 1) + ".", false);
      return false;
    }
    if (altUsedOnOtherStop(stopIdx, stationKey(alt))) {
      for (var i = 0; i < lastItinerary.stops.length; i++) {
        if (i !== stopIdx && stationKey(lastItinerary.stops[i].s) === stationKey(alt)) {
          overrideFeedback("That station is already stop " + (i + 1) + ".", false);
          return false;
        }
      }
    }
    var ctx = itineraryLegContext(lastItinerary, stopIdx);
    var built = buildForcedStopRow(alt, ctx, { userPick: true });
    if (!built || !built.hop) {
      var why = (built && built.error) || "unreachable";
      var hint = {
        too_far_off_route: "too far off the corridor",
        not_ahead: "not ahead of the previous stop on the route",
        past_destination: "at/past the destination",
        unreachable: "not reachable with current CNG/petrol from the previous stop"
      }[why] || why;
      overrideFeedback("Cannot use that stop: " + hint + ".", false);
      return false;
    }
    lastItinerary.stops[stopIdx] = built.hop;
    lastItinerary.overrides[stopIdx] = stationKey(alt);
    var result = recomputeItineraryTail(lastItinerary, stopIdx + 1);
    var msg = "Stop " + (stopIdx + 1) + " set to " + (alt.name || "alternative");
    if (result && result.replannedFrom != null) {
      msg += " · later stops re-planned from stop " + (result.replannedFrom + 1);
    }
    if (!lastItinerary.destReachable) msg += " · warning: destination may not be reachable";
    refreshItineraryUi(msg);
    overrideFeedback(msg, true);
    return true;
  } catch (err) {
    console.error("applyItineraryStopOverride", err);
    overrideFeedback("Could not apply cheaper stop: " + ((err && err.message) || err), false);
    return false;
  }
}

function revertItineraryStop(stopIdx) {
  try {
    if (!lastItinerary || !lastItinerary.stops) return false;
    stopIdx = +stopIdx;
    ensureItineraryAutoSnapshot(lastItinerary);
    if (!(stopIdx >= 0) || stopIdx >= lastItinerary.autoKeys.length) {
      overrideFeedback("Nothing to revert for that stop.", false);
      return false;
    }
    if (!lastItinerary.overrides || !lastItinerary.overrides[stopIdx]) {
      overrideFeedback("Stop " + (stopIdx + 1) + " is already the auto pick.", false);
      return false;
    }
    var autoKey = lastItinerary.autoKeys[stopIdx];
    var autoSt = findStationByKey(autoKey);
    if (!autoSt) {
      overrideFeedback("Original auto stop is no longer in the dataset.", false);
      return false;
    }
    delete lastItinerary.overrides[stopIdx];
    var ctx = itineraryLegContext(lastItinerary, stopIdx);
    var built = buildForcedStopRow(autoSt, ctx, { userPick: true });
    if (!built || !built.hop) {
      overrideFeedback("Could not restore auto stop (now unreachable from previous stop).", false);
      return false;
    }
    lastItinerary.stops[stopIdx] = built.hop;
    var result = recomputeItineraryTail(lastItinerary, stopIdx + 1);
    var msg = "Stop " + (stopIdx + 1) + " restored to auto pick";
    if (result && result.replannedFrom != null) {
      msg += " · later stops re-planned from stop " + (result.replannedFrom + 1);
    }
    refreshItineraryUi(msg);
    overrideFeedback(msg, true);
    return true;
  } catch (err) {
    console.error("revertItineraryStop", err);
    overrideFeedback("Could not revert stop: " + ((err && err.message) || err), false);
    return false;
  }
}

window.cngUseCheaperStop = function (e, btn) {
  if (e) {
    e.preventDefault();
    e.stopPropagation();
  }
  if (!btn) return false;
  applyItineraryStopOverride(btn.getAttribute("data-stop-idx"), btn.getAttribute("data-alt-key"));
  return false;
};

window.cngRevertStop = function (e, btn) {
  if (e) {
    e.preventDefault();
    e.stopPropagation();
  }
  if (!btn) return false;
  revertItineraryStop(btn.getAttribute("data-stop-idx"));
  return false;
};

function bindItineraryAltButtons(root) {
  // Kept for call sites; clicks use onclick + document delegation.
  if (!root) return;
}

document.addEventListener("click", function (e) {
  var t = e.target;
  if (!t || !t.closest) return;
  var useBtn = t.closest("button.use-alt");
  if (useBtn) {
    // Inline onclick already handles when present; this covers older markup.
    if (useBtn.getAttribute("onclick")) return;
    e.preventDefault();
    e.stopPropagation();
    applyItineraryStopOverride(
      useBtn.getAttribute("data-stop-idx"),
      useBtn.getAttribute("data-alt-key")
    );
    return;
  }
  var revBtn = t.closest("button.revert-stop");
  if (revBtn) {
    if (revBtn.getAttribute("onclick")) return;
    e.preventDefault();
    e.stopPropagation();
    revertItineraryStop(revBtn.getAttribute("data-stop-idx"));
  }
});

/* ---------- Opening hours (prefer CAT / CNG line; Google Places on demand) ---------- */
var TZ_BY_CC = { DE: "Europe/Berlin", AT: "Europe/Vienna", IT: "Europe/Rome", GR: "Europe/Athens" };
var DAY_ALIAS = {
  mo: 1, mon: 1, di: 2, tue: 2, mi: 3, wed: 3, do: 4, thu: 4,
  fr: 5, fri: 5, sa: 6, sat: 6, su: 0, sun: 0, so: 0
};
var gHoursCache = {};
var selectedStationKey = null;
var REFILL_MIN = 12;

function cngHoursRaw(s) {
  var raw = String((s && s.hours) || "").replace(/\\n/g, "\n");
  if (!raw.trim()) return "";
  var lines = raw.split(/\n/).map(function (l) { return l.trim(); }).filter(Boolean);
  var cat = "", shop = "", other = [];
  lines.forEach(function (line) {
    if (/^CAT\s*:/i.test(line)) cat = line.replace(/^CAT\s*:\s*/i, "");
    else if (/^Shop\s*:/i.test(line)) shop = line.replace(/^Shop\s*:\s*/i, "");
    else other.push(line);
  });
  // CNG dispenser hours beat shop hours when both exist
  return cat || other.join(", ") || shop;
}

function parseClock(tok) {
  tok = String(tok || "").trim().toLowerCase().replace(",", ".");
  if (!tok) return null;
  var m = tok.match(/^(\d{1,2})(?::(\d{2}))?$/);
  if (!m) return null;
  var h = +m[1], mi = m[2] ? +m[2] : 0;
  // Fix common data typo "60 - 22" → 6:00
  if (h > 24 && h < 100 && h % 10 === 0) h = h / 10;
  if (h === 24 && mi === 0) return 24 * 60;
  if (h > 24 || mi > 59) return null;
  return h * 60 + mi;
}

function expandDays(a, b) {
  var out = [], i = a;
  for (var n = 0; n < 7; n++) {
    out.push(i);
    if (i === b) break;
    i = (i + 1) % 7;
  }
  return out;
}

function parseDayToken(tok) {
  tok = String(tok || "").toLowerCase().replace(/\./g, "").trim();
  if (tok === "holiday" || tok === "holidays" || tok === "feiertag") return "holiday";
  return Object.prototype.hasOwnProperty.call(DAY_ALIAS, tok) ? DAY_ALIAS[tok] : null;
}

/** @returns {{kind:'unknown'}|{kind:'always'}|{kind:'weekly',days:Array<Array<{a:number,b:number}>>,holidayAsSunday:boolean}} */
function parseHoursSchedule(raw) {
  raw = String(raw || "").trim();
  if (!raw) return { kind: "unknown" };
  var low = raw.toLowerCase();
  if (/\b0\s*[-–—]\s*24\b/.test(low) || /\b24\s*\/\s*7\b/.test(low) || /\b0\s*-\s*24\b/.test(low)) {
    if (!/mo\.|di\.|fr\.|sa\.|su\.|mon|tue|closed/.test(low)) return { kind: "always" };
  }
  var days = [[], [], [], [], [], [], []];
  var holidayAsSunday = /holiday|feiertag/.test(low);
  var chunks = raw.split(/,(?![^()]*\))/).map(function (c) { return c.trim(); }).filter(Boolean);
  var any = false;
  chunks.forEach(function (chunk) {
    var closed = /closed|geschlossen|chiuso/.test(chunk.toLowerCase());
    var timeM = chunk.match(/(\d{1,2}(?::\d{2})?)\s*[-–—]\s*(\d{1,2}(?::\d{2})?)/);
    var start = timeM ? parseClock(timeM[1]) : null;
    var end = timeM ? parseClock(timeM[2]) : null;
    var dayPart = timeM ? chunk.slice(0, timeM.index) : chunk;
    dayPart = dayPart.replace(/\(WT\)|\(DST\)/gi, " ");
    var dayToks = dayPart.split(/[\/,&]|\\band\\b/i).map(function (t) { return t.trim(); }).filter(Boolean);
    var selected = [];
    if (!dayToks.length && start != null) {
      selected = [0, 1, 2, 3, 4, 5, 6];
    }
    dayToks.forEach(function (tok) {
      var range = tok.match(/^([a-z.]{2,9})\s*[-–—]\s*([a-z.]{2,9})$/i);
      if (range) {
        var a = parseDayToken(range[1]), b = parseDayToken(range[2]);
        if (typeof a === "number" && typeof b === "number") selected = selected.concat(expandDays(a, b));
        return;
      }
      var d = parseDayToken(tok);
      if (d === "holiday") holidayAsSunday = true;
      else if (typeof d === "number") selected.push(d);
    });
    if (!selected.length && start != null) selected = [0, 1, 2, 3, 4, 5, 6];
    selected.forEach(function (d) {
      if (closed) { days[d] = []; any = true; return; }
      if (start == null || end == null) return;
      if (start === 0 && end === 24 * 60) { days[d] = [{ a: 0, b: 24 * 60 }]; any = true; return; }
      days[d].push({ a: start, b: end });
      any = true;
    });
  });
  if (!any) return { kind: "unknown" };
  return { kind: "weekly", days: days, holidayAsSunday: holidayAsSunday };
}

function localClock(date, country) {
  var tz = TZ_BY_CC[country] || "Europe/Berlin";
  var parts = new Intl.DateTimeFormat("en-GB", {
    timeZone: tz, weekday: "short", hour: "2-digit", minute: "2-digit", hour12: false
  }).formatToParts(date);
  var map = {};
  parts.forEach(function (p) { if (p.type !== "literal") map[p.type] = p.value; });
  var wd = { Sun: 0, Mon: 1, Tue: 2, Wed: 3, Thu: 4, Fri: 5, Sat: 6 }[map.weekday];
  var hour = map.hour === "24" ? 0 : +map.hour;
  return { day: wd, minutes: hour * 60 + (+map.minute || 0), tz: tz };
}

function scheduleOpenAt(sched, date, country) {
  if (!sched || sched.kind === "unknown") return { open: null, label: "Hours unknown" };
  if (sched.kind === "always") return { open: true, label: "Open 24/7" };
  var nearNow = Math.abs(date.getTime() - Date.now()) < 20 * 60 * 1000;
  var openLab = nearNow ? "Open now" : "Open at arrival";
  var closedLab = nearNow ? "Closed now" : "Closed at arrival";
  var clock = localClock(date, country);
  var periods = sched.days[clock.day] || [];
  for (var i = 0; i < periods.length; i++) {
    var p = periods[i];
    if (p.b > p.a) {
      if (clock.minutes >= p.a && clock.minutes < p.b) return { open: true, label: openLab };
    } else {
      // overnight window e.g. 22–6
      if (clock.minutes >= p.a || clock.minutes < p.b) return { open: true, label: openLab };
    }
  }
  return { open: false, label: closedLab };
}

function stationOpenAt(s, date) {
  var key = s.lat.toFixed(5) + "," + s.lon.toFixed(5);
  var g = gHoursCache[key];
  if (g && typeof g.openNow === "boolean" && Math.abs(Date.now() - (g.at || 0)) < 30 * 60 * 1000) {
    // Live Google snapshot only trusted near "now"
    if (Math.abs(date.getTime() - Date.now()) < 20 * 60 * 1000) {
      return { open: g.openNow, label: g.openNow ? "Open (Google)" : "Closed (Google)", source: "google", text: g.text || "" };
    }
  }
  var raw = cngHoursRaw(s);
  var sched = parseHoursSchedule(raw);
  var st = scheduleOpenAt(sched, date, s.country);
  st.source = "dataset";
  st.text = raw;
  return st;
}

function fmtEta(date) {
  try {
    return new Intl.DateTimeFormat(undefined, { weekday: "short", hour: "2-digit", minute: "2-digit" }).format(date);
  } catch (e) {
    return date.toISOString().slice(11, 16) + "Z";
  }
}

function driveMinutes(km, speed) {
  speed = Math.max(30, +speed || 85);
  return (km / speed) * 60;
}

function stationKey(s) {
  return s.lat.toFixed(5) + "," + s.lon.toFixed(5);
}

/** Brand label for list/map headings (brand field, else short googleName). */
function stationBrand(s) {
  if (!s) return "";
  var b = String(s.brand || "").trim();
  if (b) return b;
  var gn = String(s.googleName || "").trim();
  if (gn && gn.length <= 40) return gn;
  return "";
}

/** "ENI · Brenner Autobahn" or city · street fallback. */
function stationHeading(s) {
  if (!s) return "";
  var brand = stationBrand(s);
  var place = String(s.name || "").trim();
  var street = String(s.street || "").trim();
  if (brand) {
    var rest = street || place;
    return esc(brand) + (rest ? " · " + esc(rest) : "");
  }
  return esc(place) + (street ? " · " + esc(street) : "");
}

var lastPlacesError = "";

function placesAttrDiv() {
  var el = document.getElementById("placesAttr");
  if (!el) {
    el = document.createElement("div");
    el.id = "placesAttr";
    el.style.display = "none";
    document.body.appendChild(el);
  }
  return el;
}

function cacheGoogleHours(key, info) {
  gHoursCache[key] = info;
  try { sessionStorage.setItem("cngHours." + key, JSON.stringify(info)); } catch (e) {}
}

function openFromOpeningHours(oh, when) {
  if (!oh) return null;
  when = when || new Date();
  if (typeof oh.isOpen === "function") {
    try {
      var v = oh.isOpen(when);
      if (typeof v === "boolean") return v;
    } catch (e) {}
  }
  // Legacy PlaceOpeningHours.isOpen is sync; New API may be Promise — handled by caller
  if (typeof oh.open_now === "boolean") return oh.open_now;
  return null;
}

function weekdayTextFrom(oh) {
  if (!oh) return "";
  if (oh.weekdayDescriptions && oh.weekdayDescriptions.length) return oh.weekdayDescriptions.join(" · ");
  if (oh.weekday_text && oh.weekday_text.length) return oh.weekday_text.join(" · ");
  return "";
}

function enrichHoursLegacy(station, key, cb) {
  if (!google.maps.places.PlacesService) {
    lastPlacesError = "Legacy PlacesService missing — enable Places API (or use Places API New).";
    cb(null, false);
    return;
  }
  var svc = new google.maps.places.PlacesService(placesAttrDiv());
  svc.nearbySearch({
    location: { lat: station.lat, lng: station.lon },
    rankBy: google.maps.places.RankBy.DISTANCE,
    keyword: "CNG Metano Erdgas Autogas gas station"
  }, function (results, status) {
    if (status !== google.maps.places.PlacesServiceStatus.OK || !results || !results.length) {
      lastPlacesError = "Places nearby: " + status;
      cb(null, false);
      return;
    }
    var best = results[0];
    var bestD = havKm(station, { lat: best.geometry.location.lat(), lon: best.geometry.location.lng() });
    for (var i = 1; i < Math.min(results.length, 5); i++) {
      var r = results[i];
      var d = havKm(station, { lat: r.geometry.location.lat(), lon: r.geometry.location.lng() });
      if (d < bestD) { best = r; bestD = d; }
    }
    if (bestD > 0.25) {
      lastPlacesError = "Nearest Google place is " + Math.round(bestD * 1000) + " m away — skipped.";
      cb(null, false);
      return;
    }
    // Do NOT request current_opening_hours — not supported in JS Places Library
    svc.getDetails({
      placeId: best.place_id,
      fields: ["place_id", "name", "opening_hours", "utc_offset_minutes"]
    }, function (place, st2) {
      if (st2 !== google.maps.places.PlacesServiceStatus.OK || !place) {
        lastPlacesError = "Place details: " + st2;
        cb(null, false);
        return;
      }
      var oh = place.opening_hours;
      if (!oh) {
        lastPlacesError = "Google place has no opening hours.";
        cb(null, false);
        return;
      }
      var openNow = openFromOpeningHours(oh);
      if (openNow == null) openNow = false;
      var info = {
        openNow: !!openNow,
        text: weekdayTextFrom(oh),
        placeId: place.place_id,
        name: place.name,
        at: Date.now(),
        distM: Math.round(bestD * 1000),
        source: "google-legacy"
      };
      lastPlacesError = "";
      cacheGoogleHours(key, info);
      cb(info, false);
    });
  });
}

function enrichHoursFromGoogle(station, cb) {
  if (!(window.google && google.maps)) { cb(null, true); return; }
  var key = stationKey(station);
  if (gHoursCache[key] && Date.now() - gHoursCache[key].at < 6 * 3600 * 1000) {
    cb(gHoursCache[key], true);
    return;
  }

  // Prefer Places API (New) via Place.searchNearby — works when only New is enabled
  var tryNew = google.maps.importLibrary
    ? google.maps.importLibrary("places").then(function (lib) {
        var Place = lib.Place;
        if (!Place || !Place.searchNearby) throw new Error("Place.searchNearby unavailable");
        return Place.searchNearby({
          fields: ["id", "displayName", "location"],
          locationRestriction: { center: { lat: station.lat, lng: station.lon }, radius: 250 },
          includedTypes: ["gas_station"],
          maxResultCount: 5,
          rankPreference: lib.SearchNearbyRankPreference
            ? lib.SearchNearbyRankPreference.DISTANCE
            : "DISTANCE"
        }).then(function (res) {
          var places = (res && res.places) || [];
          if (!places.length) throw new Error("No gas_station within 250 m");
          function placeLatLon(p) {
            var loc = p && p.location;
            if (!loc) return null;
            var la = typeof loc.lat === "function" ? loc.lat() : loc.lat;
            var lo = typeof loc.lng === "function" ? loc.lng() : loc.lng;
            if (!isFinite(la) || !isFinite(lo)) return null;
            return { lat: la, lon: lo };
          }
          var best = places[0];
          var bestD = 1e9;
          places.forEach(function (p) {
            var ll = placeLatLon(p);
            if (!ll) return;
            var d = havKm(station, ll);
            if (d < bestD) { best = p; bestD = d; }
          });
          if (bestD > 0.25) throw new Error("Nearest Google place " + Math.round(bestD * 1000) + " m away");
          var place = best.id && best.fetchFields ? best : new Place({ id: best.id });
          return place.fetchFields({
            fields: ["id", "displayName", "regularOpeningHours", "utcOffsetMinutes"]
          }).then(function () {
            var oh = place.regularOpeningHours;
            if (!oh) throw new Error("No opening hours on matched place");
            var finish = function (openNow) {
              var dn = place.displayName;
              var info = {
                openNow: !!openNow,
                text: weekdayTextFrom(oh),
                placeId: place.id,
                name: (dn && (dn.text || dn)) || "",
                at: Date.now(),
                distM: Math.round(bestD * 1000),
                source: "google-new"
              };
              lastPlacesError = "";
              cacheGoogleHours(key, info);
              cb(info, false);
            };
            if (typeof place.isOpen === "function") {
              return Promise.resolve(place.isOpen()).then(function (v) {
                if (typeof v === "boolean") finish(v);
                else {
                  var sync = openFromOpeningHours(oh);
                  finish(sync == null ? false : sync);
                }
              });
            }
            var sync2 = openFromOpeningHours(oh);
            finish(sync2 == null ? false : sync2);
          });
        });
      })
    : Promise.reject(new Error("importLibrary missing"));

  tryNew.catch(function (err) {
    lastPlacesError = (err && err.message) ? err.message : String(err);
    // Fall back to legacy PlacesService (needs Places API legacy / Places Library)
    try {
      enrichHoursLegacy(station, key, function (info, fromCache) {
        if (!info && lastPlacesError) {
          setStatus("Google hours: " + lastPlacesError + " — using dataset hours.");
        }
        cb(info, fromCache);
      });
    } catch (e2) {
      lastPlacesError = (e2 && e2.message) ? e2.message : String(e2);
      setStatus("Google hours: " + lastPlacesError + " — using dataset hours.");
      cb(null, false);
    }
  });
}

function loadHoursCache() {
  try {
    for (var i = 0; i < sessionStorage.length; i++) {
      var k = sessionStorage.key(i);
      if (k && k.indexOf("cngHours.") === 0) {
        gHoursCache[k.slice(9)] = JSON.parse(sessionStorage.getItem(k));
      }
    }
  } catch (e) {}
}
loadHoursCache();

function openPill(st) {
  if (st.open === true) return '<span class="pill ok">' + esc(st.label) + "</span>";
  if (st.open === false) return '<span class="pill closed">' + esc(st.label) + "</span>";
  return '<span class="pill unknown">' + esc(st.label) + "</span>";
}

function showNextHop(html) {
  var el = document.getElementById("nextHop");
  if (!el) return;
  if (!html) {
    el.classList.remove("show");
    el.style.display = "none";
    el.innerHTML = "";
    return;
  }
  el.innerHTML = html;
  el.style.display = "block";
  el.classList.add("show");
  bindItineraryAltButtons(el);
}

function scrollHopIntoView() {
  var el = document.getElementById("nextHop");
  if (!el || !el.classList.contains("show")) return;
  try {
    el.scrollIntoView({ behavior: "smooth", block: "nearest" });
  } catch (e) {
    el.scrollIntoView(true);
  }
}

/**
 * After refill: burn most of the CNG tank down to reserve%, then optionally
 * petrol (also keeping reserve%) if no CNG sits near end-of-CNG range.
 */
function nextAfterRefillCandidates(from, tankKm, petrolKm, reservePct, preferHighway) {
  var tank = Math.max(0, +tankKm || 0);
  var petrol = Math.max(0, +petrolKm || 0);
  var reserve = Math.max(0, Math.min(50, +reservePct || 0));
  var cngReserveKm = tank * (reserve / 100);
  var petrolReserveKm = petrol * (reserve / 100);
  var cngUsable = Math.max(0, tank - cngReserveKm);
  var petrolUsable = Math.max(0, petrol - petrolReserveKm);
  var totalUsable = cngUsable + petrolUsable;
  var selfKey = stationKey(from);
  var cngOnly = [];
  var withPetrol = [];

  for (var i = 0; i < STATIONS.length; i++) {
    var s = STATIONS[i];
    if (stationKey(s) === selfKey) continue;
    var d = havKm(from, s);
    if (!(d > 1) || d > totalUsable + 0.5) continue;

    var fuel, cngLeft, petrolNeeded, petrolLeftArr;
    if (d <= cngUsable + 0.5) {
      fuel = "cng";
      cngLeft = Math.max(0, tank - d);
      petrolNeeded = 0;
      petrolLeftArr = petrol;
    } else {
      fuel = "petrol-bridge";
      cngLeft = cngReserveKm; // hit CNG reserve, then petrol
      petrolNeeded = Math.max(0, d - cngUsable);
      petrolLeftArr = Math.max(0, petrol - petrolNeeded);
    }

    var cngUsedFrac = cngUsable > 0 ? Math.min(1, (tank - cngLeft) / cngUsable) : 0;
    var score = 0;
    if (fuel === "cng") {
      // Prefer arriving with ~reserve% CNG left (use most of tank)
      score = 1e9 - Math.abs(cngLeft - cngReserveKm) * 1000 + d;
    } else {
      // Prefer farther bridges that still keep petrol reserve
      score = 1e6 + d * 10 - Math.abs(petrolLeftArr - petrolReserveKm) * 5;
    }
    score += tollPreferScore(s, preferHighway);

    var row = {
      s: s, d: d, fuel: fuel,
      cngLeft: cngLeft, petrolNeeded: petrolNeeded, petrolLeft: petrolLeftArr,
      cngUsedFrac: cngUsedFrac, cngReserveKm: cngReserveKm, petrolReserveKm: petrolReserveKm,
      cngUsable: cngUsable, petrolUsable: petrolUsable, totalUsable: totalUsable,
      score: score
    };
    if (fuel === "cng") cngOnly.push(row);
    else withPetrol.push(row);
  }

  cngOnly.sort(function (a, b) { return b.score - a.score || b.d - a.d; });
  withPetrol.sort(function (a, b) { return b.score - a.score || b.d - a.d; });

  var bestCng = cngOnly[0] || null;
  var usesMostTank = !!(bestCng && bestCng.cngUsedFrac >= 0.75); // ≥75% of usable CNG
  var out = [];

  if (usesMostTank) {
    out = cngOnly.slice();
  } else {
    // No CNG near end of tank — only stretch with petrol if it reaches meaningfully farther
    var stretch = withPetrol.filter(function (p) {
      return !bestCng || p.d >= bestCng.d + 25;
    });
    if (stretch.length) {
      out = stretch.concat(cngOnly);
      out.forEach(function (row, idx) {
        if (row.fuel === "petrol-bridge") row.score += 5e8 - idx;
      });
      out.sort(function (a, b) { return b.score - a.score || b.d - a.d; });
    } else {
      out = cngOnly.slice();
    }
  }

  out.usesMostTank = usesMostTank;
  out.bestCngOnly = bestCng;
  out.cngUsable = cngUsable;
  out.petrolUsable = petrolUsable;
  out.totalUsable = totalUsable;
  out.cngReserveKm = cngReserveKm;
  out.petrolReserveKm = petrolReserveKm;
  return out;
}

function buildNextHopHtml(r, stopIdx) {
  var speed = +document.getElementById("avgSpeed").value || 85;
  var reserve = +document.getElementById("reserve").value || 0;
  var petrolLeft = +document.getElementById("petrolKm").value || 0;
  var prefer = document.getElementById("mode").value === "highway";
  // After refill leave with a full tank (defaults), not current remaining
  var tank = tankFullKm();
  var now = new Date();
  var etaHere = r.eta instanceof Date ? r.eta : new Date(now.getTime() + driveMinutes(r.d, speed) * 60000);
  var openHere = stationOpenAt(r.s, etaHere);
  if (r.fuel === "petrol-bridge") petrolLeft = Math.max(0, petrolLeft - (r.petrolNeeded || 0));
  if (typeof r.petrolLeftAfter === "number") petrolLeft = r.petrolLeftAfter;
  var afterRefillAt = new Date(etaHere.getTime() + REFILL_MIN * 60000);
  var nextList = nextAfterRefillCandidates(r.s, tank, petrolLeft, reserve, prefer);
  var cngUsable = nextList.cngUsable;
  var petrolUsable = nextList.petrolUsable;
  var totalUsable = nextList.totalUsable;
  var cngReserveKm = nextList.cngReserveKm;
  var petrolReserveKm = nextList.petrolReserveKm;

  var hopHtml = "<strong>After refill at " + stationHeading(r.s) + "</strong>";
  hopHtml += '<p class="meta">Arrive ~' + esc(fmtEta(etaHere)) + " · " + esc(openHere.label);
  if (openHere.text) hopHtml += " · " + esc(openHere.text.slice(0, 120));
  hopHtml += "<br>Leave with " + Math.round(tank) + " km CNG + " + Math.round(petrolLeft) + " km petrol after ~" +
    REFILL_MIN + " min refill<br>Usable with " + reserve + "% reserve: CNG ~" + Math.round(cngUsable) +
    " km · petrol ~" + Math.round(petrolUsable) + " km · total ~" + Math.round(totalUsable) + " km</p>";

  // Cheaper fill than this stop (override the selected itinerary stop when possible)
  var hereIdx = (typeof stopIdx === "number" && stopIdx >= 0) ? stopIdx : null;
  var dealHere = priceDealForStop(
    dealOriginForRow(r, hereIdx != null ? hereIdx : 0, lastList),
    r,
    hereIdx != null ? dealOptsForRow(r, hereIdx, lastList) : {}
  );
  if (dealHere) hopHtml += priceDealHtml(dealHere, hereIdx);

  if (!nextList.length) {
    hopHtml += '<p class="hop-line">No further CNG within total usable range (~' + Math.round(totalUsable) +
      " km) from here.</p>";
  } else {
    var n = nextList[0];
    var etaNext = new Date(afterRefillAt.getTime() + driveMinutes(n.d, speed) * 60000);
    var openNext = stationOpenAt(n.s, etaNext);
    var leftPct = tank > 0 ? (n.cngLeft / tank) * 100 : 0;
    hopHtml += '<p class="hop-line"><strong>Next:</strong> ' + stationHeading(n.s);
    hopHtml += " · " + n.d.toFixed(0) + " km · ETA ~" + esc(fmtEta(etaNext));
    hopHtml += " · " + esc(openNext.label);
    if (n.fuel === "petrol-bridge") {
      hopHtml += "<br>CNG down to reserve (~" + n.cngLeft.toFixed(0) + " km / " + leftPct.toFixed(0) +
        "%), then ~" + Math.ceil(n.petrolNeeded) + " km petrol · petrol left ~" +
        n.petrolLeft.toFixed(0) + " km (reserve ~" + Math.round(petrolReserveKm) + " km)";
    } else {
      hopHtml += "<br>CNG left on arrival ~" + n.cngLeft.toFixed(0) + " km (" + leftPct.toFixed(0) +
        "% of " + Math.round(tank) + " — target " + reserve + "% / ~" + Math.round(cngReserveKm) + " km)";
    }
    if (openNext.open === false) hopHtml += '<br><span style="color:var(--sys-red)">Likely closed at arrival — pick another stop or arrive earlier.</span>';
    hopHtml += "</p>";

    // After refill: cheaper next stop — override itinerary stop after the selected one
    var nextStopIdx =
      (hereIdx != null && lastItinerary && lastItinerary.stops &&
        hereIdx + 1 < lastItinerary.stops.length)
        ? hereIdx + 1
        : null;
    var dealNext = priceDealForStop(r.s, n, {
      tankKm: tank,
      petrolKm: petrolLeft,
      reservePct: reserve,
      fromAlong: typeof r.alongKm === "number" ? r.alongKm : undefined,
      leaveAt: afterRefillAt,
      speed: speed
    });
    if (dealNext) hopHtml += priceDealHtml(dealNext, nextStopIdx);

    if (!nextList.usesMostTank) {
      var bestCng = nextList.bestCngOnly;
      if (bestCng) {
        hopHtml += '<p class="hop-line" style="color:var(--sys-orange, #FF9500)">No CNG near end of tank — best CNG-only is ' +
          bestCng.d.toFixed(0) + " km (uses " + Math.round(bestCng.cngUsedFrac * 100) +
          "% of usable CNG). ";
        if (n.fuel === "petrol-bridge") {
          hopHtml += "Going further with petrol bridge (keeping " + reserve + "% petrol reserve).";
        } else if (petrolUsable > 1) {
          hopHtml += "Petrol usable ~" + Math.round(petrolUsable) +
            " km could stretch total to ~" + Math.round(totalUsable) + " km, but no CNG in that band.";
        } else {
          hopHtml += "Add petrol range to stretch past this cluster.";
        }
        hopHtml += "</p>";
      } else if (n.fuel === "petrol-bridge") {
        hopHtml += '<p class="hop-line" style="color:var(--sys-orange, #FF9500)">No CNG within CNG usable range — next stop needs ~' +
          Math.ceil(n.petrolNeeded) + " km petrol after CNG reserve.</p>";
      }
    }

    if (openNext.open === false) {
      for (var i = 1; i < nextList.length; i++) {
        var alt = nextList[i];
        var etaAlt = new Date(afterRefillAt.getTime() + driveMinutes(alt.d, speed) * 60000);
        var openAlt = stationOpenAt(alt.s, etaAlt);
        if (openAlt.open === true) {
          hopHtml += '<p class="hop-line"><strong>Open alternative:</strong> ' + stationHeading(alt.s) +
            " · " + alt.d.toFixed(0) + " km · ETA ~" + esc(fmtEta(etaAlt)) +
            (alt.fuel === "petrol-bridge" ? " · petrol bridge ~" + Math.ceil(alt.petrolNeeded) + " km" :
              " · CNG left ~" + alt.cngLeft.toFixed(0) + " km") + "</p>";
          break;
        }
      }
    }
    hopHtml += '<div class="station-actions"><a class="maps" href="' + mapsUrl(n.s) + '" target="_blank" rel="noopener">Open next in Maps</a></div>';
  }
  return { html: hopHtml, nextList: nextList };
}

function selectStation(idx) {
  if (!lastList || !lastList[idx]) return;
  var r = lastList[idx];
  selectedStationKey = stationKey(r.s);
  var hop = buildNextHopHtml(r, idx);
  render(lastList);
  var html = hop.html;
  if (lastItinerary && lastItinerary.stops && lastItinerary.stops.length) {
    html = '<p class="meta"><button type="button" id="backToTripBtn" class="pick" style="appearance:none;border:0;border-radius:999px;padding:6px 12px;background:var(--fill);color:var(--tint);font:600 13px/1.2 var(--font);cursor:pointer">← Full trip plan</button></p>' + html;
  }
  showNextHop(html);
  scrollHopIntoView();
  var back = document.getElementById("backToTripBtn");
  if (back) {
    back.onclick = function () {
      selectedStationKey = null;
      showNextHop(buildFullItineraryHtml(lastItinerary, lastRoute && lastRoute.dest));
      render(lastList);
      scrollHopIntoView();
    };
  }

  // Live Google hours for this stop (and next) when Places is available — refresh once when new
  enrichHoursFromGoogle(r.s, function (info, fromCache) {
    if (!info || fromCache || selectedStationKey !== stationKey(r.s)) return;
    selectStation(idx);
  });
  if (hop.nextList[0]) {
    enrichHoursFromGoogle(hop.nextList[0].s, function (info, fromCache) {
      if (!info || fromCache || selectedStationKey !== stationKey(r.s)) return;
      selectStation(idx);
    });
  }
}

function render(list) {
  const box = document.getElementById("results");
  const label = document.getElementById("resultsLabel");
  var openOnly = document.getElementById("openOnly") && document.getElementById("openOnly").value === "1";
  var now = new Date();
  var filtered = list || [];
  var isItinerary = !!(lastItinerary && list && lastItinerary.stops === list);
  if (openOnly && !isItinerary) {
    filtered = filtered.filter(function (r) {
      var when = r.eta instanceof Date ? r.eta : now;
      var st = stationOpenAt(r.s, when);
      return st.open !== false; // keep open + unknown
    });
  }
  if (!list || !list.length) {
    if (label) { label.style.display = "none"; label.classList.remove("show"); }
    box.className = "";
    var emptyMsg = lastItinerary && lastItinerary.destReachable
      ? '<div class="card msg"><strong>No CNG stop needed.</strong><p class="meta">Destination is within current usable range.</p></div>'
      : '<div class="card msg"><strong>No reachable CNG in range.</strong><p class="meta">Add petrol km, lower reserve, or move closer to the corridor.</p></div>';
    box.innerHTML = emptyMsg;
    if (!lastItinerary) showNextHop("");
    return;
  }
  if (!filtered.length) {
    if (label) { label.style.display = "block"; label.classList.add("show"); }
    box.className = "";
    box.innerHTML = '<div class="card msg"><strong>No open stations in range right now.</strong><p class="meta">Switch “Open now only” off, or search later / nearby.</p></div>';
    return;
  }
  if (label) {
    label.style.display = "block";
    label.classList.add("show");
    label.textContent = isItinerary ? "Trip stops" : "Stations";
  }
  box.className = "list";
  box.innerHTML = filtered.map(function (r, i) {
    const s = r.s;
    const title = stationHeading(s);
    const openWhen = r.eta instanceof Date ? r.eta : now;
    const openSt = (r.openAt && r.eta) ? r.openAt : stationOpenAt(s, openWhen);
    const pills = [];
    var brand = stationBrand(s);
    if (brand) pills.push('<span class="pill">' + esc(brand) + "</span>");
    pills.push(openPill(openSt));
    if (noTollExit(s)) pills.push('<span class="pill ok">' + esc(tollLabel(s)) + "</span>");
    else pills.push('<span class="pill off">' + esc(tollLabel(s)) + "</span>");
    if (s.miseHighway) pills.push('<span class="pill">' + esc(s.miseHighway) + "</span>");
    if (r.fuel === "cng") pills.push('<span class="pill ok">Reachable on CNG</span>');
    else pills.push('<span class="pill warn">Need ~' + Math.ceil(r.petrolNeeded) + " km petrol</span>");
    if (r.eta instanceof Date) {
      pills.push('<span class="pill">ETA ~' + esc(fmtEta(r.eta)) + "</span>");
    }
    if (r.alongKm != null) {
      pills.push('<span class="pill">Along route ' + r.alongKm.toFixed(0) + " km</span>");
      if (r.offKm != null) pills.push('<span class="pill">Detour ' + (r.offKm * 1000).toFixed(0) + " m</span>");
      if (typeof r.cngLeft === "number") pills.push('<span class="pill">CNG left ~' + r.cngLeft.toFixed(0) + " km</span>");
    } else {
      pills.push('<span class="pill">' + r.d.toFixed(0) + " km</span>");
    }
    if (s.country) pills.push('<span class="pill">' + esc(s.country) + "</span>");
    var advice;
    if (isItinerary) {
      advice = "Trip stop " + (i + 1) + " · leg " + r.d.toFixed(0) + " km · " +
        (r.fuel === "cng" ? "CNG only" : ("petrol bridge ~" + Math.ceil(r.petrolNeeded) + " km")) +
        ". Select to preview the next hop after refill here.";
    } else if (r.alongKm != null) {
      advice = (i === 0 ? "On route: " : "") + "Along-route stop · " +
        (r.fuel === "cng" ? "CNG only" : ("petrol bridge ~" + Math.ceil(r.petrolNeeded) + " km")) +
        ". Add stop opens Maps with this waypoint.";
    } else if (s.tollNote) {
      advice = (i === 0 ? "Recommended: " : "") + s.tollNote;
    } else if (r.fuel === "cng") {
      advice = (i === 0 ? "Recommended: " : "") + "Reachable on CNG only. Select for next-stop plan.";
    } else {
      advice = "Drive ~" + Math.ceil(r.petrolNeeded) + " km on petrol after CNG empty, then refill CNG.";
    }
    var fromDeal = dealOriginForRow(r, i, filtered);
    var deal = priceDealForStop(fromDeal, r, dealOptsForRow(r, i, filtered));
    if (deal) pills.push('<span class="pill deal">Save ~€' + Math.round(deal.net) + "</span>");
    var origIdx = lastList.indexOf(r);
    if (origIdx < 0) origIdx = i;
    var isCustom = !!(isItinerary && lastItinerary.overrides && lastItinerary.overrides[origIdx]);
    if (isCustom) pills.push('<span class="pill custom">Custom stop</span>');
    const hintBits = [];
    if (s.miseName) hintBits.push("ADS " + esc(s.miseName));
    if (s.highwayHint) hintBits.push(esc(s.highwayHint));
    var hoursTxt = cngHoursRaw(s) || openSt.text;
    if (hoursTxt) hintBits.push(esc(hoursTxt));
    if (s.payment) hintBits.push(esc(s.payment));
    const hint = hintBits.length ? '<div class="meta">' + hintBits.join(" · ") + "</div>" : "";
    var priceHtml = '<div class="price">CNG ' + (s.price ? esc(s.price) : "—") + "</div>";
    if (s.hasPetrol && s.petrolPrice) {
      priceHtml += '<div class="petrol">Petrol <strong>' + esc(s.petrolPrice) + "</strong></div>";
      pills.push('<span class="pill ok">Has petrol</span>');
    }
    var sel = selectedStationKey && selectedStationKey === stationKey(s);
    var revertBtn = isCustom
      ? '<button type="button" class="revert-stop" data-stop-idx="' + origIdx +
        '" onclick="return window.cngRevertStop(event,this)">Use auto stop</button>'
      : "";
    return '<div class="station' + (sel ? " selected" : "") + '" data-idx="' + origIdx + '">' +
      "<h2>" + (i + 1) + ". " + title + "</h2>" +
      '<div class="tags">' + pills.join("") + "</div>" +
      priceHtml +
      hint +
      '<div class="advice">' + esc(advice) + "</div>" +
      priceDealHtml(deal, isItinerary ? origIdx : null) +
      '<div class="station-actions">' +
        '<button type="button" class="pick" data-pick="' + origIdx + '">' +
          (sel ? "Selected · see plan above" : (isItinerary ? "Select · next after this stop" : "Select · next after refill")) +
        "</button>" +
        revertBtn +
        (lastRoute && lastItinerary
          ? '<a class="maps" href="' + itineraryMapsUrl(lastRoute.origin, lastItinerary.stops, lastRoute.dest) +
            '" target="_blank" rel="noopener">Full trip in Maps</a>'
          : lastRoute
          ? '<a class="maps" href="' + addStopMapsUrl(lastRoute.origin, s, lastRoute.dest) +
            '" target="_blank" rel="noopener">Add stop in Maps</a>'
          : '<a class="maps" href="' + mapsUrl(s) + '" target="_blank" rel="noopener">Maps</a>') +
      "</div></div>";
  }).join("");
  box.querySelectorAll("[data-pick]").forEach(function (btn) {
    btn.addEventListener("click", function (e) {
      e.preventDefault();
      selectStation(+btn.getAttribute("data-pick"));
    });
  });
  bindItineraryAltButtons(box);
}
function setStatus(msg) { document.getElementById("status").textContent = msg; }

/* ---------- Along-route corridor (dataset + OSRM / Google Directions) ---------- */
var lastRoute = null; // { origin, dest, path, distanceKm, engine }
var googleRouteLine = null;
var CORRIDOR_DEFAULT_KM = 5;

/** Min distance (km) from point to segment a→b (equirectangular). Also returns along-seg t and proj. */
function distPointToSegKm(p, a, b) {
  var toRad = Math.PI / 180;
  var latm = 111.32;
  var lonm = 111.32 * Math.cos(((a.lat + b.lat + p.lat) / 3) * toRad);
  var ax = a.lon * lonm, ay = a.lat * latm;
  var bx = b.lon * lonm, by = b.lat * latm;
  var px = p.lon * lonm, py = p.lat * latm;
  var dx = bx - ax, dy = by - ay;
  var len2 = dx * dx + dy * dy;
  var t = len2 < 1e-12 ? 0 : Math.max(0, Math.min(1, ((px - ax) * dx + (py - ay) * dy) / len2));
  var qx = ax + t * dx, qy = ay + t * dy;
  var ddx = px - qx, ddy = py - qy;
  return { distKm: Math.sqrt(ddx * ddx + ddy * ddy), t: t, segKm: Math.sqrt(len2) };
}

function buildPathCumKm(path) {
  var cum = [0];
  for (var i = 1; i < path.length; i++) {
    cum.push(cum[i - 1] + havKm(path[i - 1], path[i]));
  }
  return cum;
}

/** Nearest point on polyline: off-route km + distance along route from origin. */
function projectOnRoute(path, cum, station) {
  var best = { offKm: 1e9, alongKm: 0 };
  for (var i = 0; i < path.length - 1; i++) {
    var hit = distPointToSegKm(station, path[i], path[i + 1]);
    if (hit.distKm < best.offKm) {
      best.offKm = hit.distKm;
      best.alongKm = cum[i] + hit.t * (cum[i + 1] - cum[i]);
    }
  }
  return best;
}

function downsamplePath(path, maxPts) {
  if (path.length <= maxPts) return path;
  var out = [path[0]];
  var step = (path.length - 1) / (maxPts - 1);
  for (var i = 1; i < maxPts - 1; i++) out.push(path[Math.round(i * step)]);
  out.push(path[path.length - 1]);
  return out;
}

function fetchRouteOsrm(origin, dest) {
  var url = "https://router.project-osrm.org/route/v1/driving/" +
    origin.lon + "," + origin.lat + ";" + dest.lon + "," + dest.lat +
    "?overview=full&geometries=geojson";
  return fetch(url).then(function (res) {
    if (!res.ok) throw new Error("OSRM HTTP " + res.status);
    return res.json();
  }).then(function (data) {
    if (!data || data.code !== "Ok" || !data.routes || !data.routes[0]) {
      throw new Error((data && data.code) || "NoRoute");
    }
    var coords = data.routes[0].geometry.coordinates || [];
    var path = coords.map(function (c) { return { lat: c[1], lon: c[0] }; });
    return {
      path: downsamplePath(path, 1800),
      distanceKm: (data.routes[0].distance || 0) / 1000,
      engine: "OSRM"
    };
  });
}

function fetchRouteGoogle(origin, dest) {
  return new Promise(function (resolve, reject) {
    if (!(window.google && google.maps && google.maps.DirectionsService)) {
      reject(new Error("Google Directions unavailable"));
      return;
    }
    var svc = new google.maps.DirectionsService();
    svc.route({
      origin: { lat: origin.lat, lng: origin.lon },
      destination: { lat: dest.lat, lng: dest.lon },
      travelMode: google.maps.TravelMode.DRIVING
    }, function (res, status) {
      if (status !== "OK" || !res || !res.routes || !res.routes[0]) {
        reject(new Error("Google Directions: " + status));
        return;
      }
      var path = [];
      (res.routes[0].overview_path || []).forEach(function (ll) {
        path.push({ lat: ll.lat(), lon: ll.lng() });
      });
      var dist = 0;
      (res.routes[0].legs || []).forEach(function (leg) {
        dist += (leg.distance && leg.distance.value) ? leg.distance.value : 0;
      });
      resolve({ path: downsamplePath(path, 1800), distanceKm: dist / 1000, engine: "Google" });
    });
  });
}

function fetchDrivingRoute(origin, dest) {
  // Prefer Google Directions when Maps is loaded (better ferry / toll awareness).
  // Fall back to public OSRM (no key; car-only, may avoid ferries).
  var hasGoogle = !!(window.google && google.maps && google.maps.DirectionsService);
  if (hasGoogle) {
    return fetchRouteGoogle(origin, dest).catch(function (err1) {
      return fetchRouteOsrm(origin, dest).catch(function (err2) {
        throw new Error("Routing failed (" + (err1 && err1.message) + " / " + (err2 && err2.message) + ")");
      });
    });
  }
  return fetchRouteOsrm(origin, dest).catch(function (err) {
    throw new Error("Routing failed (" + ((err && err.message) || err) + "). Save a Maps key for Google Directions, or try again.");
  });
}

/**
 * Stations inside corridor width, reachable with CNG+petrol reserves,
 * ranked toward end-of-usable-CNG along the route (search-along-route style).
 */
function rankStationsAlongRoute(origin, path, routeKm, corridorKm, cngKm, petrolKm, reservePct, preferHighway) {
  var cum = buildPathCumKm(path);
  var cngU = usable(cngKm, reservePct);
  var petU = usable(petrolKm, reservePct);
  var totalU = cngU + petU;
  var cngReserveKm = Math.max(0, cngKm - cngU);
  var out = [];
  for (var i = 0; i < STATIONS.length; i++) {
    var s = STATIONS[i];
    var proj = projectOnRoute(path, cum, s);
    if (proj.offKm > corridorKm) continue;
    if (proj.alongKm < 1 || proj.alongKm > totalU + 5) continue;
    // Ignore stations behind start or past dest band
    if (routeKm > 0 && proj.alongKm > routeKm + 15) continue;

    var fuel = "cng";
    var petrolNeeded = 0;
    if (proj.alongKm > cngU) {
      fuel = "petrol-bridge";
      petrolNeeded = proj.alongKm - cngU;
    }
    var cngLeft = fuel === "cng" ? Math.max(0, cngKm - proj.alongKm) : cngReserveKm;
    var cngUsedFrac = cngU > 0 ? Math.min(1, (cngKm - cngLeft) / cngU) : 0;
    var score = -Math.abs(cngLeft - cngReserveKm) * 1000; // prefer ~reserve% left
    score += proj.alongKm; // farther along route when tied
    score -= proj.offKm * 40; // prefer closer to road
    if (fuel === "cng") score += 50000;
    score += tollPreferScore(s, preferHighway);
    out.push({
      s: s,
      d: proj.alongKm, // treat "distance" as along-route for ETA / reserve UI
      airKm: havKm(origin, s),
      offKm: proj.offKm,
      alongKm: proj.alongKm,
      fuel: fuel,
      petrolNeeded: petrolNeeded,
      cngLeft: cngLeft,
      cngUsedFrac: cngUsedFrac,
      hwy: s.highwayScore >= 50,
      noExit: noTollExit(s),
      score: score
    });
  }
  out.sort(function (a, b) { return b.score - a.score || a.offKm - b.offKm; });
  return out.slice(0, 16);
}

/**
 * All dataset stations inside the corridor for the whole route (no first-tank cap).
 * Sorted by distance along the route.
 */
function corridorStationsSorted(path, routeKm, corridorKm) {
  var cum = buildPathCumKm(path);
  var out = [];
  for (var i = 0; i < STATIONS.length; i++) {
    var s = STATIONS[i];
    var proj = projectOnRoute(path, cum, s);
    if (proj.offKm > corridorKm) continue;
    if (proj.alongKm < 1) continue;
    if (routeKm > 0 && proj.alongKm > routeKm + 15) continue;
    out.push({
      s: s,
      alongKm: proj.alongKm,
      offKm: proj.offKm,
      airKm: 0,
      hwy: s.highwayScore >= 50,
      noExit: noTollExit(s)
    });
  }
  out.sort(function (a, b) { return a.alongKm - b.alongKm || a.offKm - b.offKm; });
  return out;
}

/**
 * Score a corridor candidate for the next refill stop from `fromAlong`,
 * aiming to arrive near CNG reserve% (use most of the tank).
 */
function scoreCorridorHop(cand, fromAlong, tankKm, petrolKm, reservePct, preferHighway, minLegKm) {
  var legKm = cand.alongKm - fromAlong;
  var minLeg = minLegKm != null ? +minLegKm : 5;
  if (!(legKm > minLeg)) return null;
  var tank = Math.max(0, +tankKm || 0);
  var petrol = Math.max(0, +petrolKm || 0);
  var reserve = Math.max(0, Math.min(50, +reservePct || 0));
  var cngReserveKm = tank * (reserve / 100);
  var petrolReserveKm = petrol * (reserve / 100);
  var cngUsable = Math.max(0, tank - cngReserveKm);
  var petrolUsable = Math.max(0, petrol - petrolReserveKm);
  var totalUsable = cngUsable + petrolUsable;
  if (legKm > totalUsable + 0.5) return null;

  var fuel, cngLeft, petrolNeeded, petrolLeftArr;
  if (legKm <= cngUsable + 0.5) {
    fuel = "cng";
    cngLeft = Math.max(0, tank - legKm);
    petrolNeeded = 0;
    petrolLeftArr = petrol;
  } else {
    fuel = "petrol-bridge";
    cngLeft = cngReserveKm;
    petrolNeeded = Math.max(0, legKm - cngUsable);
    petrolLeftArr = Math.max(0, petrol - petrolNeeded);
  }
  var cngUsedFrac = cngUsable > 0 ? Math.min(1, (tank - cngLeft) / cngUsable) : 0;
  var score = 0;
  if (fuel === "cng") {
    score = 1e9 - Math.abs(cngLeft - cngReserveKm) * 1000 + legKm;
  } else {
    score = 1e6 + legKm * 10 - Math.abs(petrolLeftArr - petrolReserveKm) * 5;
  }
  score -= cand.offKm * 40;
  score += tollPreferScore(cand.s, preferHighway);
  return {
    s: cand.s,
    d: legKm,
    alongKm: cand.alongKm,
    offKm: cand.offKm,
    fuel: fuel,
    petrolNeeded: petrolNeeded,
    petrolLeftAfter: petrolLeftArr,
    cngLeft: cngLeft,
    cngUsedFrac: cngUsedFrac,
    cngUsable: cngUsable,
    petrolUsable: petrolUsable,
    totalUsable: totalUsable,
    cngReserveKm: cngReserveKm,
    petrolReserveKm: petrolReserveKm,
    hwy: cand.hwy,
    noExit: noTollExit(cand.s),
    score: score
  };
}

/**
 * Greedy multi-leg plan: chain corridor CNG stops ~one usable tank apart,
 * checking opening hours at each ETA (+ refill time between legs).
 */
function planFullItinerary(origin, dest, path, routeKm, corridorKm, cngKm, petrolKm, reservePct, preferHighway, speed, requireOpen) {
  var corridor = corridorStationsSorted(path, routeKm, corridorKm);
  var stops = [];
  var along = 0;
  var leaveAt = new Date();
  var tank = Math.max(0, +cngKm || 0);
  var petrolLeft = Math.max(0, +petrolKm || 0);
  var fullTank = tankFullKm();
  var used = {};
  var maxStops = 24;
  var stuck = null;

  function canReachDest(fromAlong, tankNow, petrolNow) {
    var rem = Math.max(0, routeKm - fromAlong);
    return rem <= usable(tankNow, reservePct) + usable(petrolNow, reservePct) + 5;
  }

  while (stops.length < maxStops) {
    if (canReachDest(along, tank, petrolLeft)) break;

    var pool = [];
    for (var i = 0; i < corridor.length; i++) {
      var c = corridor[i];
      var key = stationKey(c.s);
      if (used[key]) continue;
      // Don't plan a refill past / at the destination
      if (routeKm > 0 && c.alongKm >= routeKm - 2) continue;
      var hop = scoreCorridorHop(c, along, tank, petrolLeft, reservePct, preferHighway);
      if (!hop) continue;
      pool.push(hop);
    }
    if (!pool.length) {
      stuck = {
        alongKm: along,
        remainingKm: Math.max(0, routeKm - along),
        cngUsable: usable(tank, reservePct),
        petrolUsable: usable(petrolLeft, reservePct)
      };
      break;
    }

    // Prefer CNG-only that uses most of the tank; stretch with petrol only if needed
    pool.sort(function (a, b) { return b.score - a.score || a.offKm - b.offKm; });
    var bestCng = null;
    for (var j = 0; j < pool.length; j++) {
      if (pool[j].fuel === "cng") { bestCng = pool[j]; break; }
    }
    var usesMostTank = !!(bestCng && bestCng.cngUsedFrac >= 0.75);
    var ranked;
    if (usesMostTank) {
      ranked = pool.filter(function (p) { return p.fuel === "cng"; });
      ranked.sort(function (a, b) { return b.score - a.score || a.offKm - b.offKm; });
    } else {
      var stretch = pool.filter(function (p) {
        return p.fuel === "petrol-bridge" && (!bestCng || p.d >= bestCng.d + 25);
      });
      ranked = (stretch.length ? stretch : pool.slice()).concat(
        stretch.length ? pool.filter(function (p) { return p.fuel === "cng"; }) : []
      );
      ranked.sort(function (a, b) { return b.score - a.score || a.offKm - b.offKm; });
    }

    var picked = null;
    var closedFallback = null;
    function tryPickFrom(list, onlyNoExit) {
      for (var k = 0; k < list.length; k++) {
        var cand = list[k];
        if (onlyNoExit && !cand.noExit) continue;
        var eta = new Date(leaveAt.getTime() + driveMinutes(cand.d, speed) * 60000);
        var openSt = stationOpenAt(cand.s, eta);
        cand.eta = eta;
        cand.openAt = openSt;
        if (openSt.open === false) {
          if (!closedFallback) closedFallback = cand;
          continue; // prefer open / unknown over known-closed
        }
        return cand;
      }
      return null;
    }
    // With “Prefer no toll exit”, try ADS / no-casello stops first
    if (preferHighway) picked = tryPickFrom(ranked, true);
    if (!picked) picked = tryPickFrom(ranked, false);
    if (!picked && !requireOpen) picked = closedFallback;
    if (!picked) {
      stuck = {
        alongKm: along,
        remainingKm: Math.max(0, routeKm - along),
        cngUsable: usable(tank, reservePct),
        petrolUsable: usable(petrolLeft, reservePct),
        reason: requireOpen ? "no_open_station" : "no_candidate"
      };
      break;
    }

    used[stationKey(picked.s)] = true;
    picked.legFromAlong = along;
    picked.leaveAt = leaveAt;
    picked.airKm = havKm(origin, picked.s);
    stops.push(picked);

    along = picked.alongKm;
    petrolLeft = picked.petrolLeftAfter;
    // Refill CNG to full tank; petrol carries over (not refilled at CNG)
    tank = fullTank;
    leaveAt = new Date(picked.eta.getTime() + REFILL_MIN * 60000);
  }

  var destReachable = canReachDest(along, tank, petrolLeft);
  var destEta = null;
  if (destReachable) {
    destEta = new Date(leaveAt.getTime() + driveMinutes(Math.max(0, routeKm - along), speed) * 60000);
  }
  return {
    stops: stops,
    corridorCount: corridor.length,
    destReachable: destReachable,
    destEta: destEta,
    stuck: stuck,
    finalAlong: along,
    routeKm: routeKm,
    tankFull: fullTank
  };
}

function buildFullItineraryHtml(plan, dest) {
  var speed = +document.getElementById("avgSpeed").value || 110;
  var reserve = +document.getElementById("reserve").value || 0;
  var html = "<strong>Full trip · " + plan.stops.length + " CNG stop" +
    (plan.stops.length === 1 ? "" : "s") + "</strong>";
  html += '<p class="meta">Corridor stations on path: ' + plan.corridorCount +
    " · Route ~" + plan.routeKm.toFixed(0) + " km · Avg " + speed + " km/h · " +
    reserve + "% reserve · ~" + REFILL_MIN + " min refill each stop · Leave each stop with ~" +
    Math.round(plan.tankFull) + " km CNG</p>";

  if (!plan.stops.length && plan.destReachable) {
    html += '<p class="hop-line">No CNG stop needed — destination is within current usable range.</p>';
  }

  plan.stops.forEach(function (r, i) {
    var openLab = (r.openAt && r.openAt.label) || "Hours unknown";
    var custom = !!(plan.overrides && plan.overrides[i]);
    html += '<p class="hop-line"><strong>Stop ' + (i + 1) + " · +" + r.alongKm.toFixed(0) + " km:</strong> " +
      stationHeading(r.s);
    if (custom) html += ' <span class="pill custom">Custom</span>';
    html += "<br>Leg " + r.d.toFixed(0) + " km · ETA ~" + esc(fmtEta(r.eta)) + " · " + esc(openLab);
    if (r.fuel === "petrol-bridge") {
      html += "<br>Petrol bridge ~" + Math.ceil(r.petrolNeeded) + " km · petrol left after ~" +
        Math.round(r.petrolLeftAfter) + " km";
    } else {
      html += "<br>CNG left on arrival ~" + r.cngLeft.toFixed(0) + " km (" +
        (plan.tankFull > 0 && i > 0 ? ((r.cngLeft / plan.tankFull) * 100).toFixed(0) + "% of full" :
          "from current remaining") + ")";
    }
    if (r.openAt && r.openAt.open === false) {
      html += '<br><span style="color:var(--sys-red)">Likely closed at arrival — no open alternative in range.</span>';
    }
    if (r.openAt && r.openAt.text) {
      html += '<br><span class="meta">' + esc(String(r.openAt.text).slice(0, 100)) + "</span>";
    }
    if (custom) {
      html += '<div class="deal-actions"><button type="button" class="revert-stop" data-stop-idx="' +
        i + '" onclick="return window.cngRevertStop(event,this)">Use auto stop</button></div>';
    }
    html += "</p>";
    var deal = priceDealForStop(dealOriginForRow(r, i, plan.stops), r, dealOptsForRow(r, i, plan.stops));
    if (deal) html += priceDealHtml(deal, i);
  });

  if (plan.destReachable) {
    html += '<p class="hop-line"><strong>Destination</strong>';
    if (dest && dest.label) html += ": " + esc(dest.label);
    html += " · last " + Math.max(0, plan.routeKm - plan.finalAlong).toFixed(0) + " km after final refill";
    if (plan.destEta) html += " · ETA ~" + esc(fmtEta(plan.destEta));
    html += "</p>";
  } else if (plan.stuck) {
    html += '<p class="hop-line" style="color:var(--sys-red)"><strong>Gap:</strong> after +' +
      plan.stuck.alongKm.toFixed(0) + " km, ~" + plan.stuck.remainingKm.toFixed(0) +
      " km left but only ~" + Math.round(plan.stuck.cngUsable + plan.stuck.petrolUsable) +
      " km usable (CNG ~" + Math.round(plan.stuck.cngUsable) + " + petrol ~" +
      Math.round(plan.stuck.petrolUsable) + "). Widen corridor, lower reserve, or add petrol range.";
    if (plan.stuck.reason === "no_open_station") {
      html += " Or turn off “Open now only” (applied as open-at-ETA for full trip).";
    }
    html += "</p>";
  }

  if (lastRoute && plan.stops.length) {
    html += '<div class="station-actions"><a class="maps" href="' +
      itineraryMapsUrl(lastRoute.origin, plan.stops, lastRoute.dest) +
      '" target="_blank" rel="noopener">Open full trip in Maps</a></div>';
  }
  return html;
}

var lastItinerary = null; // planFullItinerary result when Plan full trip is on
var selectedStart = null; // { lat, lon, label } — temporary along-route origin
var selectedDest = null; // { lat, lon, label }

function placeUi(kind) {
  if (kind === "start") {
    return {
      kind: "start",
      queryId: "startQuery",
      pickedId: "startPicked",
      resultsId: "startResults",
      searchBtnId: "startSearchBtn",
      prefix: "From",
      noun: "start point"
    };
  }
  return {
    kind: "dest",
    queryId: "destQuery",
    pickedId: "destPicked",
    resultsId: "destResults",
    searchBtnId: "destSearchBtn",
    prefix: "Going to",
    noun: "destination"
  };
}

function getSelectedPlace(kind) {
  return kind === "start" ? selectedStart : selectedDest;
}

function setSelectedPlace(kind, place) {
  if (kind === "start") selectedStart = place;
  else selectedDest = place;
  var ui = placeUi(kind);
  var picked = document.getElementById(ui.pickedId);
  var results = document.getElementById(ui.resultsId);
  if (results) results.classList.remove("show");
  if (!picked) return;
  if (!place) {
    picked.classList.remove("show");
    picked.textContent = "";
    return;
  }
  picked.textContent = ui.prefix + " · " + place.label;
  picked.classList.add("show");
  var q = document.getElementById(ui.queryId);
  if (q && place.label) q.value = place.label;
}

function setSelectedDest(dest) { setSelectedPlace("dest", dest); }
function setSelectedStart(start) { setSelectedPlace("start", start); }

function showPlaceResults(kind, hits) {
  var ui = placeUi(kind);
  var box = document.getElementById(ui.resultsId);
  if (!box) return;
  if (!hits || !hits.length) {
    box.classList.remove("show");
    box.innerHTML = "";
    return;
  }
  box.innerHTML = hits.map(function (h, i) {
    return '<button type="button" role="option" data-place="' + i + '">' +
      esc(h.label) +
      (h.sub ? '<span class="dest-sub">' + esc(h.sub) + "</span>" : "") +
      "</button>";
  }).join("");
  box.classList.add("show");
  box.querySelectorAll("[data-place]").forEach(function (btn) {
    btn.addEventListener("click", function () {
      var hit = hits[+btn.getAttribute("data-place")];
      if (!hit) return;
      pickPlaceHit(kind, hit);
    });
  });
}

function showDestResults(hits) { showPlaceResults("dest", hits); }

function pickPlaceHit(kind, hit) {
  var ui = placeUi(kind);
  if (kind === "start") setStartGpsMode(false);
  if (hit.lat != null && hit.lon != null && isFinite(hit.lat) && isFinite(hit.lon)) {
    setSelectedPlace(kind, { lat: hit.lat, lon: hit.lon, label: hit.label });
    if (kind === "start") lastPos = { lat: hit.lat, lon: hit.lon };
    setStatus((kind === "start" ? "Start" : "Destination") + " set · " + hit.label);
    return Promise.resolve(getSelectedPlace(kind));
  }
  if (!hit.placeId && !hit.placePrediction) {
    setStatus("That result has no coordinates.");
    return Promise.reject(new Error("No coordinates"));
  }
  setStatus("Loading " + ui.noun + "…");
  return ensureGoogleMaps()
    .then(function () { return placeDetailsGoogle(hit); })
    .then(function (place) {
      var label = place.label || hit.label;
      setSelectedPlace(kind, { lat: place.lat, lon: place.lon, label: label });
      if (kind === "start") lastPos = { lat: place.lat, lon: place.lon };
      setStatus((kind === "start" ? "Start" : "Destination") + " set · " + label);
      return getSelectedPlace(kind);
    })
    .catch(function (err) {
      setStatus((err && err.message) || "Could not load place details.");
      throw err;
    });
}

function pickDestinationHit(hit) { return pickPlaceHit("dest", hit); }

var lastGooglePlacesError = "";
var googlePlacesBlocked = false; // true after REQUEST_DENIED — skip Google next time
var DEST_COUNTRYCODES = "it,gr,de,at,al,hr,me,si,ch,fr,mk,rs,ba,xk";

function placeMatchScore(hit, q) {
  q = String(q || "").toLowerCase().trim();
  var label = String((hit && hit.label) || "").toLowerCase();
  var sub = String((hit && hit.sub) || "").toLowerCase();
  var hay = label + " " + sub;
  var score = 0;
  if (label === q) score += 100;
  if (label.indexOf(q) === 0) score += 40;
  if (hay.indexOf(q) !== -1) score += 30;
  q.split(/\s+/).forEach(function (tok) {
    if (tok.length > 1 && hay.indexOf(tok) !== -1) score += 12;
  });
  // Prefer ferry / port POIs for port searches
  if (/\bport|porto|ferry|terminal|hafen|liman\b/i.test(q) &&
      /\bport|porto|ferry|terminal|hafen|liman\b/i.test(hay)) score += 25;
  return score;
}

function searchBiasPos() {
  return selectedStart || lastPos || (lastRoute && lastRoute.origin) || null;
}

function rankHitsNearTrip(hits, q) {
  if (!hits || !hits.length) return hits || [];
  var origin = searchBiasPos();
  return hits.slice().sort(function (a, b) {
    var sa = placeMatchScore(a, q);
    var sb = placeMatchScore(b, q);
    if (sb !== sa) return sb - sa;
    if (!origin) return 0;
    return havKm(origin, a) - havKm(origin, b);
  });
}

function geocodePhoton(q) {
  var url = "https://photon.komoot.io/api/?limit=8&q=" + encodeURIComponent(q);
  var bias = searchBiasPos();
  if (bias) url += "&lat=" + bias.lat + "&lon=" + bias.lon;
  return fetch(url).then(function (res) {
    if (!res.ok) throw new Error("Photon HTTP " + res.status);
    return res.json();
  }).then(function (data) {
    var feats = (data && data.features) || [];
    var hits = feats.map(function (f) {
      var p = f.properties || {};
      var c = (f.geometry && f.geometry.coordinates) || [];
      var parts = [p.name, p.street, p.city || p.town || p.village, p.state, p.country].filter(Boolean);
      return {
        lat: +c[1],
        lon: +c[0],
        label: parts[0] || q,
        sub: parts.slice(1).join(", ") || (p.osm_value || "place")
      };
    }).filter(function (h) { return isFinite(h.lat) && isFinite(h.lon); });
    return rankHitsNearTrip(hits, q).slice(0, 6);
  });
}

function geocodeNominatim(q) {
  var url = "https://nominatim.openstreetmap.org/search?format=jsonv2&limit=6&addressdetails=0&countrycodes=" +
    DEST_COUNTRYCODES + "&q=" + encodeURIComponent(q);
  var bias = searchBiasPos();
  if (bias) {
    var west = bias.lon - 12, east = bias.lon + 12;
    var north = bias.lat + 10, south = bias.lat - 10;
    url += "&viewbox=" + west + "," + north + "," + east + "," + south + "&bounded=0";
  }
  return fetch(url, { headers: { Accept: "application/json" } }).then(function (res) {
    if (!res.ok) throw new Error("Nominatim HTTP " + res.status);
    return res.json();
  }).then(function (rows) {
    var hits = (rows || []).map(function (r) {
      return {
        lat: +r.lat,
        lon: +r.lon,
        label: r.display_name || q,
        sub: r.type || r.addresstype || "place"
      };
    }).filter(function (h) { return isFinite(h.lat) && isFinite(h.lon); });
    return rankHitsNearTrip(hits, q).slice(0, 6);
  });
}

function geocodeOpenStreet(q) {
  // Merge Photon + Nominatim, rank by name match then distance
  return Promise.all([
    geocodePhoton(q).catch(function () { return []; }),
    geocodeNominatim(q).catch(function () { return []; })
  ]).then(function (both) {
    var seen = {};
    var merged = [];
    both.forEach(function (list) {
      (list || []).forEach(function (h) {
        var key = h.lat.toFixed(3) + "," + h.lon.toFixed(3);
        if (seen[key]) return;
        seen[key] = true;
        merged.push(h);
      });
    });
    return rankHitsNearTrip(merged, q).slice(0, 6);
  });
}

function geocodeGoogle(q) {
  return new Promise(function (resolve, reject) {
    if (!(window.google && google.maps && google.maps.Geocoder)) {
      reject(new Error("Google Geocoder unavailable"));
      return;
    }
    var geo = new google.maps.Geocoder();
    var req = { address: q };
    var bias = searchBiasPos();
    if (bias) {
      req.bounds = new google.maps.LatLngBounds(
        { lat: bias.lat - 8, lng: bias.lon - 10 },
        { lat: bias.lat + 8, lng: bias.lon + 10 }
      );
    }
    geo.geocode(req, function (results, status) {
      if (status !== "OK" || !results || !results.length) {
        reject(new Error("Geocode: " + status));
        return;
      }
      resolve(results.slice(0, 6).map(function (r) {
        var loc = r.geometry.location;
        return {
          lat: loc.lat(),
          lon: loc.lng(),
          label: r.formatted_address || q,
          sub: (r.types && r.types[0]) || "place"
        };
      }));
    });
  });
}

var destAutocompleteSession = null;

function placesAutocompleteGoogle(q) {
  // Places API (New) — legacy AutocompleteService needs Places API (Legacy),
  // which can no longer be enabled on new Cloud projects (since Oct 2026).
  if (!(google.maps.importLibrary)) {
    return Promise.reject(new Error("Places Autocomplete (New) unavailable"));
  }
  return google.maps.importLibrary("places").then(function (lib) {
    var AutocompleteSuggestion = lib.AutocompleteSuggestion;
    var AutocompleteSessionToken = lib.AutocompleteSessionToken;
    if (!AutocompleteSuggestion || !AutocompleteSuggestion.fetchAutocompleteSuggestions) {
      throw new Error("AutocompleteSuggestion unavailable");
    }
    if (!destAutocompleteSession && AutocompleteSessionToken) {
      destAutocompleteSession = new AutocompleteSessionToken();
    }
    var req = {
      input: q,
      includedRegionCodes: ["it", "gr", "de", "at", "al", "hr", "me", "si", "ch", "fr"],
      sessionToken: destAutocompleteSession || undefined
    };
    var bias = searchBiasPos();
    if (bias) {
      req.locationBias = { lat: bias.lat, lng: bias.lon };
      req.origin = { lat: bias.lat, lng: bias.lon };
    }
    return AutocompleteSuggestion.fetchAutocompleteSuggestions(req).then(function (res) {
      var suggestions = (res && res.suggestions) || [];
      if (!suggestions.length) throw new Error("Autocomplete: ZERO_RESULTS");
      return suggestions.slice(0, 6).map(function (sug) {
        var pred = sug.placePrediction;
        if (!pred) return null;
        var text = pred.text ? (pred.text.toString ? pred.text.toString() : (pred.text.text || String(pred.text))) : q;
        var main = (pred.mainText && (pred.mainText.text || pred.mainText.toString())) || text;
        var secondary = (pred.secondaryText && (pred.secondaryText.text || pred.secondaryText.toString())) || "";
        return {
          placeId: pred.placeId || null,
          placePrediction: pred,
          label: main,
          sub: secondary || "Google Maps",
          description: text
        };
      }).filter(Boolean);
    });
  });
}

function placeDetailsGoogle(placeIdOrHit) {
  // Places API (New) Place.fetchFields
  var pred = placeIdOrHit && placeIdOrHit.placePrediction;
  var placeId = typeof placeIdOrHit === "string" ? placeIdOrHit : (placeIdOrHit && placeIdOrHit.placeId);
  return google.maps.importLibrary("places").then(function (lib) {
    var Place = lib.Place;
    var place;
    if (pred && typeof pred.toPlace === "function") {
      place = pred.toPlace();
    } else if (Place && placeId) {
      place = new Place({ id: placeId });
    } else {
      throw new Error("Places details unavailable");
    }
    return place.fetchFields({
      fields: ["displayName", "formattedAddress", "location", "id"]
    }).then(function () {
      destAutocompleteSession = null; // end billing session after details
      var loc = place.location;
      var la = loc ? (typeof loc.lat === "function" ? loc.lat() : loc.lat) : NaN;
      var lo = loc ? (typeof loc.lng === "function" ? loc.lng() : loc.lng) : NaN;
      if (!isFinite(la) || !isFinite(lo)) throw new Error("Place has no location");
      var dn = place.displayName;
      return {
        lat: la,
        lon: lo,
        label: (dn && (dn.text || dn)) || place.formattedAddress || placeId || "Place",
        sub: place.formattedAddress || ""
      };
    });
  });
}

function placesTextSearchNew(q) {
  if (!(google.maps.importLibrary)) return Promise.reject(new Error("importLibrary missing"));
  return google.maps.importLibrary("places").then(function (lib) {
    var Place = lib.Place;
    if (!Place || !Place.searchByText) throw new Error("Place.searchByText unavailable");
    var req = {
      textQuery: q,
      fields: ["displayName", "formattedAddress", "location", "id"],
      maxResultCount: 6
    };
    var bias = searchBiasPos();
    if (bias) {
      req.locationBias = { lat: bias.lat, lng: bias.lon };
    }
    return Place.searchByText(req).then(function (res) {
      var places = (res && res.places) || [];
      if (!places.length) throw new Error("No Places text results");
      return places.map(function (p) {
        var loc = p.location;
        var la = loc ? (typeof loc.lat === "function" ? loc.lat() : loc.lat) : NaN;
        var lo = loc ? (typeof loc.lng === "function" ? loc.lng() : loc.lng) : NaN;
        var dn = p.displayName;
        return {
          lat: la,
          lon: lo,
          placeId: p.id,
          label: (dn && (dn.text || dn)) || p.formattedAddress || q,
          sub: p.formattedAddress || "Google Maps"
        };
      }).filter(function (h) { return isFinite(h.lat) && isFinite(h.lon); });
    });
  });
}

function withTimeout(promise, ms, label) {
  return new Promise(function (resolve, reject) {
    var settled = false;
    var timer = setTimeout(function () {
      if (settled) return;
      settled = true;
      reject(new Error("timeout " + (label || "request")));
    }, ms);
    promise.then(function (v) {
      if (settled) return;
      settled = true;
      clearTimeout(timer);
      resolve(v);
    }, function (err) {
      if (settled) return;
      settled = true;
      clearTimeout(timer);
      reject(err);
    });
  });
}

function searchDestinationGoogle(q) {
  // New Places first (what new Cloud projects can enable), then text search, then geocode.
  // If Places is permission-denied, skip further Google calls — OSM fallback is faster.
  return placesAutocompleteGoogle(q)
    .catch(function (e1) {
      lastGooglePlacesError = (e1 && e1.message) || String(e1);
      if (/REQUEST_DENIED|PERMISSION_DENIED/i.test(lastGooglePlacesError)) {
        return Promise.reject(e1);
      }
      return placesTextSearchNew(q);
    })
    .catch(function (e2) {
      lastGooglePlacesError = (e2 && e2.message) || lastGooglePlacesError || String(e2);
      if (/REQUEST_DENIED|PERMISSION_DENIED/i.test(lastGooglePlacesError)) {
        return Promise.reject(e2);
      }
      return geocodeGoogle(q);
    });
}

/** General place search (ports, cities, addresses) — not CNG stations. */
function searchDestination(q) {
  q = String(q || "").trim();
  if (q.length < 2) return Promise.resolve([]);
  lastGooglePlacesError = "";
  // Always have OSM ready — Maps JS can load while Places/Geocoding are denied on the same key.
  var osmP = geocodeOpenStreet(q);
  if (googlePlacesBlocked || !getMapsKey()) {
    return osmP;
  }
  return withTimeout(
    ensureGoogleMaps().then(function () { return searchDestinationGoogle(q); }),
    4000,
    "google-places"
  ).then(function (hits) {
    if (hits && hits.length) return hits;
    return osmP;
  }).catch(function (err) {
    lastGooglePlacesError = lastGooglePlacesError || ((err && err.message) || String(err));
    if (/REQUEST_DENIED|PERMISSION_DENIED/i.test(lastGooglePlacesError)) {
      googlePlacesBlocked = true;
    }
    return osmP;
  });
}

function resolvePlaceFromField(kind) {
  var ui = placeUi(kind);
  var selected = getSelectedPlace(kind);
  if (selected && isFinite(selected.lat) && isFinite(selected.lon)) {
    return Promise.resolve(selected);
  }
  var q = (document.getElementById(ui.queryId) && document.getElementById(ui.queryId).value) || "";
  q = q.trim();
  if (q.length < 2) {
    return Promise.reject(new Error(
      kind === "start"
        ? "Search a start point first, or Use Location."
        : "Search a destination first (e.g. Bari port)."
    ));
  }
  return searchDestination(q).then(function (hits) {
    if (!hits.length) throw new Error("No places found for “" + q + "”.");
    if (hits.length === 1) return pickPlaceHit(kind, hits[0]);
    showPlaceResults(kind, hits);
    throw new Error("Pick a " + ui.noun + " from the matches, then tap CNG along route.");
  });
}

function resolveDestination() {
  return resolvePlaceFromField("dest");
}

function gpsOriginOnce() {
  return new Promise(function (resolve, reject) {
    if (!navigator.geolocation) {
      reject(new Error("No GPS — search a start point, or Use Location / Enter Coords."));
      return;
    }
    setStatus("Getting GPS for route start…");
    navigator.geolocation.getCurrentPosition(
      function (p) {
        resolve({ lat: p.coords.latitude, lon: p.coords.longitude, label: "Current location" });
      },
      function () {
        reject(new Error("GPS failed — search a start point, or Use Location / Enter Coords."));
      },
      { enableHighAccuracy: true, timeout: 20000, maximumAge: 15000 }
    );
  });
}

function startUseGpsOn() {
  var el = document.getElementById("startUseGps");
  return !!(el && el.checked);
}

function setStartGpsMode(on) {
  var box = document.getElementById("startUseGps");
  var input = document.getElementById("startQuery");
  var btn = document.getElementById("startSearchBtn");
  if (box) box.checked = !!on;
  if (input) input.disabled = !!on;
  if (btn) btn.disabled = !!on;
  if (on) {
    showPlaceResults("start", []);
    if (input) input.value = "";
  }
}

function resolveOrigin() {
  if (startUseGpsOn()) {
    return gpsOriginOnce().then(function (o) {
      o.fromGps = true;
      setSelectedStart(o);
      lastPos = { lat: o.lat, lon: o.lon, label: o.label };
      return o;
    });
  }
  if (selectedStart && isFinite(selectedStart.lat) && isFinite(selectedStart.lon)) {
    return Promise.resolve(selectedStart);
  }
  var q = (document.getElementById("startQuery") && document.getElementById("startQuery").value) || "";
  q = q.trim();
  if (q.length >= 2) return resolvePlaceFromField("start");
  if (lastPos && isFinite(lastPos.lat) && isFinite(lastPos.lon)) {
    return Promise.resolve({
      lat: lastPos.lat,
      lon: lastPos.lon,
      label: (lastPos.label) || "Current position"
    });
  }
  return gpsOriginOnce();
}

function runAlongRoute(origin, dest) {
  var cng = +document.getElementById("cngKm").value;
  var petrol = +document.getElementById("petrolKm").value;
  var reserve = +document.getElementById("reserve").value;
  var prefer = document.getElementById("mode").value === "highway";
  var corridor = +document.getElementById("corridorKm").value || CORRIDOR_DEFAULT_KM;
  var speed = +document.getElementById("avgSpeed").value || 110;
  var fullTrip = !!(document.getElementById("planFullTrip") && document.getElementById("planFullTrip").checked);
  var requireOpen = document.getElementById("openOnly") && document.getElementById("openOnly").value === "1";
  var destLabel = dest.label || (dest.lat.toFixed(3) + ", " + dest.lon.toFixed(3));
  setStatus("Routing → " + destLabel + "…");
  return fetchDrivingRoute(origin, dest).then(function (route) {
    lastRoute = {
      origin: origin,
      dest: dest,
      path: route.path,
      distanceKm: route.distanceKm,
      engine: route.engine
    };
    lastPos = origin;
    selectedStationKey = null;
    var list;
    if (fullTrip) {
      var plan = planFullItinerary(
        origin, dest, route.path, route.distanceKm, corridor,
        cng, petrol, reserve, prefer, speed, requireOpen
      );
      lastItinerary = plan;
      ensureItineraryAutoSnapshot(plan);
      list = plan.stops;
      lastList = list;
      showNextHop(buildFullItineraryHtml(plan, dest));
      scrollHopIntoView();
      var status = route.engine + " · full trip · route ~" + route.distanceKm.toFixed(0) +
        " km · " + plan.stops.length + " stop" + (plan.stops.length === 1 ? "" : "s") +
        " · " + plan.corridorCount + " CNG in corridor";
      if (plan.destReachable) status += " · destination reachable";
      else status += " · gap — cannot reach destination";
      setStatus(status);
    } else {
      lastItinerary = null;
      list = rankStationsAlongRoute(
        origin, route.path, route.distanceKm, corridor, cng, petrol, reserve, prefer
      );
      lastList = list;
      showNextHop("");
      var openN = list.filter(function (r) { return stationOpenAt(r.s, new Date()).open === true; }).length;
      setStatus(route.engine + " · route ~" + route.distanceKm.toFixed(0) + " km · corridor ±" +
        corridor + " km · " + list.length + " CNG on path · ~" + openN + " open now");
    }
    render(list);
    renderMap(origin, list);
    pendingMapCenter = null;
    showSearchHere(false);
    return list;
  });
}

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
  if (lastRoute && lastItinerary && lastItinerary.stops && lastItinerary.stops.length) {
    a.href = itineraryMapsUrl(lastRoute.origin, lastItinerary.stops, lastRoute.dest);
    a.textContent = "Open full trip in Maps";
  } else {
    a.href = multiMapsUrl(pos, list);
    a.textContent = "Open in Maps";
  }
}

function clearLeaflet() {
  if (leafletLayer) {
    leafletLayer.clearLayers();
  }
}
function drawRouteOnLeaflet(path) {
  if (!leafletLayer || !path || path.length < 2) return;
  var latlngs = path.map(function (p) { return [p.lat, p.lon]; });
  L.polyline(latlngs, { color: "#007AFF", weight: 4, opacity: 0.85 }).addTo(leafletLayer);
}
function drawRouteOnGoogle(path) {
  if (googleRouteLine) {
    googleRouteLine.setMap(null);
    googleRouteLine = null;
  }
  if (!googleMap || !path || path.length < 2) return;
  googleRouteLine = new google.maps.Polyline({
    path: path.map(function (p) { return { lat: p.lat, lng: p.lon }; }),
    geodesic: true,
    strokeColor: "#007AFF",
    strokeOpacity: 0.9,
    strokeWeight: 4,
    map: googleMap
  });
}
function leafletReady() {
  return typeof L !== "undefined" && L && L.map;
}
function ensureLeaflet() {
  if (!leafletReady()) throw new Error("Leaflet failed to load");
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
  if (!leafletReady()) {
    showMapCard();
    updateMapMeta("Map library unavailable — trip list still works", pos, list);
    setStatus("OpenStreetMap/Leaflet failed to load — trip plan is still updated.");
    return;
  }
  showMapCard();
  showSearchHere(false);
  var map = ensureLeaflet();
  clearLeaflet();
  var bounds = [];
  if (lastRoute && lastRoute.path) {
    drawRouteOnLeaflet(lastRoute.path);
    bounds.push([lastRoute.dest.lat, lastRoute.dest.lon]);
  }
  var youIcon = L.divIcon({ className: "", html: pinHtml("●", "you"), iconSize: [28, 28], iconAnchor: [14, 14] });
  L.marker([pos.lat, pos.lon], { icon: youIcon, title: "You" })
    .bindPopup("<strong>Your position</strong>")
    .addTo(leafletLayer);
  bounds.push([pos.lat, pos.lon]);
  if (lastRoute && lastRoute.dest) {
    var destIcon = L.divIcon({ className: "", html: pinHtml("⚑", "you"), iconSize: [28, 28], iconAnchor: [14, 14] });
    L.marker([lastRoute.dest.lat, lastRoute.dest.lon], { icon: destIcon, title: "Destination" })
      .bindPopup("<strong>Destination</strong>")
      .addTo(leafletLayer);
  }
  list.forEach(function (r, i) {
    var icon = L.divIcon({
      className: "",
      html: pinHtml(String(i + 1), pinKind(r)),
      iconSize: [28, 28],
      iconAnchor: [14, 28]
    });
    var s = r.s;
    var hwyLabel = tollLabel(s);
    var stopUrl = lastRoute ? addStopMapsUrl(lastRoute.origin, s, lastRoute.dest) : mapsUrl(s);
    var html = "<strong>" + (i + 1) + ". " + stationHeading(s) + "</strong><br>" +
      esc(s.street || "") + "<br>CNG " + esc(s.price || "—") +
      "<br>" + (r.alongKm != null ? ("Along " + r.alongKm.toFixed(0) + " km") : (r.d.toFixed(0) + " km")) +
      " · " + esc(hwyLabel) +
      (s.miseHighway ? "<br>" + esc(s.miseHighway) : "") +
      "<br>" + (r.fuel === "cng" ? "CNG only" : "needs petrol bridge") +
      '<br><a href="' + stopUrl + '" target="_blank" rel="noopener">' +
      (lastRoute ? "Add stop in Maps" : "Directions") + "</a>";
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
  updateMapMeta(lastRoute ? ("Route · " + lastRoute.engine + " · green = ADS") : "Green = no casello · Orange = exit+reenter toll", pos, list);
}

function clearGoogleMarkers() {
  googleMarkers.forEach(function (m) { m.setMap(null); });
  googleMarkers = [];
}
function googleMapOptions(pos) {
  var dark = window.matchMedia("(prefers-color-scheme: dark)").matches;
  var opts = {
    mapTypeControl: false,
    streetViewControl: false,
    fullscreenControl: false, // fullscreen is awkward in iOS Safari
    keyboardShortcuts: false,
    clickableIcons: false,
    gestureHandling: "greedy",
    zoom: 10,
    center: { lat: pos.lat, lng: pos.lon },
    // No custom styles — sparse dark styles looked broken on zoomed-out Europe
    styles: null
  };
  // Prefer native color scheme when the Maps JS build supports it
  if (google.maps.ColorScheme) {
    opts.colorScheme = dark ? google.maps.ColorScheme.DARK : google.maps.ColorScheme.LIGHT;
  }
  return opts;
}

function refreshGoogleMapSize(bounds) {
  if (!googleMap) return;
  withQuietMapMove(function () {
    google.maps.event.trigger(googleMap, "resize");
    if (bounds && !bounds.isEmpty()) {
      googleMap.fitBounds(bounds, {
        top: 36, right: 28, bottom: 36, left: 28
      });
      // Avoid over-zoomed empty ocean; keep continent readable on phone
      var z = googleMap.getZoom();
      if (typeof z === "number" && z > 8 && lastRoute && lastRoute.distanceKm > 800) {
        googleMap.setZoom(6);
      }
    }
  });
}

function renderGoogle(pos, list) {
  showMapCard();
  showSearchHere(false);
  var mapEl = document.getElementById("map");
  if (!googleMap) {
    googleMap = new google.maps.Map(mapEl, googleMapOptions(pos));
  } else {
    googleMap.setOptions(googleMapOptions(pos));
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
    window.addEventListener("orientationchange", function () {
      setTimeout(function () { refreshGoogleMapSize(null); }, 350);
    });
    window.addEventListener("resize", function () {
      if (googleMap) google.maps.event.trigger(googleMap, "resize");
    });
  }
  clearGoogleMarkers();
  if (lastRoute && lastRoute.path) drawRouteOnGoogle(lastRoute.path);
  else drawRouteOnGoogle(null);
  var bounds = new google.maps.LatLngBounds();
  if (lastRoute && lastRoute.dest) {
    var destM = new google.maps.Marker({
      position: { lat: lastRoute.dest.lat, lng: lastRoute.dest.lon },
      map: googleMap,
      title: "Destination",
      label: { text: "⚑", color: "#041018", fontWeight: "700" }
    });
    googleMarkers.push(destM);
    bounds.extend(destM.getPosition());
  }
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
      content: "<div style='color:#111;max-width:240px'><strong>" + (i + 1) + ". " + stationHeading(s) +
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
  // Double rAF + short delay: iOS Safari needs layout settled before resize/fitBounds
  requestAnimationFrame(function () {
    requestAnimationFrame(function () {
      refreshGoogleMapSize(bounds);
      setTimeout(function () { refreshGoogleMapSize(bounds); }, 250);
    });
  });
  updateMapMeta(
    lastRoute
      ? ("Google · " + lastRoute.engine + " · green = ADS")
      : "Google · green = ADS no casello · orange = exit+reenter",
    pos,
    list
  );
}

var googleMapsLoadWaiters = [];
function loadGoogleMaps(key, cb) {
  if (window.google && google.maps) { cb(null); return; }
  googleMapsLoadWaiters.push(cb || function () {});
  if (googleMapsLoading) return;
  googleMapsLoading = true;
  var s = document.createElement("script");
  s.src = "https://maps.googleapis.com/maps/api/js?key=" + encodeURIComponent(key) + "&libraries=places";
  s.async = true;
  s.onload = function () {
    googleMapsLoading = false;
    var waiters = googleMapsLoadWaiters.splice(0, googleMapsLoadWaiters.length);
    waiters.forEach(function (fn) { try { fn(null); } catch (e) {} });
  };
  s.onerror = function () {
    googleMapsLoading = false;
    var waiters = googleMapsLoadWaiters.splice(0, googleMapsLoadWaiters.length);
    waiters.forEach(function (fn) { try { fn(new Error("Google Maps failed to load")); } catch (e) {} });
  };
  document.head.appendChild(s);
}

function ensureGoogleMaps() {
  if (window.google && google.maps) return Promise.resolve();
  var key = getMapsKey();
  if (!key) return Promise.reject(new Error("No Google Maps key — save one for place search, or results fall back to OpenStreetMap."));
  return new Promise(function (resolve, reject) {
    loadGoogleMaps(key, function (err) {
      if (err || !(window.google && google.maps)) reject(err || new Error("Google Maps failed to load"));
      else resolve();
    });
  });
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
  lastList = list;
  lastRoute = null; // radius search — clear along-route mode
  lastItinerary = null;
  selectedStationKey = null;
  showNextHop("");
  var openN = list.filter(function (r) { return stationOpenAt(r.s, new Date()).open === true; }).length;
  setStatus("From " + pos.lat.toFixed(4) + ", " + pos.lon.toFixed(4) + " · " + list.length + " options · ~" + openN + " open now");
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
(function initPlaceSearchFields() {
  function wire(kind) {
    var ui = placeUi(kind);
    var input = document.getElementById(ui.queryId);
    var searchBtn = document.getElementById(ui.searchBtnId);
    var form = input && input.closest ? input.closest("form") : null;
    if (!input) return;
    function runPlaceSearch(q) {
      setStatus("Searching “" + q + "”…");
      return searchDestination(q).then(function (hits) {
        if (!hits.length) {
          setStatus("No places found for “" + q + "”.");
          showPlaceResults(kind, []);
          return;
        }
        var note = "";
        if (/REQUEST_DENIED|PERMISSION_DENIED/i.test(lastGooglePlacesError)) {
          note = " · Google Places denied on key — using OpenStreetMap";
        }
        if (hits.length === 1) {
          return pickPlaceHit(kind, hits[0]).then(function () {
            if (note) setStatus((document.getElementById("status").textContent || "") + note);
          });
        }
        showPlaceResults(kind, hits);
        setStatus("Pick a " + ui.noun + " match" + note + ".");
      }).catch(function (err) {
        setStatus((err && err.message) || (ui.noun + " search failed."));
      });
    }
    function triggerSearch() {
      var q = input.value.trim();
      if (q.length < 2) {
        setStatus("Type a " + ui.noun + " first.");
        return;
      }
      runPlaceSearch(q);
    }
    // Typing only clears selection — search runs on Enter / iOS Search / Search button
    input.addEventListener("input", function () {
      if (kind === "start") setStartGpsMode(false);
      setSelectedPlace(kind, null);
      showPlaceResults(kind, []);
    });
    input.addEventListener("keydown", function (e) {
      if (e.key !== "Enter") return;
      e.preventDefault();
      triggerSearch();
    });
    // iPhone keyboard "Search" fires this (not always keydown Enter)
    input.addEventListener("search", function (e) {
      e.preventDefault();
      triggerSearch();
    });
    // Form submit covers Enter / Search key + the Search button (type=submit)
    if (form) {
      form.addEventListener("submit", function (e) {
        e.preventDefault();
        triggerSearch();
      });
    } else if (searchBtn) {
      searchBtn.addEventListener("click", function () {
        triggerSearch();
      });
    }
  }
  wire("start");
  wire("dest");
  var gpsBox = document.getElementById("startUseGps");
  if (gpsBox) {
    gpsBox.addEventListener("change", function () {
      if (gpsBox.checked) {
        setStartGpsMode(true);
        setSelectedStart(null);
        setStatus("Getting current location…");
        gpsOriginOnce().then(function (o) {
          if (!startUseGpsOn()) return;
          o.fromGps = true;
          setSelectedStart(o);
          lastPos = { lat: o.lat, lon: o.lon, label: o.label };
          setStatus("Start · Current location");
        }).catch(function (err) {
          setStartGpsMode(false);
          setStatus((err && err.message) || "GPS failed.");
        });
      } else {
        setStartGpsMode(false);
        if (selectedStart && selectedStart.fromGps) setSelectedStart(null);
        setStatus("Start point: search a place, or tick Use current location.");
      }
    });
  }
})();

document.getElementById("routeAlongBtn").onclick = function () {
  resolveOrigin().then(function (origin) {
    return resolveDestination().then(function (dest) {
      return runAlongRoute(origin, dest);
    });
  }).catch(function (err) {
    setStatus((err && err.message) || "Along-route search failed.");
  });
};
["cngKm", "petrolKm", "reserve", "mode", "avgSpeed", "openOnly", "corridorKm", "planFullTrip"].forEach(function (id) {
  var el = document.getElementById(id);
  if (!el) return;
  el.addEventListener("change", function () {
    // Plan full trip is only a flag for the next “CNG along route” tap — never auto-run
    if (id === "planFullTrip") return;
    if (!lastPos) return;
    var fullOn = !!(document.getElementById("planFullTrip") && document.getElementById("planFullTrip").checked);
    // Re-route when an along-route plan is active and inputs that affect it change
    var rerouteIds = { cngKm: 1, petrolKm: 1, reserve: 1, mode: 1, corridorKm: 1 };
    if (lastRoute && lastRoute.dest) {
      if (rerouteIds[id] || (fullOn && lastItinerary && (id === "avgSpeed" || id === "openOnly"))) {
        runAlongRoute(lastPos, lastRoute.dest).catch(function (err) {
          setStatus((err && err.message) || "Along-route refresh failed.");
        });
        return;
      }
    }
    if (id === "openOnly" || id === "avgSpeed") {
      render(lastList);
      if (selectedStationKey) {
        for (var i = 0; i < lastList.length; i++) {
          if (stationKey(lastList[i].s) === selectedStationKey) { selectStation(i); break; }
        }
      }
      return;
    }
    run(lastPos);
  });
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

(function initRangeStorage() {
  var RANGE_IDS = ["cngKm", "petrolKm", "mode", "reserve", "avgSpeed", "openOnly"];
  var RANGE_OPEN_STORAGE = "cngPlanner.rangeOpen";
  var panel = document.getElementById("rangePanel");
  function defaultRange() {
    var d = (META && META.defaults) || {};
    return {
      cngKm: d.cngKmFull != null ? d.cngKmFull : 400,
      petrolKm: d.petrolKmFull != null ? d.petrolKmFull : 120,
      mode: "nearest",
      reserve: d.reservePct != null ? d.reservePct : 5,
      avgSpeed: 110,
      openOnly: "0"
    };
  }
  function readRangeFromDom() {
    var o = {};
    RANGE_IDS.forEach(function (id) {
      var el = document.getElementById(id);
      if (el) o[id] = el.value;
    });
    return o;
  }
  function applyRange(o) {
    if (!o || typeof o !== "object") return;
    RANGE_IDS.forEach(function (id) {
      if (o[id] == null) return;
      var el = document.getElementById(id);
      if (el) el.value = String(o[id]);
    });
  }
  function saveRange() {
    try {
      localStorage.setItem(RANGE_STORAGE, JSON.stringify(readRangeFromDom()));
      return true;
    } catch (e) {
      return false;
    }
  }
  function loadRange() {
    try {
      var raw = localStorage.getItem(RANGE_STORAGE);
      if (!raw) return false;
      applyRange(JSON.parse(raw));
      return true;
    } catch (e) {
      return false;
    }
  }
  function savePanelOpen() {
    if (!panel) return;
    try {
      localStorage.setItem(RANGE_OPEN_STORAGE, panel.open ? "1" : "0");
    } catch (e) {}
  }
  function loadPanelOpen() {
    if (!panel) return;
    try {
      var v = localStorage.getItem(RANGE_OPEN_STORAGE);
      if (v === null) {
        panel.open = false;
        return;
      }
      panel.open = v === "1";
    } catch (e) {
      panel.open = false;
    }
  }
  loadRange();
  loadPanelOpen();
  if (panel) {
    panel.addEventListener("toggle", savePanelOpen);
  }
  var saveBtn = document.getElementById("saveRangeBtn");
  var clearBtn = document.getElementById("clearRangeBtn");
  if (saveBtn) {
    saveBtn.onclick = function () {
      if (saveRange()) setStatus("Range settings saved in this browser.");
      else setStatus("Could not save range settings.");
    };
  }
  if (clearBtn) {
    clearBtn.onclick = function () {
      try { localStorage.removeItem(RANGE_STORAGE); } catch (e) {}
      applyRange(defaultRange());
      setStatus("Range reset to defaults.");
      if (lastPos) {
        if (lastRoute && lastRoute.dest) {
          runAlongRoute(lastPos, lastRoute.dest).catch(function () { run(lastPos); });
        } else run(lastPos);
      }
    };
  }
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
assert "runAlongRoute" in html
assert "rankStationsAlongRoute" in html
assert "planFullItinerary" in html
assert "planFullTrip" in html
assert "corridorStationsSorted" in html
assert "priceDealForStop" in html
assert "openAlt.open === false" in html
assert "proj.offKm > corridorKm" in html
assert "advice deal" in html
assert "Use cheaper stop" in html
assert "Use auto stop" in html
assert "deal-text" in html
assert "use-alt" in html
assert "altUsedOnOtherStop" in html
assert "applyItineraryStopOverride" in html
assert "buildUserPickStopRow" in html
assert "cngUseCheaperStop" in html
assert "cngRevertStop" in html
assert "overrideFeedback" in html
assert "planFullItineraryFromAlong" in html
assert 'closest("button.use-alt")' in html
assert "Use cheaper stop" in html
assert "{ userPick: true }" in html
assert "leafletReady" in html
assert "sha256-20nQCchB9co0qIjJZRGuk2/Z9VM+kNiyxNV1lvTlZBo=" in html
assert "stationHeading" in html
assert "stationBrand" in html
assert "Add stop in Maps" in html
assert "destQuery" in html
assert "startQuery" in html
assert "startUseGps" in html
assert "RANGE_STORAGE" in html
assert "cngPlanner.rangeOpen" in html
assert "rangePanel" in html
assert 'id="rangePanel">' in html
assert "searchDestination" in html
assert 'id="destLat"' not in html
print("HTML sanity OK")
