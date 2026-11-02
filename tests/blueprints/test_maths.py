import pytest

from app.utils import edo

FENETRE = {"xmin": -3, "xmax": 3, "ymin": -3, "ymax": 3}


def _edo(client, **donnees):
    return client.post("/maths/api/edo", json={**FENETRE, **donnees})


@pytest.mark.parametrize(
    "url", ["/maths/", "/maths/equations_differentielles", "/maths/fourier", "/maths/geogebra"]
)
def test_pages_maths(client, url):
    assert client.get(url).status_code == 200


def test_ancienne_url_fourier_redirigee(client):
    r = client.get("/Art_Fourier")
    assert r.status_code == 301
    assert r.headers["Location"].endswith("/maths/fourier")


def test_navigation_sans_politiques_de_confidentialite(client):
    page = client.get("/").get_data(as_text=True)
    nav = page.split('class="site-links"')[1].split("</ul>")[0]
    assert "/maths/" in nav
    assert 'href="/app"' not in nav and 'href="/loup"' not in nav
    # Les pages restent accessibles par leur lien direct
    assert client.get("/app").status_code == 200
    assert client.get("/loup").status_code == 200


def test_famille_second_ordre(client):
    r = _edo(
        client,
        ordre=2,
        solution="y = A*cos(x) + B*sin(x)",
        a={"min": -1, "max": 1, "n": 3},
        b={"min": -1, "max": 1, "n": 2},
        varie="AB",
        particuliere={"A": 1, "B": 0},
    )
    assert r.status_code == 200
    data = r.get_json()
    assert {(c["A"], c["B"]) for c in data["famille"]} == {
        (a, b) for a in (-1.0, 0.0, 1.0) for b in (-1.0, 1.0)
    }
    # y = cos(x) pour A = 1, B = 0
    x, y = next(p for p in data["particuliere"]["points"] if p and abs(p[0]) < 0.01)
    assert y == pytest.approx(1, abs=1e-3)


def test_seule_la_solution_particuliere(client):
    r = _edo(client, ordre=1, solution="A*exp(x)", famille=False, particuliere={"A": 2})
    data = r.get_json()
    assert "famille" not in data and data["particuliere"]["A"] == 2


def test_asymptote_coupe_la_courbe(client):
    r = _edo(client, ordre=1, solution="-1/(x + A)", a={"min": 0, "max": 0, "n": 1})
    points = r.get_json()["famille"][0]["points"]
    assert None in points


@pytest.mark.parametrize(
    "solution, message",
    [
        ("A*exp(x) + B", "une seule constante"),
        ("__import__('os').system('id')", "non reconnue"),
        ("x.real", "non reconnue"),
        ("2x", "syntaxe"),
        ("A*y", "nom inconnu"),
        ("open(x)", "fonction inconnue"),
        ("9" * 300, "trop longue"),
    ],
)
def test_expressions_refusees(client, solution, message):
    r = _edo(client, ordre=1, solution=solution)
    assert r.status_code == 400
    assert message in r.get_json()["erreur"]


def test_fenetre_invalide(client):
    r = client.post("/maths/api/edo", json={"ordre": 1, "solution": "A", "xmin": 1, "xmax": 0})
    assert r.status_code == 400 and r.get_json()["champ"] == "fenetre"


def test_compiler_alias_et_constantes():
    f = edo.compiler("a*pi + b^2", ("x", "A", "B"))
    assert float(f(x=0.0, A=1.0, B=2.0)) == pytest.approx(3.14159 + 4, abs=1e-4)


def test_conditions_initiales_exactes(client):
    # y = A cos x + B sin x : y(0) = A, y'(0) = B, même si 0 n'est pas un point d'échantillonnage
    r = _edo(
        client,
        ordre=2,
        solution="A*cos(x) + B*sin(x)",
        xmin=-7,
        xmax=7,
        particuliere={"A": 1.5, "B": -0.75},
    )
    ci = r.get_json()["particuliere"]["initiale"]
    assert ci["x0"] == 0
    assert ci["y0"] == pytest.approx(1.5)
    assert ci["pente"] == pytest.approx(-0.75, abs=1e-6)
