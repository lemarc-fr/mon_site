/**
 * satellites.js
 * Fetches TLE data from CelesTrak for ISS, Hubble, and GPS constellation.
 * TLEs are cached and refreshed every 30 minutes.
 */

const TLE_SOURCES = {
  // ISS (ZARYA) – NORAD 25544
  // Supplemental GP (from ISS ephemeris) is more accurate than standard GP
  iss: {
    url: "https://celestrak.org/NORAD/elements/supplemental/sup-gp.php?CATNR=25544&FORMAT=TLE",
    urlFallback: "https://celestrak.org/NORAD/elements/gp.php?CATNR=25544&FORMAT=TLE",
    label: "ISS",
  },
  // Hubble Space Telescope – NORAD 20580
  hst: {
    url: "https://celestrak.org/NORAD/elements/gp.php?CATNR=20580&FORMAT=TLE",
    label: "Hubble ST",
  },
  // GPS operational constellation
  gps: {
    url: "https://celestrak.org/NORAD/elements/gp.php?GROUP=gps-ops&FORMAT=TLE",
    label: "GPS",
  },
};

const CACHE_TTL_MS = 30 * 60 * 1000; // 30 minutes

let cache = {};

/**
 * Parse a raw TLE text block into an array of { name, tle1, tle2 } objects.
 */
export function parseTLE(raw) {
  const lines = raw
    .split("\n")
    .map((l) => l.trim())
    .filter(Boolean);

  const sats = [];
  let i = 0;
  while (i < lines.length) {
    // TLE format: name line, then line 1 (starts with "1 "), then line 2 (starts with "2 ")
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

/**
 * Fetch TLE data for a given key, using cache when fresh.
 */
async function fetchTLE(key) {
  const now = Date.now();
  if (cache[key] && now - cache[key].ts < CACHE_TTL_MS) {
    return cache[key].data;
  }

  const source = TLE_SOURCES[key];
  // CelesTrak supports CORS natively on its gp.php endpoints
  let response = await fetch(source.url, { cache: "no-store" });

  // If primary URL fails and a fallback exists, try that
  if (!response.ok && source.urlFallback) {
    response = await fetch(source.urlFallback, { cache: "no-store" });
  }

  if (!response.ok) throw new Error(`Failed to fetch TLE for ${key}: ${response.status}`);

  const raw = await response.text();
  const parsed = parseTLE(raw);

  if (parsed.length === 0) throw new Error(`No TLE data parsed for ${key}`);

  cache[key] = { ts: now, data: parsed };
  return parsed;
}

/**
 * Exported: load all TLE sets in parallel.
 * Returns { iss: [{name,tle1,tle2}], hst: [...], gps: [...] }
 */
export async function loadAllTLEs() {
  const [iss, hst, gps] = await Promise.all([
    fetchTLE("iss"),
    fetchTLE("hst"),
    fetchTLE("gps"),
  ]);
  return { iss, hst, gps };
}

/**
 * Force-refresh the cache for all keys.
 */
export function clearTLECache() {
  cache = {};
}