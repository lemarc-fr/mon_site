/**
 * satellites.js – TLE fetch / cache  (shared by 2D and 3D modes)
 */

const TLE_SOURCES = {
  iss: {
    url: "https://celestrak.org/NORAD/elements/supplemental/sup-gp.php?CATNR=25544&FORMAT=TLE",
    urlFallback: "https://celestrak.org/NORAD/elements/gp.php?CATNR=25544&FORMAT=TLE",
  },
  hst: {
    url: "https://celestrak.org/NORAD/elements/gp.php?CATNR=20580&FORMAT=TLE",
  },
  gps: {
    url: "https://celestrak.org/NORAD/elements/gp.php?GROUP=gps-ops&FORMAT=TLE",
  },
};

const CACHE_TTL_MS = 30 * 60 * 1000;
let cache = {};

export function parseTLE(raw) {
  const lines = raw.split("\n").map((l) => l.trim()).filter(Boolean);
  const sats  = [];
  let i = 0;
  while (i < lines.length) {
    if (
      i + 2 < lines.length &&
      lines[i + 1].startsWith("1 ") &&
      lines[i + 2].startsWith("2 ")
    ) {
      sats.push({ name: lines[i], tle1: lines[i + 1], tle2: lines[i + 2] });
      i += 3;
    } else {
      i++;
    }
  }
  return sats;
}

async function fetchTLE(key) {
  const now = Date.now();
  if (cache[key] && now - cache[key].ts < CACHE_TTL_MS) return cache[key].data;

  const src = TLE_SOURCES[key];
  let res   = await fetch(src.url, { cache: "no-store" });
  if (!res.ok && src.urlFallback) res = await fetch(src.urlFallback, { cache: "no-store" });
  if (!res.ok) throw new Error(`TLE fetch failed for ${key}: ${res.status}`);

  const raw    = await res.text();
  const parsed = parseTLE(raw);
  if (!parsed.length) throw new Error(`No TLE parsed for ${key}`);

  cache[key] = { ts: now, data: parsed };
  return parsed;
}

export async function loadAllTLEs({ includeGPS = true } = {}) {
  const requests = [fetchTLE("iss"), fetchTLE("hst")];
  if (includeGPS) requests.push(fetchTLE("gps"));

  const [iss, hst, gps] = await Promise.all(requests);
  return { iss, hst, gps: gps || [] };
}

export function clearTLECache() {
  cache = {};
}
