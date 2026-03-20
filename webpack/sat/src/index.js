/**
 * index.js – Entry point
 * Boots the map, loads TLEs, starts the update loop.
 */

import { loadAllTLEs, clearTLECache } from "./satellites.js";
import {
  initMap,
  updateSatellite,
  drawGroundTrack,
  updateGPSConstellation,
  focusSatellite,
} from "./map.js";

// ── DOM helpers ──────────────────────────────────────────
const $ = (id) => document.getElementById(id);

function setStatus(msg) {
  $("status-msg").textContent = msg;
}

function updateSidebarCard(key, pos) {
  if (!pos) return;
  const { lat, lon, alt, velocity } = pos;
  $(`${key}-lat`).textContent = lat.toFixed(3) + "°";
  $(`${key}-lon`).textContent = lon.toFixed(3) + "°";
  $(`${key}-alt`).textContent = alt.toFixed(1);
  $(`${key}-vel`).textContent = velocity.toFixed(2);
}

function buildGPSGrid(gpsTLEs) {
  const grid = $("gps-grid");
  grid.innerHTML = "";
  gpsTLEs.slice(0, 32).forEach((tle, i) => {
    const svn = tle.name.replace("GPS BIIR", "R").replace("GPS BIIRM", "RM")
      .replace("GPS BIIF", "F").replace("GPS III", "G3").trim().slice(0, 5);
    const div = document.createElement("div");
    div.className = "gps-dot active";
    div.id = `gps-dot-${i}`;
    div.innerHTML = `<div class="gps-dot-led"></div><span>${svn}</span>`;
    grid.appendChild(div);
  });
}

// ── UTC clock ────────────────────────────────────────────
function startClock() {
  const el = $("utc-clock");
  setInterval(() => {
    const now = new Date();
    el.textContent = "UTC " + now.toUTCString().slice(17, 25);
  }, 1000);
}

// ── Sidebar card click → focus ───────────────────────────
function bindCardClicks() {
  $("card-iss").addEventListener("click", () => focusSatellite("iss"));
  $("card-hst").addEventListener("click", () => focusSatellite("hst"));
}

// ── Main update loop ─────────────────────────────────────
let tleData = null;
let updateInterval = null;

async function fetchAndInit() {
  setStatus("Fetching TLE data…");
  try {
    tleData = await loadAllTLEs();

    // Build GPS grid dots
    buildGPSGrid(tleData.gps);

    // Draw tracks (expensive; do once per TLE refresh)
    setStatus("Computing ground tracks…");
    drawGroundTrack("iss", tleData.iss[0]);
    drawGroundTrack("hst", tleData.hst[0]);

    setStatus("Updating positions…");
    tick();

    setStatus("Live · updates every 5 s");
  } catch (err) {
    console.error(err);
    setStatus("Error fetching TLE – retrying in 60 s");
    setTimeout(fetchAndInit, 60_000);
  }
}

function tick() {
  if (!tleData) return;

  // ISS
  const issPos = updateSatellite("iss", tleData.iss[0]);
  updateSidebarCard("iss", issPos);

  // Hubble
  const hstPos = updateSatellite("hst", tleData.hst[0]);
  updateSidebarCard("hst", hstPos);

  // GPS constellation (positions only, no sidebar card)
  updateGPSConstellation(tleData.gps);
}

// ── Boot ─────────────────────────────────────────────────
document.addEventListener("DOMContentLoaded", () => {
  startClock();
  initMap();
  bindCardClicks();

  fetchAndInit();

  // Re-run propagation every 5 seconds
  updateInterval = setInterval(tick, 5_000);

  // Refresh TLE data every 30 minutes (clearTLECache forces re-fetch)
  setInterval(() => {
    clearTLECache();
    // Also redraw ground tracks after TLE refresh
    fetchAndInit();
  }, 30 * 60_000);
});