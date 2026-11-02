import base64

ELEVES = ["ALPHA Anne", "BRAVO Bob", "CHARLIE Cléo", "DELTA Dan"]


def test_pdc_index_page(client):
    r = client.get("/plan_de_classe/")
    assert r.status_code == 200
    assert b"<h1>Plan de classe</h1>" in r.data
    assert b"site-nav" in r.data  # intégré à base.html
    # Le frontend appelle l'API sous le préfixe du blueprint
    assert b'window.PDC_API_BASE = "/plan_de_classe"' in r.data
    assert b"/static/plan_de_classe/script_api_web.js" in r.data


def test_pdc_health(client):
    r = client.get("/plan_de_classe/api/health")
    assert r.status_code == 200
    assert r.get_json() == {"status": "ok"}


def test_pdc_example(client):
    r = client.get("/plan_de_classe/api/example")
    assert r.status_code == 200
    data = r.get_json()
    assert "BRUNET Marc" in data["eleves"]


def test_pdc_generate(client):
    r = client.post(
        "/plan_de_classe/api/generate",
        json={
            "eleves": ELEVES,
            "contraintes": [{"eleve": "ALPHA Anne", "pas_cote": ["BRAVO Bob"]}],
            "nb_redemarrages": 2,
            "nb_iterations": 50,
        },
    )
    assert r.status_code == 200
    data = r.get_json()
    assert sorted(data["placement"].values()) == sorted(ELEVES)
    assert data["nb_violations"] == len(data["violations"])
    assert base64.b64decode(data["image_base64"]).startswith(b"\xff\xd8")  # JPEG


def test_pdc_generate_empty_list(client):
    r = client.post("/plan_de_classe/api/generate", json={"eleves": []})
    assert r.status_code == 400
    assert r.get_json()["detail"] == "La liste d'élèves est vide"


def test_pdc_generate_invalid_body(client):
    r = client.post("/plan_de_classe/api/generate", json={"contraintes": []})
    assert r.status_code == 422
    assert r.get_json()["detail"][0]["loc"] == ["eleves"]


def test_pdc_incompatibilites(client):
    r = client.post(
        "/plan_de_classe/api/incompatibilites",
        json={
            "eleves": ELEVES,
            "contraintes": [
                {"eleve": "ALPHA Anne", "colonne": 0},
                {"eleve": "BRAVO Bob", "colonne": 0, "pas_ensemble": ["ALPHA Anne"]},
            ],
        },
    )
    assert r.status_code == 200
    assert isinstance(r.get_json()["incompatibilites"], list)
