/* Équations différentielles : famille de solutions y(x) selon les constantes A et B. */
(function () {
  const API = window.EDO_API;
  const $ = id => document.getElementById(id);

  // fen : [xmin, xmax, ymin, ymax] ; a, b : [min, max, n]
  const EXEMPLES = {
    1: [
      { nom: "Croissance exponentielle", eq: "y′ = y", sol: "A*exp(x)", fen: [-3, 3, -5, 5], a: [-2, 2, 11] },
      { nom: "Décroissance avec second membre", eq: "y′ + y = sin(x)", sol: "A*exp(-x) + (sin(x) - cos(x))/2", fen: [-1, 10, -3, 3], a: [-3, 3, 13] },
      { nom: "Gaussiennes", eq: "y′ = −2xy", sol: "A*exp(-x^2)", fen: [-3, 3, -2.5, 2.5], a: [-2, 2, 11] },
      { nom: "Paraboles", eq: "xy′ = 2y", sol: "A*x^2", fen: [-3, 3, -5, 5], a: [-2, 2, 11] },
      { nom: "Logistique", eq: "y′ = y(1 − y)", sol: "1/(1 + A*exp(-x))", fen: [-5, 5, -1, 2], a: [-0.9, 3, 12] },
      { nom: "Hyperboles", eq: "y′ = y²", sol: "-1/(x + A)", fen: [-4, 4, -4, 4], a: [-3, 3, 13] },
    ],
    2: [
      { nom: "Oscillateur harmonique", eq: "y″ + y = 0", sol: "A*cos(x) + B*sin(x)", fen: [-7, 7, -3, 3], a: [-2, 2, 5], b: [-2, 2, 5] },
      { nom: "Oscillateur amorti", eq: "y″ + 0.4y′ + y = 0", sol: "exp(-0.2*x)*(A*cos(0.98*x) + B*sin(0.98*x))", fen: [-2, 15, -3, 3], a: [-2, 2, 5], b: [-2, 2, 5] },
      { nom: "Exponentielles", eq: "y″ − y = 0", sol: "A*exp(x) + B*exp(-x)", fen: [-3, 3, -6, 6], a: [-1, 1, 5], b: [-1, 1, 5] },
      { nom: "Racine double", eq: "y″ − 2y′ + y = 0", sol: "(A + B*x)*exp(x)", fen: [-4, 2, -6, 6], a: [-1, 1, 5], b: [-1, 1, 5] },
      { nom: "Droites", eq: "y″ = 0", sol: "A*x + B", fen: [-3, 3, -4, 4], a: [-2, 2, 5], b: [-2, 2, 5] },
      { nom: "Résonance évitée", eq: "y″ + y = cos(2x)", sol: "A*cos(x) + B*sin(x) - cos(2*x)/3", fen: [-7, 7, -3, 3], a: [-1, 1, 5], b: [-1, 1, 5] },
    ],
  };

  let ordre = 2;
  let donnees = null, fenetre = null, survol = null, requete = null, minuterie = null;

  /* ── Formulaire ───────────────────────────────────────── */
  const num = id => parseFloat($(id).value);

  function varie() { return ordre === 2 ? $("varie").value : "A"; }

  // Famille à deux paramètres (A et B varient) : courbes grises, repérées par le plan (A, B)
  function familleGrise() { return ordre === 2 && varie() === "AB"; }

  function lireFormulaire() {
    return {
      ordre,
      solution: $("solution").value,
      xmin: num("xmin"), xmax: num("xmax"), ymin: num("ymin"), ymax: num("ymax"),
      a: { min: num("a-min"), max: num("a-max"), n: parseInt($("a-n").value, 10) },
      b: { min: num("b-min"), max: num("b-max"), n: parseInt($("b-n").value, 10) },
      varie: varie(),
      particuliere: { A: num("part-a"), B: ordre === 2 ? num("part-b") : 0 },
    };
  }

  function appliquerOrdre(o) {
    ordre = o;
    $("ordre-" + o).checked = true;
    const second = o === 2;
    $("bloc-varie").hidden = !second;
    $("bloc-part-b").hidden = !second;
    $("bloc-pad").hidden = !second;
    $("aide").innerHTML = (second
      ? "Constantes <code>A</code> et <code>B</code>, variable <code>x</code>."
      : "Une constante <code>A</code>, variable <code>x</code>.") +
      " Opérations <code>+ - * / ^</code>, fonctions <code>exp ln sqrt sin cos tan abs</code>, <code>pi</code>.";
    afficherBlocs();
    remplirExemples();
  }

  function afficherBlocs() {
    const v = varie();
    $("bloc-a").hidden = !v.includes("A");
    $("bloc-b").hidden = ordre === 1 || !v.includes("B");
  }

  function remplirExemples() {
    const sel = $("exemple");
    sel.innerHTML = "";
    const vide = document.createElement("option");
    vide.value = ""; vide.textContent = "Choisir…";
    sel.appendChild(vide);
    EXEMPLES[ordre].forEach((ex, i) => {
      const opt = document.createElement("option");
      opt.value = String(i);
      opt.textContent = `${ex.eq} — ${ex.nom}`;
      sel.appendChild(opt);
    });
  }

  // Les curseurs (et le plan des constantes) couvrent la plage de chaque constante, 0 compris
  function bornerCurseurs(garderValeur) {
    [["part-a", "a-min", "a-max"], ["part-b", "b-min", "b-max"]].forEach(([id, mn, mx]) => {
      const c = $(id);
      const lo = Math.min(num(mn), 0), hi = Math.max(num(mx), 0);
      if (!Number.isFinite(lo) || !Number.isFinite(hi)) return;
      const v = num(id);
      c.min = lo; c.max = hi; c.step = (hi - lo) / 200 || 0.01;
      if (!garderValeur || !Number.isFinite(v)) c.value = (lo + hi) / 2 + (hi - lo) / 4;
      afficherCurseur(id);
    });
  }

  function afficherCurseur(id) { $(id + "-val").textContent = fmt(num(id)); }

  function chargerExemple(ex) {
    $("equation").value = ex.eq;
    $("solution").value = ex.sol;
    [$("xmin").value, $("xmax").value, $("ymin").value, $("ymax").value] = ex.fen;
    [$("a-min").value, $("a-max").value, $("a-n").value] = ex.a;
    [$("b-min").value, $("b-max").value, $("b-n").value] = ex.b || [-2, 2, 5];
    $("varie").value = "AB";
    afficherBlocs();
    bornerCurseurs(false);
    $("part-a").value = ordre === 1 ? (ex.a[0] + ex.a[1]) / 2 + (ex.a[1] - ex.a[0]) / 4 : 1;
    $("part-b").value = 0;
    ["part-a", "part-b"].forEach(afficherCurseur);
  }

  /* ── État dans l'URL (lien partageable) ──────────────── */
  const CHAMPS_URL = ["equation", "solution", "xmin", "xmax", "ymin", "ymax",
    "a-min", "a-max", "a-n", "b-min", "b-max", "b-n", "varie", "part-a", "part-b"];

  function versUrl() {
    const q = new URLSearchParams({ ordre });
    CHAMPS_URL.forEach(id => q.set(id, $(id).value));
    history.replaceState(null, "", "?" + q.toString());
  }

  function depuisUrl() {
    const q = new URLSearchParams(location.search);
    if (!q.has("solution")) return false;
    appliquerOrdre(q.get("ordre") === "1" ? 1 : 2);
    CHAMPS_URL.forEach(id => { if (q.has(id)) $(id).value = q.get(id); });
    afficherBlocs();
    bornerCurseurs(true);
    // Les bornes des curseurs ont changé : on réapplique leurs valeurs
    ["part-a", "part-b"].forEach(id => { if (q.has(id)) $(id).value = q.get(id); afficherCurseur(id); });
    return true;
  }

  /* ── Calcul ───────────────────────────────────────────── */
  function planifier(delai = 250, seulementParticuliere = false) {
    clearTimeout(minuterie);
    minuterie = setTimeout(() => calculer(seulementParticuliere), delai);
  }

  // Changer une constante qui ne varie pas dans la famille modifie toute la famille
  function changerParticuliere(delai) {
    planifier(delai, varie() === "AB" || ordre === 1);
  }

  // seulementParticuliere : la famille affichée reste valable, on ne recalcule que la courbe orange
  async function calculer(seulementParticuliere = false) {
    const p = lireFormulaire();
    if (seulementParticuliere && donnees) p.famille = false;
    $("a-n-val").textContent = p.a.n;
    $("b-n-val").textContent = p.b.n;
    if (requete) requete.abort();
    requete = new AbortController();
    try {
      const r = await fetch(API, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(p),
        signal: requete.signal,
      });
      const json = await r.json();
      if (!r.ok) { afficherErreur(json.erreur || `erreur ${r.status}`, json.champ); return; }
      afficherErreur(null);
      if (p.famille === false) {
        donnees.particuliere = json.particuliere;
      } else {
        donnees = json;
        fenetre = [p.xmin, p.xmax, p.ymin, p.ymax];
        survol = null;
        $("titre-equation").textContent = $("equation").value;
        $("titre-solution").textContent = "y = " + p.solution.replace(/^\s*y\s*(\(\s*x\s*\))?\s*=\s*/, "");
      }
      legende(p);
      dessiner();
      versUrl();
      $("statut").textContent = "";
    } catch (e) {
      if (e.name !== "AbortError") $("statut").textContent = "Calcul impossible : le serveur ne répond pas.";
    }
  }

  function afficherErreur(message, champ) {
    const el = $("erreur");
    ["solution", "xmin", "xmax", "ymin", "ymax", "a-min", "a-max", "b-min", "b-max"]
      .forEach(id => $(id).classList.remove("is-invalid"));
    if (!message) { el.hidden = true; return; }
    el.textContent = message;
    el.hidden = false;
    if (champ === "solution") $("solution").classList.add("is-invalid");
    if (champ === "fenetre") ["xmin", "xmax", "ymin", "ymax"].forEach(id => $(id).classList.add("is-invalid"));
    if (champ === "constantes") ["a-min", "a-max", "b-min", "b-max"].forEach(id => $(id).classList.add("is-invalid"));
  }

  /* ── Conditions initiales de la solution particulière ── */
  // y(x0) et y′(x0), calculés par le serveur sur la formule
  function conditionsInitiales() {
    const ci = donnees.particuliere.initiale;
    return ci && ci.y0 !== null ? ci : null;
  }

  // Constante qui porte la couleur quand une seule varie : A, sauf quand seule B varie
  function constanteCouleur() { return varie() === "B" ? "B" : "A"; }

  function legende(p) {
    const fam = donnees.famille;
    const swatch = $("leg-famille-swatch");
    swatch.className = familleGrise() ? "sw-gris" : "sw-ramp";
    if (familleGrise()) {
      const nA = new Set(fam.map(c => c.A)).size, nB = new Set(fam.map(c => c.B)).size;
      $("leg-famille-texte").textContent =
        `Famille : ${fam.length} solutions (${nA} valeurs de A × ${nB} valeurs de B), les points gris du plan (A, B)`;
    } else {
      const k = constanteCouleur();
      const vals = fam.map(c => c[k]);
      const mn = Math.min(...vals), mx = Math.max(...vals);
      let texte = vals.length > 1 ? `${k} de ${fmt(mn)} (clair) à ${fmt(mx)} (foncé)` : `${k} = ${fmt(mn)}`;
      if (p.varie === "A" && ordre === 2) texte += `, B = ${fmt(p.particuliere.B)}`;
      if (p.varie === "B") texte += `, A = ${fmt(p.particuliere.A)}`;
      $("leg-famille-texte").textContent = texte;
    }
    const ci = conditionsInitiales();
    let texte = ordre === 2
      ? `Solution particulière A = ${fmt(p.particuliere.A)}, B = ${fmt(p.particuliere.B)}`
      : `Solution particulière A = ${fmt(p.particuliere.A)}`;
    if (ci) {
      texte += ` : y(${fmt(ci.x0)}) = ${fmt(ci.y0)}`;
      if (ordre === 2 && ci.pente !== null) texte += `, y′(${fmt(ci.x0)}) = ${fmt(ci.pente)}`;
    }
    $("leg-part-texte").textContent = texte;
  }

  /* ── Outils de dessin ─────────────────────────────────── */
  const canvas = $("canvas");
  const ctx = canvas.getContext("2d");
  const pad = $("pad");
  const pctx = pad.getContext("2d");
  let L = 0, H = 0, P = 0;

  function couleurs() {
    const s = getComputedStyle(document.querySelector(".edo"));
    const v = n => s.getPropertyValue(n).trim();
    return {
      grid: v("--line"), axis: v("--line-strong"), from: v("--edo-seq-from"), to: v("--edo-seq-to"),
      part: v("--edo-part"), gris: v("--edo-gris"), ink: v("--ink"), muted: v("--muted"), bg: v("--bg"),
      font: getComputedStyle(document.body).fontFamily,
    };
  }

  function melange(a, b, t) {
    const p = h => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16));
    const [ca, cb] = [p(a), p(b)];
    return "rgb(" + ca.map((c, i) => Math.round(c + (cb[i] - c) * t)).join(",") + ")";
  }

  // Couleur d'une solution de la famille : gris (famille A × B) ou rampe bleue (une seule constante varie)
  function couleurFamille(c, s) {
    if (familleGrise()) return c.gris;
    const k = constanteCouleur();
    const vals = donnees.famille.map(x => x[k]);
    const mn = Math.min(...vals), mx = Math.max(...vals);
    return melange(c.from, c.to, mx > mn ? (s[k] - mn) / (mx - mn) : 0.5);
  }

  function preparer(cnv, contexte, largeur, hauteur) {
    const dpr = window.devicePixelRatio || 1;
    cnv.width = Math.round(largeur * dpr);
    cnv.height = Math.round(hauteur * dpr);
    cnv.style.height = hauteur + "px";
    contexte.setTransform(dpr, 0, 0, dpr, 0, 0);
  }

  const versX = x => (x - fenetre[0]) / (fenetre[1] - fenetre[0]) * L;
  const versY = y => H - (y - fenetre[2]) / (fenetre[3] - fenetre[2]) * H;
  const depuisX = px => fenetre[0] + px / L * (fenetre[1] - fenetre[0]);
  const depuisY = py => fenetre[2] + (H - py) / H * (fenetre[3] - fenetre[2]);

  function pasGraduation(etendue, cible) {
    const brut = etendue / cible;
    const puissance = Math.pow(10, Math.floor(Math.log10(brut)));
    const n = brut / puissance;
    return (n < 1.5 ? 1 : n < 3.5 ? 2 : n < 7.5 ? 5 : 10) * puissance;
  }

  function graduation(v, pas) {
    const decimales = Math.max(0, -Math.floor(Math.log10(pas)));
    return (Math.abs(v) < pas / 1e6 ? 0 : v).toFixed(decimales).replace("-", "−");
  }

  function fmt(v) { return Number.isFinite(v) ? (+v.toFixed(2)).toString().replace("-", "−") : "—"; }

  /* ── Graphique principal ──────────────────────────────── */
  function grille(c) {
    const [xmin, xmax, ymin, ymax] = fenetre;
    const px = pasGraduation(xmax - xmin, Math.max(4, L / 90));
    const py = pasGraduation(ymax - ymin, Math.max(3, H / 70));
    const xs = [], ys = [];
    for (let x = Math.ceil(xmin / px) * px; x <= xmax + 1e-9; x += px) xs.push(x);
    for (let y = Math.ceil(ymin / py) * py; y <= ymax + 1e-9; y += py) ys.push(y);

    ctx.lineWidth = 1;
    ctx.strokeStyle = c.grid;
    ctx.beginPath();
    xs.forEach(x => { const X = Math.round(versX(x)) + 0.5; ctx.moveTo(X, 0); ctx.lineTo(X, H); });
    ys.forEach(y => { const Y = Math.round(versY(y)) + 0.5; ctx.moveTo(0, Y); ctx.lineTo(L, Y); });
    ctx.stroke();

    // Axes (ou bords quand 0 est hors de la fenêtre)
    const ax = Math.round(versY(Math.min(Math.max(0, ymin), ymax))) + 0.5;
    const ay = Math.round(versX(Math.min(Math.max(0, xmin), xmax))) + 0.5;
    ctx.strokeStyle = c.axis;
    ctx.beginPath();
    ctx.moveTo(0, ax); ctx.lineTo(L, ax);
    ctx.moveTo(ay, 0); ctx.lineTo(ay, H);
    ctx.stroke();

    ctx.font = "11px " + c.font;
    ctx.fillStyle = c.muted;
    ctx.textAlign = "center"; ctx.textBaseline = "top";
    const yTexte = ax + 4 > H - 14 ? ax - 15 : ax + 4;
    xs.forEach(x => {
      const X = versX(x);
      if (Math.abs(x) > px / 1e6 && X > 12 && X < L - 12) ctx.fillText(graduation(x, px), X, yTexte);
    });
    const droite = ay + 6 > L - 30;
    ctx.textAlign = droite ? "right" : "left"; ctx.textBaseline = "middle";
    ys.forEach(y => {
      const Y = versY(y);
      if (Math.abs(y) > py / 1e6 && Y > 8 && Y < H - 8) ctx.fillText(graduation(y, py), droite ? ay - 5 : ay + 5, Y);
    });
  }

  function courbe(points) {
    ctx.beginPath();
    let leve = true;
    for (const p of points) {
      if (p === null) { leve = true; continue; }
      const X = versX(p[0]), Y = versY(p[1]);
      if (leve) { ctx.moveTo(X, Y); leve = false; } else ctx.lineTo(X, Y);
    }
    ctx.stroke();
  }

  function pastille(contexte, X, Y, rayon, couleur, c) {
    contexte.beginPath();
    contexte.arc(X, Y, rayon, 0, 2 * Math.PI);
    contexte.fillStyle = couleur; contexte.fill();
    contexte.lineWidth = 2; contexte.strokeStyle = c.bg; contexte.stroke();
  }

  // Point (x0, y(x0)) et tangente de pente y′(x0) : ce qui détermine la solution au second ordre
  function conditionsInitialesDessin(c) {
    const ci = conditionsInitiales();
    if (!ci || ci.y0 < fenetre[2] || ci.y0 > fenetre[3]) return;
    const X = versX(ci.x0), Y = versY(ci.y0);
    if (ordre === 2 && ci.pente !== null) {
      // tangente de longueur fixe à l'écran
      const ux = L / (fenetre[1] - fenetre[0]), uy = -ci.pente * H / (fenetre[3] - fenetre[2]);
      const n = Math.hypot(ux, uy) || 1, l = 46;
      ctx.lineWidth = 1.5;
      ctx.strokeStyle = c.part;
      ctx.setLineDash([4, 3]);
      ctx.beginPath();
      ctx.moveTo(X - ux / n * l, Y - uy / n * l);
      ctx.lineTo(X + ux / n * l, Y + uy / n * l);
      ctx.stroke();
      ctx.setLineDash([]);
    }
    pastille(ctx, X, Y, 4.5, c.part, c);
  }

  function dessinerGraphique(c) {
    L = $("plot").clientWidth;
    H = Math.round(Math.min(L * 0.66, window.innerHeight * 0.72));
    preparer(canvas, ctx, L, H);
    ctx.clearRect(0, 0, L, H);
    ctx.lineJoin = "round"; ctx.lineCap = "round";
    grille(c);

    ctx.lineWidth = familleGrise() ? 1.25 : 1.5;
    donnees.famille.forEach(s => { ctx.strokeStyle = couleurFamille(c, s); courbe(s.points); });

    if (survol !== null) {
      ctx.lineWidth = 2.5;
      ctx.strokeStyle = c.ink;
      courbe(donnees.famille[survol].points);
    }

    ctx.lineWidth = 2.5;
    ctx.strokeStyle = c.part;
    courbe(donnees.particuliere.points);
    conditionsInitialesDessin(c);
  }

  /* ── Plan des constantes (A, B) ───────────────────────── */
  const MARGE_PAD = 14;
  // Bornes du plan = bornes des curseurs A et B
  function bornesPad() {
    return [
      parseFloat($("part-a").min), parseFloat($("part-a").max),
      parseFloat($("part-b").min), parseFloat($("part-b").max),
    ];
  }
  const versPadX = a => { const [a0, a1] = bornesPad(); return MARGE_PAD + (a - a0) / ((a1 - a0) || 1) * (P - 2 * MARGE_PAD); };
  const versPadY = b => { const [, , b0, b1] = bornesPad(); return P - MARGE_PAD - (b - b0) / ((b1 - b0) || 1) * (P - 2 * MARGE_PAD); };
  const depuisPad = (px, py) => {
    const [a0, a1, b0, b1] = bornesPad();
    const t = v => Math.min(1, Math.max(0, (v - MARGE_PAD) / (P - 2 * MARGE_PAD)));
    return [a0 + t(px) * (a1 - a0), b0 + (1 - t(py)) * (b1 - b0)];
  };

  function dessinerPad(c) {
    if (ordre !== 2) return;
    P = Math.min(pad.parentElement.clientWidth, 280);
    preparer(pad, pctx, P, P);
    pctx.clearRect(0, 0, P, P);
    const [a0, a1, b0, b1] = bornesPad();

    // Cadre et axes A = 0, B = 0
    pctx.lineWidth = 1;
    pctx.strokeStyle = c.grid;
    pctx.strokeRect(0.5, 0.5, P - 1, P - 1);
    pctx.strokeStyle = c.axis;
    pctx.beginPath();
    const X0 = Math.round(versPadX(0)) + 0.5, Y0 = Math.round(versPadY(0)) + 0.5;
    pctx.moveTo(X0, 1); pctx.lineTo(X0, P - 1);
    pctx.moveTo(1, Y0); pctx.lineTo(P - 1, Y0);
    pctx.stroke();

    pctx.font = "italic 13px " + getComputedStyle(document.body).getPropertyValue("--serif");
    pctx.fillStyle = c.muted;
    pctx.textAlign = "right"; pctx.textBaseline = "bottom";
    pctx.fillText("A", P - 5, Y0 - 3);
    pctx.textAlign = "left"; pctx.textBaseline = "top";
    pctx.fillText("B", X0 + 5, 4);
    pctx.font = "10px " + c.font;
    pctx.textAlign = "left"; pctx.textBaseline = "bottom";
    pctx.fillText(fmt(a0), 4, P - 3);
    pctx.textAlign = "right";
    pctx.fillText(fmt(a1), P - 4, P - 3);
    pctx.textBaseline = "top";
    pctx.fillText(fmt(b1), P - 4, 4);

    // Repères de la solution particulière
    const pa = num("part-a"), pb = num("part-b");
    const XP = versPadX(pa), YP = versPadY(pb);
    pctx.strokeStyle = c.part;
    pctx.globalAlpha = 0.4;
    pctx.setLineDash([3, 3]);
    pctx.beginPath();
    pctx.moveTo(XP, 1); pctx.lineTo(XP, P - 1);
    pctx.moveTo(1, YP); pctx.lineTo(P - 1, YP);
    pctx.stroke();
    pctx.setLineDash([]);
    pctx.globalAlpha = 1;

    // Une solution de la famille = un point
    donnees.famille.forEach((s, i) => {
      pctx.beginPath();
      pctx.arc(versPadX(s.A), versPadY(s.B), i === survol ? 4.5 : 3, 0, 2 * Math.PI);
      pctx.fillStyle = i === survol ? c.ink : (familleGrise() ? c.muted : couleurFamille(c, s));
      pctx.fill();
    });

    pastille(pctx, XP, YP, 6, c.part, c);
  }

  function dessiner() {
    if (!donnees) return;
    const c = couleurs();
    dessinerGraphique(c);
    dessinerPad(c);
  }

  /* ── Interactions ─────────────────────────────────────── */
  function distanceSegment(px, py, ax, ay, bx, by) {
    const dx = bx - ax, dy = by - ay;
    const t = Math.max(0, Math.min(1, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy || 1)));
    return Math.hypot(px - (ax + t * dx), py - (ay + t * dy));
  }

  function courbeProche(mx, my) {
    let meilleur = null, dmin = 8;
    donnees.famille.forEach((s, i) => {
      let precedent = null;
      for (const p of s.points) {
        if (!p) { precedent = null; continue; }
        const X = versX(p[0]), Y = versY(p[1]);
        const d = precedent ? distanceSegment(mx, my, precedent[0], precedent[1], X, Y) : Math.hypot(X - mx, Y - my);
        if (d < dmin) { dmin = d; meilleur = i; }
        precedent = [X, Y];
      }
    });
    return meilleur;
  }

  function pointProche(mx, my) {
    let meilleur = null, dmin = 9;
    donnees.famille.forEach((s, i) => {
      const d = Math.hypot(versPadX(s.A) - mx, versPadY(s.B) - my);
      if (d < dmin) { dmin = d; meilleur = i; }
    });
    return meilleur;
  }

  function constantes(s) {
    return ordre === 2 ? `A = ${fmt(s.A)}, B = ${fmt(s.B)}` : `A = ${fmt(s.A)}`;
  }

  function survoler(i) {
    if (i !== survol) { survol = i; dessiner(); }
  }

  function choisir(a, b, delai) {
    $("part-a").value = a;
    if (ordre === 2) $("part-b").value = b;
    ["part-a", "part-b"].forEach(afficherCurseur);
    dessinerPad(couleurs());
    changerParticuliere(delai);
  }

  canvas.addEventListener("mousemove", ev => {
    if (!donnees) return;
    const r = canvas.getBoundingClientRect();
    const mx = ev.clientX - r.left, my = ev.clientY - r.top;
    const proche = courbeProche(mx, my);
    survoler(proche);

    const tip = $("tip");
    tip.innerHTML = "";
    const l1 = document.createElement("div");
    l1.textContent = proche !== null ? constantes(donnees.famille[proche]) : `x = ${fmt(depuisX(mx))}, y = ${fmt(depuisY(my))}`;
    const l2 = document.createElement("div");
    l2.className = "tip-meta";
    l2.textContent = proche !== null ? "Clic : choisir cette solution" : "Survole une courbe";
    tip.append(l1, l2);
    tip.hidden = false;
    const gauche = mx + 14 + tip.offsetWidth > L ? mx - 14 - tip.offsetWidth : mx + 14;
    tip.style.left = gauche + "px";
    tip.style.top = Math.max(0, my - tip.offsetHeight - 10) + "px";
  });

  canvas.addEventListener("mouseleave", () => { $("tip").hidden = true; survoler(null); });

  canvas.addEventListener("click", ev => {
    if (!donnees) return;
    const r = canvas.getBoundingClientRect();
    const i = courbeProche(ev.clientX - r.left, ev.clientY - r.top);
    if (i !== null) choisir(donnees.famille[i].A, donnees.famille[i].B, 0);
  });

  // Plan (A, B) : glisser le point orange, survoler les points gris
  let glisse = false;
  function positionPad(ev) {
    const r = pad.getBoundingClientRect();
    return [ev.clientX - r.left, ev.clientY - r.top];
  }

  pad.addEventListener("pointerdown", ev => {
    if (!donnees) return;
    glisse = true;
    pad.setPointerCapture(ev.pointerId);
    const [mx, my] = positionPad(ev);
    const i = pointProche(mx, my);
    // Un clic sur un point de la famille le sélectionne exactement
    if (i !== null) choisir(donnees.famille[i].A, donnees.famille[i].B, 0);
    else choisir(...depuisPad(mx, my), 30);
  });

  pad.addEventListener("pointermove", ev => {
    if (!donnees) return;
    const [mx, my] = positionPad(ev);
    if (glisse) { choisir(...depuisPad(mx, my), 30); return; }
    survoler(pointProche(mx, my));
  });

  ["pointerup", "pointercancel"].forEach(t => pad.addEventListener(t, () => { glisse = false; }));
  pad.addEventListener("pointerleave", () => { if (!glisse) survoler(null); });

  /* ── Événements du formulaire ─────────────────────────── */
  document.querySelectorAll("input[name=ordre]").forEach(radio => radio.addEventListener("change", () => {
    appliquerOrdre(+radio.value);
    chargerExemple(EXEMPLES[ordre][0]);
    $("exemple").value = "0";
    planifier(0);
  }));

  $("exemple").addEventListener("change", function () {
    if (this.value === "") return;
    chargerExemple(EXEMPLES[ordre][+this.value]);
    planifier(0);
  });

  $("solution").addEventListener("input", () => { $("exemple").value = ""; planifier(); });
  $("equation").addEventListener("input", () => { $("titre-equation").textContent = $("equation").value; versUrl(); });
  ["xmin", "xmax", "ymin", "ymax"].forEach(id => $(id).addEventListener("input", () => planifier(400)));
  ["a-min", "a-max", "b-min", "b-max"].forEach(id => $(id).addEventListener("input", () => {
    bornerCurseurs(true);
    planifier(400);
  }));
  ["a-n", "b-n"].forEach(id => $(id).addEventListener("input", () => { $(id + "-val").textContent = $(id).value; planifier(120); }));
  ["part-a", "part-b"].forEach(id => $(id).addEventListener("input", () => {
    afficherCurseur(id);
    if (donnees) dessinerPad(couleurs());
    changerParticuliere(40);
  }));
  $("varie").addEventListener("change", () => { afficherBlocs(); planifier(0); });

  $("partager").addEventListener("click", function () {
    navigator.clipboard.writeText(location.href).then(() => {
      this.textContent = "Lien copié";
      setTimeout(() => { this.textContent = "Copier le lien de cette figure"; }, 1500);
    });
  });

  new ResizeObserver(() => dessiner()).observe($("plot"));
  new MutationObserver(() => dessiner())
    .observe(document.documentElement, { attributes: true, attributeFilter: ["data-bs-theme"] });

  /* ── Démarrage ────────────────────────────────────────── */
  if (!depuisUrl()) {
    appliquerOrdre(2);
    chargerExemple(EXEMPLES[2][0]);
    $("exemple").value = "0";
  }
  calculer();
})();
