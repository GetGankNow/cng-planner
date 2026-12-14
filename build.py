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
<meta name="theme-color" content="#0b3d2e" />
<title>Leon TGI · CNG Planner</title>
<link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css" integrity="sha256-p4NxAoJBhIIN+hmNHrzRCf9tD/miZyoHS5obTRR9BMY=" crossorigin="" />
<style>
:root{
  --bg:#0c1410; --card:#142019; --ink:#e8f2ea; --muted:#8aa894;
  --acc:#3dd68c; --warn:#f0b429; --line:#24352b;
  --safe:env(safe-area-inset-bottom,0px);
}
*{box-sizing:border-box;-webkit-tap-highlight-color:transparent}
html,body{margin:0;padding:0;background:var(--bg);color:var(--ink);
  font:16px/1.4 -apple-system,BlinkMacSystemFont,"SF Pro Text",system-ui,sans-serif}
body{min-height:100dvh;padding:12px 14px calc(18px + var(--safe))}
h1{font-size:1.15rem;margin:4px 0 2px;font-weight:700}
.sub{color:var(--muted);font-size:.82rem;margin:0 0 14px}
.card{background:var(--card);border:1px solid var(--line);border-radius:16px;padding:14px;margin:0 0 12px}
label{display:block;font-size:.75rem;color:var(--muted);margin:0 0 4px;text-transform:uppercase;letter-spacing:.04em}
.row{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin:0 0 10px}
input,select,button{font:inherit}
input[type=number],input[type=password],input[type=text]{
  width:100%;padding:12px;border-radius:12px;border:1px solid var(--line);
  background:#0d1812;color:var(--ink);outline:none}
input:focus,select:focus{border-color:var(--acc)}
select{
  width:100%;padding:12px;border-radius:12px;border:1px solid var(--line);
  background:#0d1812;color:var(--ink)}
.btns{display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-top:8px}
button{appearance:none;border:0;border-radius:12px;padding:13px 12px;font-weight:650}
.primary{background:var(--acc);color:#062016}
.ghost{background:#1a2a20;color:var(--ink);border:1px solid var(--line)}
.pill{display:inline-flex;font-size:.75rem;padding:4px 8px;border-radius:999px;background:#1a2a20;color:var(--muted)}
.pill.ok{color:#062016;background:var(--acc)}
.pill.warn{color:#2a1d00;background:var(--warn)}
#status{font-size:.85rem;color:var(--muted);margin:8px 0 0;min-height:1.2em}
.list{display:flex;flex-direction:column;gap:10px}
.station{display:block;text-decoration:none;color:inherit;background:var(--card);
  border:1px solid var(--line);border-radius:16px;padding:14px}
.station:active{transform:scale(.985)}
.station h2{margin:0 0 6px;font-size:1rem}
.meta{color:var(--muted);font-size:.82rem;margin:0 0 6px}
.price{font-size:.9rem;margin:2px 0 2px;color:var(--acc)}
.petrol{font-size:.85rem;margin:0 0 6px;color:var(--muted)}
.petrol strong{color:var(--ink);font-weight:650}
.tags{display:flex;flex-wrap:wrap;gap:6px;margin:0 0 6px}
.advice{font-size:.88rem;margin:6px 0 0}
#mapCard{display:none;padding:0;overflow:hidden;position:relative}
#mapCard.show{display:block}
#mapWrap{position:relative}
#map{height:min(52vh,420px);width:100%;border-radius:16px 16px 0 0;background:#0d1812}
#searchHereBar{display:none;padding:10px 14px;border-top:1px solid var(--line);background:#101c15}
#searchHereBar.show{display:block}
#searchHereBtn{
  width:100%;border:0;border-radius:12px;padding:12px 14px;font:inherit;font-weight:700;
  background:var(--acc);color:#062016;cursor:pointer}
#mapMeta{display:flex;justify-content:space-between;gap:8px;align-items:center;
  padding:10px 14px;border-top:1px solid var(--line);font-size:.78rem;color:var(--muted)}
#mapMeta a{color:var(--acc)}
.leaflet-container{font:inherit;background:#0d1812}
.pin{
  width:28px;height:28px;border-radius:50% 50% 50% 0;transform:rotate(-45deg);
  border:2px solid #fff;box-shadow:0 2px 6px rgba(0,0,0,.45);
  display:flex;align-items:center;justify-content:center}
.pin span{transform:rotate(45deg);font-size:11px;font-weight:700;color:#062016}
.pin.hwy{background:var(--acc)}
.pin.off{background:#ff8a3d}
.pin.you{background:#4da3ff;border-radius:50%;transform:none}
.pin.you span{transform:none;color:#041018;font-size:10px}
.pill.off{color:#2a1400;background:#ff8a3d}
.gm-style .gm-style-iw-c{border-radius:12px}
details.map-key{margin-top:8px}
details.map-key summary{cursor:pointer;color:var(--muted);font-size:.8rem}
</style>
</head>
<body>
  <h1>Leon TGI · CNG Planner</h1>
  <p class="sub">Green pins = fill without paying a toll exit · Orange = exit + re-enter</p>
  <div class="card">
    <div class="row">
      <div>
        <label for="cngKm">CNG remaining (km)</label>
        <input id="cngKm" type="number" inputmode="decimal" min="0" max="600" step="1" value="370" />
      </div>
      <div>
        <label for="petrolKm">Petrol remaining (km)</label>
        <input id="petrolKm" type="number" inputmode="decimal" min="0" max="200" step="1" value="140" />
      </div>
    </div>
    <div class="row">
      <div>
        <label for="mode">Preference</label>
        <select id="mode">
          <option value="nearest">Nearest reachable</option>
          <option value="highway">Prefer no toll exit (ADS)</option>
        </select>
      </div>
      <div>
        <label for="reserve">Safety reserve %</label>
        <input id="reserve" type="number" inputmode="decimal" min="0" max="30" step="1" value="12" />
      </div>
    </div>
    <div class="btns">
      <button class="primary" id="locBtn" type="button">Use my location</button>
      <button class="ghost" id="manualBtn" type="button">Enter coords</button>
    </div>
    <details class="map-key" id="mapsKeyPanel">
      <summary>Google Maps API key (local only)</summary>
      <div class="row" style="margin-top:8px">
        <div style="grid-column:1/-1">
          <label for="gmapsKey">Maps JavaScript API key</label>
          <input id="gmapsKey" type="password" autocomplete="off" placeholder="Only for opening index.html without the server" />
        </div>
      </div>
      <div class="btns">
        <button class="ghost" id="saveKeyBtn" type="button">Save key</button>
        <button class="ghost" id="clearKeyBtn" type="button">Clear key</button>
      </div>
      <p class="meta" style="margin-top:8px">On the password-protected server the key comes from the backend env — this panel is hidden. Local file open can still paste a key here.</p>
    </details>
    <p id="status"></p>
    <p class="meta" id="logoutRow" style="display:none;margin-top:8px"><a href="/logout" style="color:var(--acc)">Log out</a></p>
  </div>

  <div id="mapCard" class="card">
    <div id="mapWrap">
      <div id="map" role="img" aria-label="Map of reachable CNG stations"></div>
    </div>
    <div id="searchHereBar">
      <button type="button" id="searchHereBtn">Search here</button>
    </div>
    <div id="mapMeta">
      <span id="mapEngine">Map</span>
      <a id="openAllMaps" href="#" target="_blank" rel="noopener">Open in Google Maps</a>
    </div>
  </div>

  <div id="results" class="list"></div>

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
  return noTollExit(r.s) ? "#3dd68c" : "#ff8a3d";
}
function tollLabel(s) {
  return s.tollLabel || (noTollExit(s) ? "No toll exit" : "Exit + re-enter toll");
}
function render(list) {
  const box = document.getElementById("results");
  if (!list.length) {
    box.innerHTML = '<div class="card"><strong>No reachable CNG in range.</strong><p class="meta">Add petrol km, lower reserve, or move closer to the corridor.</p></div>';
    return;
  }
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
      styles: [
        { elementType: "geometry", stylers: [{ color: "#1a2420" }] },
        { elementType: "labels.text.stroke", stylers: [{ color: "#1a2420" }] },
        { elementType: "labels.text.fill", stylers: [{ color: "#8aa894" }] },
        { featureType: "road", elementType: "geometry", stylers: [{ color: "#2a3a30" }] },
        { featureType: "water", elementType: "geometry", stylers: [{ color: "#0c1410" }] }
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
