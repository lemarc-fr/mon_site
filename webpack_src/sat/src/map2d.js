/**
 * map2d.js – Leaflet 2D mode
 * Self-contained: init / destroy / update.
 */

import L from "leaflet";
import { propagateNow, groundTrackPoints } from "./propagate.js";

const TILE_URL = "https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png";

const COLORS = { iss: "#00e5ff", hst: "#c084fc", gps: "#4ade80" };
const ICONS  = { iss: "🛸", hst: "🔭", gps: "📡" };

let map     = null;
const markers = {};
const tracks  = {};

// ── Init ─────────────────────────────────────────────────
export function initMap2D(containerId) {
  if (map) return;

  map = L.map(containerId, {
    center: [20, 0],
    zoom: 2,
    minZoom: 2,
    maxZoom: 8,
    zoomControl: true,
  });

  L.tileLayer(TILE_URL, {
    attribution: "© CartoDB",
    subdomains: "abcd",
    maxZoom: 19,
  }).addTo(map);
}

// ── Destroy (called when switching to 3D) ────────────────
export function destroyMap2D() {
  if (!map) return;
  map.remove();
  map = null;
  Object.keys(markers).forEach((k) => delete markers[k]);
  Object.keys(tracks).forEach((k)  => delete tracks[k]);
}

// ── Marker icon ──────────────────────────────────────────
function makeIcon(type) {
  return L.divIcon({
    className: "",
    html: `<div class="sat-marker ${type}">${ICONS[type] || "●"}</div>`,
    iconSize: [28, 28],
    iconAnchor: [14, 14],
  });
}

// ── Update single satellite ──────────────────────────────
export function updateSat2D(key, tleEntry) {
  if (!map) return null;
  const pos = propagateNow(tleEntry.tle1, tleEntry.tle2);
  if (!pos) return null;

  const { lat, lon, alt, velocity } = pos;

  if (!markers[key]) {
    markers[key] = L.marker([lat, lon], { icon: makeIcon(key), zIndexOffset: 1000 })
      .addTo(map)
      .bindTooltip("", {
        permanent: false,
        direction: "top",
        offset: [0, -16],
        className: "sat-tooltip",
      });
  } else {
    markers[key].setLatLng([lat, lon]);
  }
  markers[key].setTooltipContent(
    `${tleEntry.name.trim()}<br>Alt ${alt.toFixed(0)} km | ${velocity.toFixed(2)} km/s`
  );

  return { lat, lon, alt, velocity };
}

// ── Draw ground track ─────────────────────────────────────
export function drawGroundTrack2D(key, tleEntry) {
  if (!map) return;
  if (tracks[key]) tracks[key].forEach((l) => map.removeLayer(l));

  const pts = groundTrackPoints(tleEntry.tle1, tleEntry.tle2, {
    minutesAhead: key === "gps" ? 120 : 90,
    stepSec:      key === "gps" ? 120 : 30,
  });

  // Split on null separators (anti-meridian)
  const segments = [];
  let current = [];
  pts.forEach((p) => {
    if (p === null) { if (current.length) segments.push(current); current = []; }
    else current.push([p.lat, p.lon]);
  });
  if (current.length) segments.push(current);

  tracks[key] = segments.map((seg) =>
    L.polyline(seg, {
      color:     COLORS[key],
      weight:    key === "gps" ? 0.8 : 1.5,
      opacity:   key === "gps" ? 0.25 : 0.5,
      dashArray: key === "gps" ? "3 6" : null,
    }).addTo(map)
  );
}

// ── GPS constellation ────────────────────────────────────
export function updateGPS2D(gpsTLEs) {
  if (!map) return;
  gpsTLEs.forEach((tle, i) => {
    const key = `gps_${i}`;
    const pos = propagateNow(tle.tle1, tle.tle2);
    if (!pos) return;

    if (!markers[key]) {
      markers[key] = L.circleMarker([pos.lat, pos.lon], {
        radius: 3, color: COLORS.gps, fillColor: COLORS.gps,
        fillOpacity: 0.7, weight: 0.5, opacity: 0.5,
      })
        .addTo(map)
        .bindTooltip(tle.name.trim(), { className: "sat-tooltip", direction: "top" });
    } else {
      markers[key].setLatLng([pos.lat, pos.lon]);
    }
  });
}

// ── Focus ────────────────────────────────────────────────
export function focusSat2D(key) {
  if (map && markers[key]) map.flyTo(markers[key].getLatLng(), 4, { duration: 1.2 });
}

// ── Build GPS grid sidebar ───────────────────────────────
export function buildGPSGrid(gpsTLEs) {
  const grid = document.getElementById("gps-grid");
  if (!grid) return;
  grid.innerHTML = "";
  gpsTLEs.slice(0, 32).forEach((tle, i) => {
    const svn = tle.name
      .replace("GPS BIIR", "R").replace("GPS BIIRM", "RM")
      .replace("GPS BIIF", "F").replace("GPS III", "G3")
      .trim().slice(0, 5);
    const div = document.createElement("div");
    div.className = "gps-dot active";
    div.id = `gps-dot-${i}`;
    div.innerHTML = `<div class="gps-dot-led"></div><span>${svn}</span>`;
    grid.appendChild(div);
  });
}
