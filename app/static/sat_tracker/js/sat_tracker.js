/* global L, satellite */
(function() {
  const API_URL = window.SAT_API_TLE_URL;
  const map = L.map('map', { worldCopyJump: false }).setView([0, 0], 2);
  L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
    maxZoom: 8,
    attribution: '&copy; OpenStreetMap contributors'
  }).addTo(map);

  // Day/night terminator overlay
  let terminatorLayer = null;
  function initTerminator() {
    if (typeof L.terminator !== 'function') return; // plugin not loaded
    terminatorLayer = L.terminator();
    terminatorLayer.addTo(map);
  }
  function updateTerminator() {
    if (!terminatorLayer) return;
    terminatorLayer.setTime(new Date());
    terminatorLayer.redraw();
  }
  initTerminator();
  setInterval(updateTerminator, 60 * 1000);

  // Dynamic satellites: markers, tracks, legend
  const colors = [
    '#e74c3c', '#3498db', '#2ecc71', '#9b59b6', '#f1c40f', '#e67e22', '#1abc9c', '#e84393', '#d35400', '#16a085'
  ];
  function colorFor(label) {
    if (label === 'ISS') return '#e74c3c';
    if (label === 'HST') return '#3498db';
    // simple deterministic hash
    let h = 0; for (let i = 0; i < label.length; i++) h = (h * 31 + label.charCodeAt(i)) >>> 0;
    return colors[h % colors.length];
  }

  const markers = {};      // label -> Leaflet layer
  const tracks = {};       // label -> array of polylines (segments) for both past & future
  let propagators = {};    // label -> satrec
  let meta = {};           // label -> { name, catnr }
  let lastInfo = '';

  function formatLatLng(lat, lng) {
    return `${lat.toFixed(2)}°, ${lng.toFixed(2)}°`;
  }

  function updateInfo(tleInfo) {
    const el = document.getElementById('tle-info');
    if (!el) return;
    if (tleInfo) lastInfo = tleInfo;
    el.textContent = lastInfo;
  }

  function ensureMarker(label, color) {
    if (markers[label]) return markers[label];
    const m = L.circleMarker([0,0], { radius: 6, color, fillColor: color, fillOpacity: 0.9 });
    m.addTo(map);
    markers[label] = m;
    return m;
  }

  function clearTracks(label) {
    if (!tracks[label]) return;
    for (const seg of tracks[label]) {
      map.removeLayer(seg);
    }
    tracks[label] = [];
  }

  function splitOnDateline(points) {
    const segments = [];
    let current = [];
    let prev = null;
    for (const p of points) {
      if (prev) {
        const dlng = Math.abs(p[1] - prev[1]);
        if (dlng > 180) { // wrap
          segments.push(current);
          current = [];
        }
      }
      current.push(p);
      prev = p;
    }
    if (current.length) segments.push(current);
    return segments;
  }

  function computeGroundTrackSegments(satrec, options) {
    const pastMin = options?.pastMin ?? 90;   // past 90 minutes
    const futureMin = options?.futureMin ?? 90; // future 90 minutes
    const stepSec = options?.stepSec ?? 30;
    const now = new Date();

    function pointAt(when) {
      const gmst = satellite.gstime(when);
      const pv = satellite.propagate(satrec, when);
      if (!pv.position) return null;
      const gd = satellite.eciToGeodetic(pv.position, gmst);
      const lat = satellite.radiansToDegrees(gd.latitude);
      let lng = satellite.radiansToDegrees(gd.longitude);
      if (lng > 180) lng -= 360;
      if (lng < -180) lng += 360;
      return [lat, lng];
    }

    const pastPoints = [];
    for (let t = -pastMin * 60; t <= 0; t += stepSec) {
      const p = pointAt(new Date(now.getTime() + t * 1000));
      if (p) pastPoints.push(p);
    }

    const futurePoints = [];
    for (let t = 0; t <= futureMin * 60; t += stepSec) {
      const p = pointAt(new Date(now.getTime() + t * 1000));
      if (p) futurePoints.push(p);
    }

    return {
      past: splitOnDateline(pastPoints),
      future: splitOnDateline(futurePoints),
    };
  }

  function drawGroundTrack(label, satrec, color) {
    clearTracks(label);
    const segs = computeGroundTrackSegments(satrec, { pastMin: 90, futureMin: 90, stepSec: 30 });
    tracks[label] = [];

    // Past: dashed, lighter
    for (const seg of segs.past) {
      if (seg.length < 2) continue;
      const pl = L.polyline(seg, { color, weight: 2, opacity: 0.4, dashArray: '4,6' });
      pl.addTo(map);
      tracks[label].push(pl);
    }
    // Future: solid, stronger
    for (const seg of segs.future) {
      if (seg.length < 2) continue;
      const pl = L.polyline(seg, { color, weight: 2, opacity: 0.8 });
      pl.addTo(map);
      tracks[label].push(pl);
    }
  }

  function rebuildLegend() {
    const legend = document.getElementById('legend');
    if (!legend) return;
    legend.innerHTML = '';
    const labels = Object.keys(propagators).sort();
    for (const label of labels) {
      const color = colorFor(label);
      const name = meta[label]?.name || label;
      const div = document.createElement('div');
      div.className = 'item';
      div.innerHTML = `<span class="dot" style="background:${color}"></span> ${name} <small class="text-muted">(${label})</small>`;
      legend.appendChild(div);
    }
  }

  async function fetchTLEs() {
    try {
      const res = await fetch(API_URL, { cache: 'no-cache' });
      const data = await res.json();
      const sats = data.satellites || data;

      propagators = {};
      meta = {};
      for (const [label, sat] of Object.entries(sats)) {
        if (!sat || !sat.tle1 || !sat.tle2) continue;
        try {
          propagators[label] = satellite.twoline2satrec(sat.tle1, sat.tle2);
          meta[label] = { name: sat.name || label, catnr: sat.catnr };
          const color = colorFor(label);
          ensureMarker(label, color);
          drawGroundTrack(label, propagators[label], color);
        } catch (e) {
          console.warn('Invalid TLE for', label, e);
        }
      }
      rebuildLegend();
      updateInfo(`Dernière mise à jour des TLE: ${data.last_updated || 'inconnue'}`);
    } catch (e) {
      console.error('TLE fetch error', e);
      updateInfo('Erreur récupération TLE — essai ultérieur');
    }
  }

  function tick() {
    const now = new Date();
    for (const [label, satrec] of Object.entries(propagators)) {
      const gmst = satellite.gstime(now);
      const pv = satellite.propagate(satrec, now);
      if (!pv.position) continue;
      const gd = satellite.eciToGeodetic(pv.position, gmst);
      const lat = satellite.radiansToDegrees(gd.latitude);
      let lng = satellite.radiansToDegrees(gd.longitude);
      if (lng > 180) lng -= 360;
      if (lng < -180) lng += 360;
      const m = ensureMarker(label, colorFor(label));
      m.setLatLng([lat, lng]).bindTooltip(`${label}: ${formatLatLng(lat, lng)}`);
    }
    requestAnimationFrame(() => setTimeout(tick, 1000));
  }

  // Initial load and periodic refresh of TLEs (client-side)
  fetchTLEs();
  setInterval(fetchTLEs, 60 * 60 * 1000); // refresh each hour
  tick();
})();
