/**
 * index.js – Unified entry point
 * Manages the 2D ↔ 3D switch and the shared TLE / update loop.
 */

import { loadAllTLEs, clearTLECache } from "./satellites.js";
import {
  initMap2D, destroyMap2D,
  updateSat2D, drawGroundTrack2D, updateGPS2D,
  focusSat2D, buildGPSGrid,
} from "./map2d.js";
import {
  initScene3D, destroyScene3D,
  updateSat3D, buildOrbitLine3D,
  focusSat3D,
  set3DAutoRotate, set3DShowTracks, set3DShowAtmo, set3DShowStars,
} from "./scene3d.js";

// ── State ─────────────────────────────────────────────────
let tleData  = null;
let mode     = "2d";   // "2d" | "3d"
let tickTimer = null;

// ── DOM helpers ───────────────────────────────────────────
const $ = (id) => document.getElementById(id);

function setStatus(msg) { $("status-msg").textContent = msg; }

function updateSidebarCard(key, pos) {
  if (!pos) return;
  const { lat, lon, alt, velocity } = pos;
  $(`${key}-lat`).textContent = lat.toFixed(2) + "°";
  $(`${key}-lon`).textContent = lon.toFixed(2) + "°";
  $(`${key}-alt`).textContent = alt.toFixed(0);
  $(`${key}-vel`).textContent = velocity.toFixed(2);
}

// ── UTC clock ─────────────────────────────────────────────
function startClock() {
  setInterval(() => {
    const el = $("utc-clock");
    if (el) el.textContent = "UTC " + new Date().toUTCString().slice(17, 25);
  }, 1000);
}

// ── 2D → init & first draw ───────────────────────────────
function boot2D() {
  initMap2D("map2d");
  if (!tleData) return;
  drawGroundTrack2D("iss", tleData.iss[0]);
  drawGroundTrack2D("hst", tleData.hst[0]);
  tick2D();
}

function tick2D() {
  if (!tleData || mode !== "2d") return;
  const issPos = updateSat2D("iss", tleData.iss[0]);
  const hstPos = updateSat2D("hst", tleData.hst[0]);
  updateSidebarCard("iss", issPos);
  updateSidebarCard("hst", hstPos);
  if (tleData.gps.length) updateGPS2D(tleData.gps);
}

// ── 3D → init & first draw ───────────────────────────────
function boot3D() {
  initScene3D("canvas3d");
  if (!tleData) return;
  buildOrbitLine3D("iss", tleData.iss[0], 92);
  buildOrbitLine3D("hst", tleData.hst[0], 97);
  tick3D();
}

function tick3D() {
  if (!tleData || mode !== "3d") return;
  const issPos = updateSat3D("iss", tleData.iss[0]);
  const hstPos = updateSat3D("hst", tleData.hst[0]);
  updateSidebarCard("iss", issPos);
  updateSidebarCard("hst", hstPos);
}

// ── Unified tick (every 5 s) ──────────────────────────────
function tick() {
  if (mode === "2d") tick2D();
  else               tick3D();
}

// ── TLE fetch ─────────────────────────────────────────────
async function fetchAndInit() {
  setStatus("Fetching TLE data…");
  try {
    tleData = await loadAllTLEs({ includeGPS: mode === "2d" });

    if (mode === "2d") {
      buildGPSGrid(tleData.gps);
      drawGroundTrack2D("iss", tleData.iss[0]);
      drawGroundTrack2D("hst", tleData.hst[0]);
    } else {
      buildOrbitLine3D("iss", tleData.iss[0], 92);
      buildOrbitLine3D("hst", tleData.hst[0], 97);
    }
    setStatus("Live · updates every 5 s");
    tick();
  } catch (err) {
    console.error(err);
    setStatus("TLE fetch failed – retrying in 60 s");
    setTimeout(fetchAndInit, 60_000);
  }
}

// ── Mode switch ───────────────────────────────────────────
function switchTo(newMode) {
  if (newMode === mode) return;
  mode = newMode;

  const wrap2d  = $("wrap-2d");
  const wrap3d  = $("wrap-3d");
  const btn3d   = $("btn-3d");
  const btn2d   = $("btn-2d");
  const ctrl3d  = $("controls-3d");
  const gpsSection = $("gps-section");

  if (mode === "3d") {
    // Hide 2D, show 3D
    destroyMap2D();
    wrap2d.style.display  = "none";
    wrap3d.style.display  = "block";
    btn3d.classList.add("active");
    btn2d.classList.remove("active");
    if (ctrl3d)    ctrl3d.style.display    = "block";
    if (gpsSection) gpsSection.style.display = "none";

    boot3D();
  } else {
    // Hide 3D, show 2D
    destroyScene3D();
    wrap3d.style.display  = "none";
    wrap2d.style.display  = "block";
    btn2d.classList.add("active");
    btn3d.classList.remove("active");
    if (ctrl3d)    ctrl3d.style.display    = "none";
    if (gpsSection) gpsSection.style.display = "";

    // Re-fetch GPS for 2D
    clearTLECache();
    fetchAndInit().then(r => {});
    boot2D();
  }
}

// ── 3D toggles ────────────────────────────────────────────
function setup3DToggles() {
  function mkToggle(btnId, initState, cb) {
    let state = initState;
    const btn = $(btnId);
    if (!btn) return;
    btn.addEventListener("click", () => {
      state = !state;
      btn.classList.toggle("on", state);
      btn.textContent = state ? "ON" : "OFF";
      cb(state);
    });
  }
  mkToggle("btn-tracks",  true,  set3DShowTracks);
  mkToggle("btn-rotate",  true,  set3DAutoRotate);
  mkToggle("btn-atmo",    true,  set3DShowAtmo);
  mkToggle("btn-stars",   true,  set3DShowStars);
}

// ── Card clicks ───────────────────────────────────────────
function bindCardClicks() {
  $("card-iss").addEventListener("click", () => {
    if (mode === "2d") focusSat2D("iss"); else focusSat3D("iss");
    $("card-iss").classList.add("active");
    $("card-hst").classList.remove("active");
  });
  $("card-hst").addEventListener("click", () => {
    if (mode === "2d") focusSat2D("hst"); else focusSat3D("hst");
    $("card-hst").classList.add("active");
    $("card-iss").classList.remove("active");
  });
}

// ── Boot ──────────────────────────────────────────────────
document.addEventListener("DOMContentLoaded", () => {
  startClock();
  setup3DToggles();
  bindCardClicks();

  // View switch buttons
  $("btn-2d").addEventListener("click", () => switchTo("2d"));
  $("btn-3d").addEventListener("click", () => switchTo("3d"));

  // Start in 2D
  boot2D();
  fetchAndInit();

  // Periodic tick
  setInterval(tick, 5_000);

  // TLE refresh every 30 min
  setInterval(() => { clearTLECache(); fetchAndInit(); }, 30 * 60_000);
});
