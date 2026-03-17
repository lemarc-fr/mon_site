import os
import time
from datetime import datetime, timedelta
from typing import Dict, Tuple

import requests
from flask import Blueprint, current_app, jsonify, render_template

# Blueprint for Satellite tracker (ISS + Hubble)
sat_bp = Blueprint(
    "sat",
    __name__,
    template_folder="../templates/sat_tracker",
    static_folder="../static/sat_tracker",
)

# Simple in-memory cache for TLEs
_TLE_CACHE: Dict[str, dict] = {
    "satellites": {},
    "last_updated": None,
}

# Fallback TLEs (ensure tests pass without network). These may become outdated but are fine for demo/testing.
# Sources: CelesTrak public data (IDs: ISS=25544, HST=20580)
_FALLBACK_TLES = {
    "ISS": {
        "name": "ISS (ZARYA)",
        "catnr": 25544,
        "tle1": "1 25544U 98067A   23338.51782407  .00016717  00000-0  30561-3 0  9996",
        "tle2": "2 25544  51.6436  99.8354 0006424 162.3759 320.9903 15.49701758423672",
    },
    "HST": {
        "name": "HST",
        "catnr": 20580,
        "tle1": "1 20580U 90037B   23338.23860563  .00000614  00000-0  28839-4 0  9995",
        "tle2": "2 20580  28.4691 150.2940 0003008  71.1181 289.0129 15.09190453515832",
    },
}

CELESTRAK_TLE_URL = "https://celestrak.org/NORAD/elements/gp.php"
FETCH_INTERVAL = 60 * 60 * 6  # 6 hours


def _fetch_tle_for_catnr(catnr: int) -> Tuple[str, str, str]:
    """Return (name, tle1, tle2) for given NORAD catalog number using CelesTrak.
    Raises on error.
    """
    params = {"CATNR": catnr, "FORMAT": "TLE"}
    res = requests.get(CELESTRAK_TLE_URL, params=params, timeout=10)
    res.raise_for_status()
    lines = [ln.strip() for ln in res.text.splitlines() if ln.strip()]
    # Expect 3 lines: name, line1, line2
    if len(lines) < 3:
        raise ValueError(f"Unexpected TLE format for CATNR {catnr}")
    # Some responses may contain multiple sets; we take the first triplet
    name = lines[0]
    tle1 = lines[1]
    tle2 = lines[2]
    if not (tle1.startswith("1 ") and tle2.startswith("2 ")):
        # Try to locate first pair starting with 1 and 2
        for i in range(len(lines) - 2):
            if lines[i + 1].startswith("1 ") and lines[i + 2].startswith("2 "):
                name, tle1, tle2 = lines[i], lines[i + 1], lines[i + 2]
                break
        else:
            raise ValueError("Could not parse TLE lines")
    return name, tle1, tle2


def _set_cache_from_dict(data: Dict[str, dict]):
    _TLE_CACHE["satellites"] = data
    _TLE_CACHE["last_updated"] = datetime.utcnow().isoformat() + "Z"


def refresh_tles() -> None:
    """Refresh TLE cache from network; fallback to baked values on failure.
    In TESTING mode, avoid network and use fallback immediately.
    """
    try:
        # If we are in testing mode, skip network calls
        try:
            if current_app and current_app.config.get("TESTING"):
                _set_cache_from_dict(_FALLBACK_TLES)
                return
        except Exception:
            # current_app may not be available
            pass

        def _label_for(catnr: int, name: str) -> str:
            if catnr == 25544:
                return "ISS"
            if catnr == 20580:
                return "HST"
            # Derive a compact label from the name, fallback to CATNR
            base = (name or f"SAT {catnr}").split()[0].upper()
            # Remove any parentheses or punctuation
            base = base.replace("(", "").replace(")", "").replace(",", "")
            return base or f"SAT_{catnr}"

        ids = None
        try:
            ids = list(current_app.config.get("SAT_TRACKER_NORAD_IDS", [25544, 20580]))
        except Exception:
            ids = [25544, 20580]

        data = {}
        for catnr in ids:
            try:
                name, l1, l2 = _fetch_tle_for_catnr(int(catnr))
                label = _label_for(int(catnr), name)
                data[label] = {"name": name, "catnr": int(catnr), "tle1": l1, "tle2": l2}
            except Exception as fetch_err:
                # If a specific fetch fails, keep existing cached entry for that sat if available
                for key, val in _TLE_CACHE.get("satellites", {}).items():
                    if val.get("catnr") == int(catnr):
                        data[key] = val
                        break
                else:
                    # As a last resort, include fallback if we know it
                    if int(catnr) == 25544:
                        data["ISS"] = _FALLBACK_TLES["ISS"]
                    elif int(catnr) == 20580:
                        data["HST"] = _FALLBACK_TLES["HST"]
                try:
                    current_app.app_logger.warning(f"[SAT] Failed fetch for {catnr}: {fetch_err}")
                except Exception:
                    pass

        if not data:
            # No data collected; use fallback set
            data = _FALLBACK_TLES
        _set_cache_from_dict(data)
        try:
            current_app.app_logger.info("[SAT] TLE cache refreshed from CelesTrak")
        except Exception:
            pass
    except Exception as e:
        # Use fallback if cache empty
        if not _TLE_CACHE.get("satellites"):
            _set_cache_from_dict(_FALLBACK_TLES)
        try:
            current_app.app_logger.warning(f"[SAT] Using fallback TLEs due to error: {e}")
        except Exception:
            pass


def get_tles() -> Dict[str, dict]:
    """Return cached TLEs; ensure cache is populated at least with fallback."""
    if not _TLE_CACHE.get("satellites"):
        # If called outside app context (e.g., startup), we cannot access logger safely
        try:
            refresh_tles()
        except Exception:
            _set_cache_from_dict(_FALLBACK_TLES)
    return _TLE_CACHE


# Background refresher similar to nasa_image_viewer.periodic_fetch but minimal


def sat_periodic_fetch(app):
    with app.app_context():
        while True:
            try:
                refresh_tles()
            except Exception as e:
                current_app.app_logger.error(f"[SAT] Error refreshing TLEs: {e}")
            time.sleep(FETCH_INTERVAL)


# Routes


@sat_bp.route("/")
def index():
    # Minimal server-side: template loads JS that fetches TLEs and computes positions client-side
    return render_template("index_sat.html")


@sat_bp.route("/api/tle")
def api_tle():
    data = get_tles()
    # Only send minimal info required for client-side propagation
    return jsonify(data)
