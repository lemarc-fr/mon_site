/**
 * scene3d.js – Three.js 3D mode
 * Self-contained: init / destroy / update.
 */

import * as THREE from "three";
import { propagateNow, groundTrackPoints } from "./propagate.js";

const EARTH_R = 1;
const KM_TO_R = EARTH_R / 6371;
const COLORS  = { iss: 0x00e5ff, hst: 0xc084fc };

// ── Module state ─────────────────────────────────────────
let renderer, camera, scene, animId;
let earth, graticule, atmosphere, starsMesh;
let resizeObserver = null;

const markers     = {};
const orbitMeshes = {};
const nadir       = {};

let rotX = 0, rotY = 0;
let isDragging = false, prevMouse = { x: 0, y: 0 };
let autoRotate    = true;
let showTracks    = true;

// ── Coordinate helper ─────────────────────────────────────
function llh2v3(lat, lon, altKm) {
  const r     = EARTH_R + altKm * KM_TO_R;
  const phi   = THREE.MathUtils.degToRad(lat);
  const theta = THREE.MathUtils.degToRad(lon);
  return new THREE.Vector3(
    r * Math.cos(phi) * Math.sin(theta),
    r * Math.sin(phi),
    r * Math.cos(phi) * Math.cos(theta)
  );
}

// ── Earth canvas texture ──────────────────────────────────
function makeEarthTex() {
  const sz = 1024, c = document.createElement("canvas");
  c.width = sz; c.height = sz / 2;
  const ctx = c.getContext("2d");
  ctx.fillStyle = "#0e2240";
  ctx.fillRect(0, 0, sz, sz / 2);
  ctx.fillStyle = "#1e4a2a";
  [
    [0.18, 0.30, 0.09, 0.14],
    [0.22, 0.58, 0.06, 0.12],
    [0.49, 0.28, 0.04, 0.06],
    [0.50, 0.48, 0.06, 0.14],
    [0.62, 0.30, 0.16, 0.12],
    [0.77, 0.60, 0.06, 0.06],
    [0.50, 0.92, 0.35, 0.06],
  ].forEach(([x, y, rx, ry]) => {
    ctx.beginPath();
    ctx.ellipse(x * sz, y * sz * 2, rx * sz, ry * sz * 2, 0, 0, Math.PI * 2);
    ctx.fill();
  });
  return new THREE.CanvasTexture(c);
}

// ── Graticule ─────────────────────────────────────────────
function buildGraticule() {
  const mat = new THREE.LineBasicMaterial({ color: 0x1a3a5c, transparent: true, opacity: 0.3 });
  const grp = new THREE.Group();
  const R   = EARTH_R + 0.001;
  for (let lat = -75; lat <= 75; lat += 15) {
    const pts = [];
    const phi = THREE.MathUtils.degToRad(lat);
    for (let i = 0; i <= 64; i++) {
      const t = (2 * Math.PI * i) / 64;
      pts.push(new THREE.Vector3(R * Math.cos(phi) * Math.sin(t), R * Math.sin(phi), R * Math.cos(phi) * Math.cos(t)));
    }
    grp.add(new THREE.Line(new THREE.BufferGeometry().setFromPoints(pts), mat));
  }
  for (let lon = 0; lon < 360; lon += 15) {
    const pts   = [];
    const theta = THREE.MathUtils.degToRad(lon);
    for (let i = 0; i <= 64; i++) {
      const phi = Math.PI * (i / 64) - Math.PI / 2;
      pts.push(new THREE.Vector3(R * Math.cos(phi) * Math.sin(theta), R * Math.sin(phi), R * Math.cos(phi) * Math.cos(theta)));
    }
    grp.add(new THREE.Line(new THREE.BufferGeometry().setFromPoints(pts), mat));
  }
  return grp;
}

// ── Stars ─────────────────────────────────────────────────
function buildStars() {
  const verts = [];
  for (let i = 0; i < 5000; i++) {
    const t = Math.random() * 2 * Math.PI, p = Math.acos(2 * Math.random() - 1), r = 80 + Math.random() * 20;
    verts.push(r * Math.sin(p) * Math.cos(t), r * Math.sin(p) * Math.sin(t), r * Math.cos(p));
  }
  const geo = new THREE.BufferGeometry();
  geo.setAttribute("position", new THREE.Float32BufferAttribute(verts, 3));
  return new THREE.Points(geo, new THREE.PointsMaterial({ color: 0xffffff, size: 0.12, sizeAttenuation: true }));
}

