/**
 * map.js
 * Initialises and manages the Leaflet map and all satellite markers/tracks.
 */

import { propagate, groundTrack } from "./propagate.js";

// ── Constants ────────────────────────────────────────────
const TILE_URL =
  "https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png";

const COLORS = {
  iss: "#00e5ff",
  hst: "#c084fc",
  gps: "#4ade80",
};

const ICONS = { iss: "🛸", hst: "🔭", gps: "📡" };

// ── Internal state ───────────────────────────────────────
let map = null;
const markers = {}; // key → Leaflet marker
const tracks = {};  // key → [Leaflet polyline, ...]

// ── Init ─────────────────────────────────────────────────
export function initMap() {
  map = L.map("map", {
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

  return map;
}

// ── Marker helpers ───────────────────────────────────────
function makeIcon(type) {
  const color = COLORS[type];
  const icon = ICONS[type] || "●";
  return L.divIcon({
    className: "",
    html: `<div class="sat-marker ${type}" title="${type.toUpperCase()}">${icon}</div>`,
    iconSize: [28, 28],
    iconAnchor: [14, 14],
  });
}

// ── Update a single satellite ────────────────────────────
export function updateSatellite(key, tleEntry) {
  const pos = propagate(tleEntry.tle1, tleEntry.tle2);
  if (!pos) return null;

  const { lat, lon, alt, velocity } = pos;

  // Marker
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

// ── Draw ground track for a satellite ───────────────────
export function drawGroundTrack(key, tleEntry) {
  // Clear old track
  if (tracks[key]) {
    tracks[key].forEach((l) => map.removeLayer(l));
  }

  const segments = groundTrack(tleEntry.tle1, tleEntry.tle2, {
    minutesAhead: key === "gps" ? 120 : 90,
    stepSec: key === "gps" ? 120 : 30,
  });

  tracks[key] = segments.map((seg) =>
    L.polyline(seg, {
      color: COLORS[key],
      weight: key === "gps" ? 0.8 : 1.5,
      opacity: key === "gps" ? 0.25 : 0.5,
      dashArray: key === "gps" ? "3 6" : null,
    }).addTo(map)
  );
}

// ── GPS constellation (many dots, lighter treatment) ─────
export function updateGPSConstellation(gpsTLEs) {
  // We show markers for all GPS sats but only draw tracks for a subset
  gpsTLEs.forEach((tle, i) => {
    const key = `gps_${i}`;
    const pos = propagate(tle.tle1, tle.tle2);
    if (!pos) return;

    if (!markers[key]) {
      markers[key] = L.circleMarker([pos.lat, pos.lon], {
        radius: 3,
        color: COLORS.gps,
        fillColor: COLORS.gps,
        fillOpacity: 0.7,
        weight: 0.5,
        opacity: 0.5,
      })
        .addTo(map)
        .bindTooltip(tle.name.trim(), { className: "sat-tooltip", direction: "top" });
    } else {
      markers[key].setLatLng([pos.lat, pos.lon]);
    }
  });
}

// ── Pan map to a satellite ───────────────────────────────
export function focusSatellite(key) {
  if (markers[key]) {
    map.flyTo(markers[key].getLatLng(), 4, { duration: 1.2 });
  }
}