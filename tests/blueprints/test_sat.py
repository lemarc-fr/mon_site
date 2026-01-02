def test_sat_index_page(client):
    r = client.get("/sat/")
    assert r.status_code == 200
    # Should include map container and references
    assert b"Suivi en temps r\xc3\xa9el" in r.data
    assert b"id=\"map\"" in r.data


def test_sat_api_tle_structure(client, monkeypatch):
    # Force empty cache to use fallback within the request context
    import app.routes.sat_tracker as st
    st._TLE_CACHE["satellites"] = {}
    st._TLE_CACHE["last_updated"] = None

    r = client.get("/sat/api/tle")
    assert r.status_code == 200
    data = r.get_json()

    assert isinstance(data, dict)
    assert "satellites" in data or ("ISS" in data and "HST" in data)

    # Normalize for both formats (top-level or nested under 'satellites')
    sats = data.get("satellites", data)
    assert "ISS" in sats and "HST" in sats
    for key in ("ISS", "HST"):
        sat = sats[key]
        assert "tle1" in sat and "tle2" in sat
        assert sat["tle1"].startswith("1 ") and sat["tle2"].startswith("2 ")