// ── Satellite marker ──────────────────────────────────────
function buildMarker(key) {
  const grp    = new THREE.Group();
  const sphere = new THREE.Mesh(
    new THREE.SphereGeometry(0.025, 12, 12),
    new THREE.MeshBasicMaterial({ color: COLORS[key] })
  );
  const ring = new THREE.Mesh(
    new THREE.RingGeometry(0.032, 0.052, 32),
    new THREE.MeshBasicMaterial({ color: COLORS[key], transparent: true, opacity: 0.35, side: THREE.DoubleSide })
  );
  grp.add(sphere, ring);
  scene.add(grp);
  markers[key] = grp;
}

// ── Nadir line ─────────────────────────────────────────────
function buildNadir(key) {
  const dot  = new THREE.Mesh(
    new THREE.SphereGeometry(0.012, 8, 8),
    new THREE.MeshBasicMaterial({ color: COLORS[key], transparent: true, opacity: 0.5 })
  );
  const line = new THREE.Line(
    new THREE.BufferGeometry().setFromPoints([new THREE.Vector3(), new THREE.Vector3()]),
    new THREE.LineBasicMaterial({ color: COLORS[key], transparent: true, opacity: 0.25 })
  );
  scene.add(dot, line);
  nadir[key] = { dot, line };
}

// ── Public: init ──────────────────────────────────────────
export function initScene3D(canvasId) {
  const canvas = document.getElementById(canvasId);
  const wrap   = canvas.parentElement;

  renderer = new THREE.WebGLRenderer({ canvas, antialias: true });
  renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
  renderer.setClearColor(0x000000, 1);
  renderer.setSize(wrap.clientWidth, wrap.clientHeight);

  scene  = new THREE.Scene();
  camera = new THREE.PerspectiveCamera(45, wrap.clientWidth / wrap.clientHeight, 0.1, 1000);
  camera.position.z = 3.5;

  starsMesh = buildStars();
  scene.add(starsMesh);

  earth = new THREE.Mesh(
    new THREE.SphereGeometry(EARTH_R, 64, 64),
    new THREE.MeshPhongMaterial({
      color: 0x1a3a5c, emissive: 0x0a1a2e, specular: 0x224466, shininess: 60,
      map: makeEarthTex(),
    })
  );
  scene.add(earth);

  graticule = buildGraticule();
  scene.add(graticule);

  atmosphere = new THREE.Mesh(
    new THREE.SphereGeometry(EARTH_R * 1.04, 32, 32),
    new THREE.MeshPhongMaterial({ color: 0x4488ff, transparent: true, opacity: 0.12, side: THREE.FrontSide, depthWrite: false })
  );
  scene.add(atmosphere);

  scene.add(new THREE.AmbientLight(0x223344, 0.8));
  const sun = new THREE.DirectionalLight(0xfff8ee, 1.4);
  sun.position.set(5, 3, 5);
  scene.add(sun);

  buildMarker("iss");
  buildMarker("hst");
  buildNadir("iss");
  buildNadir("hst");

  setupInteraction(canvas, wrap);

  resizeObserver = new ResizeObserver(() => {
    if (!renderer) return;
    renderer.setSize(wrap.clientWidth, wrap.clientHeight);
    camera.aspect = wrap.clientWidth / wrap.clientHeight;
    camera.updateProjectionMatrix();
  });
  resizeObserver.observe(wrap);

  renderLoop();
}

// ── Public: destroy (called when switching to 2D) ─────────
export function destroyScene3D() {
  if (resizeObserver) { resizeObserver.disconnect(); resizeObserver = null; }
  if (animId) cancelAnimationFrame(animId);
  animId = null;
  if (renderer) { renderer.dispose(); renderer = null; }
  scene = camera = earth = graticule = atmosphere = starsMesh = null;
  Object.keys(markers).forEach((k) => delete markers[k]);
  Object.keys(orbitMeshes).forEach((k) => delete orbitMeshes[k]);
  Object.keys(nadir).forEach((k) => delete nadir[k]);
  rotX = rotY = 0;
}

// ── Render loop ───────────────────────────────────────────
function renderLoop() {
  animId = requestAnimationFrame(renderLoop);
  if (autoRotate && !isDragging) rotY += 0.001;
  [earth, graticule, atmosphere].forEach((m) => { if (m) { m.rotation.x = rotX; m.rotation.y = rotY; } });
  Object.values(orbitMeshes).forEach((m) => { if (m) { m.rotation.x = rotX; m.rotation.y = rotY; } });
  Object.values(markers).forEach((g) => { if (g?.children[1]) g.children[1].lookAt(camera.position); });
  if (renderer && scene && camera) renderer.render(scene, camera);
}

