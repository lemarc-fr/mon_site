/**
 * propagate.js
 * Wraps satellite.js (SGP4) to compute ECI → geodetic positions.
 */

import * as satellite from "satellite.js";

/**
 * Propagate a TLE to the current instant.
 * Returns { lat, lon, alt, velocity } or null on error.
 *
 * @param {string} tle1 - TLE line 1
 * @param {string} tle2 - TLE line 2
 * @param {Date}   [date] - defaults to now
 */
export function propagate(tle1, tle2, date = new Date()) {
  try {
    const satrec = satellite.twoline2satrec(tle1, tle2);
    const positionAndVelocity = satellite.propagate(satrec, date);

    if (!positionAndVelocity.position) return null;

    const gmst = satellite.gstime(date);
    const geodetic = satellite.eciToGeodetic(positionAndVelocity.position, gmst);

    const lat = satellite.degreesLat(geodetic.latitude);
    const lon = satellite.degreesLong(geodetic.longitude);
    const alt = geodetic.height; // km above WGS-84 ellipsoid

    // Velocity magnitude (km/s) from ECI velocity vector
    const v = positionAndVelocity.velocity;
    const velocity = Math.sqrt(v.x ** 2 + v.y ** 2 + v.z ** 2);

    return { lat, lon, alt, velocity };
  } catch {
    return null;
  }
}

/**
 * Compute the ground track for a satellite over the next N minutes,
 * stepping every `stepSec` seconds.
 *
 * Returns an array of [lat, lon] pairs.
 * Handles antimeridian crossings by breaking the track when |Δlon| > 180°.
 */
export function groundTrack(tle1, tle2, { minutesAhead = 90, stepSec = 60 } = {}) {
  const satrec = satellite.twoline2satrec(tle1, tle2);
  const now = Date.now();
  const steps = Math.floor((minutesAhead * 60) / stepSec);
  const segments = [];
  let current = [];

  let prevLon = null;

  for (let i = 0; i <= steps; i++) {
    const date = new Date(now + i * stepSec * 1000);
    const pv = satellite.propagate(satrec, date);
    if (!pv.position) continue;

    const gmst = satellite.gstime(date);
    const geo = satellite.eciToGeodetic(pv.position, gmst);
    const lat = satellite.degreesLat(geo.latitude);
    const lon = satellite.degreesLong(geo.longitude);

    if (prevLon !== null && Math.abs(lon - prevLon) > 180) {
      // Antimeridian crossing – start a new segment
      segments.push(current);
      current = [];
    }

    current.push([lat, lon]);
    prevLon = lon;
  }

  if (current.length) segments.push(current);
  return segments;
}