// ── Public: update satellite ──────────────────────────────
export function updateSat3D(key, tleEntry) {
  if (!scene) return null;
  const pos = propagateNow(tleEntry.tle1, tleEntry.tle2);
  if (!pos) return null;

  const { lat, lon, alt, velocity } = pos;
  const q   = new THREE.Quaternion().setFromEuler(new THREE.Euler(rotX, rotY, 0));
  const wv  = llh2v3(lat, lon, alt).applyQuaternion(q);
  const gv  = llh2v3(lat, lon, 0).applyQuaternion(q);

  if (markers[key]) markers[key].position.copy(wv);
  if (nadir[key]) {
    nadir[key].dot.position.copy(gv);
    nadir[key].line.geometry.setFromPoints([wv, gv]);
    nadir[key].line.geometry.needsUpdate = true;
  }
  return { lat, lon, alt, velocity };
}

// ── Public: build orbit line ──────────────────────────────
export function buildOrbitLine3D(key, tleEntry, minutesAhead = 90) {
  if (!scene) return;
  if (orbitMeshes[key]) scene.remove(orbitMeshes[key]);

  const raw = groundTrackPoints(tleEntry.tle1, tleEntry.tle2, { minutesAhead, stepSec: 60 });
  const pts = raw.filter(Boolean).map((p) => llh2v3(p.lat, p.lon, p.alt));
  if (!pts.length) return;

  const line = new THREE.Line(
    new THREE.BufferGeometry().setFromPoints(pts),
    new THREE.LineBasicMaterial({ color: COLORS[key], transparent: true, opacity: 0.5 })
  );
  line.rotation.x = rotX;
  line.rotation.y = rotY;
  line.visible = showTracks;
  orbitMeshes[key] = line;
  scene.add(line);
}

// ── Public: focus ─────────────────────────────────────────
export function focusSat3D(key) {
  if (!markers[key]) return;
  const q   = new THREE.Quaternion().setFromEuler(new THREE.Euler(rotX, rotY, 0)).invert();
  const loc = markers[key].position.clone().applyQuaternion(q);
  rotY = -Math.atan2(loc.x, loc.z);
  rotX = -Math.asin(Math.max(-1, Math.min(1, loc.y / loc.length())));
}

// ── Public: display toggles ───────────────────────────────
export function set3DAutoRotate(v) { autoRotate = v; }
export function set3DShowTracks(v) {
  showTracks = v;
  Object.values(orbitMeshes).forEach((m) => { if (m) m.visible = v; });
}
export function set3DShowAtmo(v)  { if (atmosphere) atmosphere.visible = v; }
export function set3DShowStars(v) { if (starsMesh)  starsMesh.visible  = v; }

// ── Mouse / touch interaction ─────────────────────────────
function setupInteraction(canvas, wrap) {
  canvas.addEventListener("mousedown",  (e) => { isDragging = true; prevMouse = { x: e.clientX, y: e.clientY }; });
  window.addEventListener("mouseup",    ()  => { isDragging = false; });
  window.addEventListener("mousemove",  (e) => {
    if (!isDragging) return;
    rotY += (e.clientX - prevMouse.x) * 0.005;
    rotX  = Math.max(-Math.PI / 2, Math.min(Math.PI / 2, rotX + (e.clientY - prevMouse.y) * 0.005));
    prevMouse = { x: e.clientX, y: e.clientY };
  });
  canvas.addEventListener("wheel", (e) => {
    camera.position.z = Math.max(1.8, Math.min(6, camera.position.z + e.deltaY * 0.005));
    e.preventDefault();
  }, { passive: false });

  let lt = null;
  canvas.addEventListener("touchstart", (e) => { if (e.touches.length === 1) lt = { x: e.touches[0].clientX, y: e.touches[0].clientY }; });
  canvas.addEventListener("touchmove",  (e) => {
    if (e.touches.length === 1 && lt) {
      rotY += (e.touches[0].clientX - lt.x) * 0.005;
      rotX  = Math.max(-Math.PI / 2, Math.min(Math.PI / 2, rotX + (e.touches[0].clientY - lt.y) * 0.005));
      lt = { x: e.touches[0].clientX, y: e.touches[0].clientY };
    }
    e.preventDefault();
  }, { passive: false });
  canvas.addEventListener("touchend", () => { lt = null; });
}