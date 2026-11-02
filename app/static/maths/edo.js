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

  // Les curseurs de la solution particulière couvrent la plage de chaque constante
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

  function afficherCurseur(id) {
    $(id + "-val").textContent = fmt(num(id));
  }

  function chargerExemple(ex) {
    $("equation").value = ex.eq;
    $("solution").value = ex.sol;
    [$("xmin").value, $("xmax").value, $("ymin").value, $("ymax").value] = ex.fen;
    [$("a-min").value, $("a-max").value, $("a-n").value] = ex.a;
    [$("b-min").value, $("b-max").value, $("b-n").value] = ex.b || [-2, 2, 5];
    $("varie").value = "AB";
    afficherBlocs();
    bornerCurseurs(false);
    $("part-a").value = 1; $("part-b").value = 0;
    if (ordre === 1) $("part-a").value = (ex.a[0] + ex.a[1]) / 2 + (ex.a[1] - ex.a[0]) / 4;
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
    CHAMPS_URL.filter(id => id.startsWith("part")).forEach(id => $(id).value = q.get(id) ?? $(id).value);
    ["part-a", "part-b"].forEach(afficherCurseur);
    return true;
  }

  /* ── Calcul ───────────────────────────────────────────── */
  function planifier(delai = 250, seulementParticuliere = false) {
    clearTimeout(minuterie);
    minuterie = setTimeout(() => calculer(seulementParticuliere), delai);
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
        legende(p);
        dessiner();
        versUrl();
        return;
      }
      donnees = json;
      fenetre = [p.xmin, p.xmax, p.ymin, p.ymax];
      survol = null;
      $("titre-equation").textContent = $("equation").value;
      $("titre-solution").textContent = "y = " + p.solution.replace(/^\s*y\s*(\(\s*x\s*\))?\s*=\s*/, "");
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

  // Constante qui porte la couleur : A, sauf quand seule B varie
  function constanteCouleur() { return varie() === "B" ? "B" : "A"; }

  function legende(p) {
    const k = constanteCouleur();
    const vals = donnees.famille.map(c => c[k]);
    const mn = Math.min(...vals), mx = Math.max(...vals);
    let texte = vals.length > 1 ? `${k} de ${fmt(mn)} (clair) à ${fmt(mx)} (foncé)` : `${k} = ${fmt(mn)}`;
    if (p.varie === "AB") texte += " ; une courbe par valeur de B pour chaque couleur";
    if (p.varie === "A" && ordre === 2) texte += `, B = ${fmt(p.particuliere.B)}`;
    if (p.varie === "B") texte += `, A = ${fmt(p.particuliere.A)}`;
    $("leg-famille-texte").textContent = texte;
    $("leg-part-texte").textContent = ordre === 2
      ? `Solution particulière A = ${fmt(p.particuliere.A)}, B = ${fmt(p.particuliere.B)}`
      : `Solution particulière A = ${fmt(p.particuliere.A)}`;
  }

  /* ── Dessin ───────────────────────────────────────────── */
  const canvas = $("canvas");
  const ctx = canvas.getContext("2d");
  let L = 0, H = 0;

  function couleurs() {
    const s = getComputedStyle(document.querySelector(".edo"));
    const v = n => s.getPropertyValue(n).trim();
    return {
      grid: v("--line"), axis: v("--line-strong"), from: v("--edo-seq-from"), to: v("--edo-seq-to"),
      part: v("--edo-part"), ink: v("--ink"), muted: v("--muted"), bg: v("--bg"),
      font: getComputedStyle(document.body).fontFamily,
    };
  }

  function melange(a, b, t) {
    const p = h => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16));
    const [ca, cb] = [p(a), p(b)];
    return "rgb(" + ca.map((c, i) => Math.round(c + (cb[i] - c) * t)).join(",") + ")";
  }

  function dimensionner() {
    L = $("plot").clientWidth;
    H = Math.round(Math.min(L * 0.66, window.innerHeight * 0.72));
    const dpr = window.devicePixelRatio || 1;
    canvas.width = Math.round(L * dpr);
    canvas.height = Math.round(H * dpr);
    canvas.style.height = H + "px";
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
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

  function dessiner() {
    if (!donnees) return;
    dimensionner();
    const c = couleurs();
    ctx.clearRect(0, 0, L, H);
    ctx.lineJoin = "round"; ctx.lineCap = "round";
    grille(c);

    const k = constanteCouleur();
    const vals = donnees.famille.map(s => s[k]);
    const mn = Math.min(...vals), mx = Math.max(...vals);
    ctx.lineWidth = 1.5;
    donnees.famille.forEach(s => {
      ctx.strokeStyle = melange(c.from, c.to, mx > mn ? (s[k] - mn) / (mx - mn) : 0.5);
      courbe(s.points);
    });

    if (survol !== null) {
      ctx.lineWidth = 3;
      ctx.strokeStyle = c.ink;
      courbe(donnees.famille[survol].points);
    }

    ctx.lineWidth = 2.5;
    ctx.strokeStyle = c.part;
    courbe(donnees.particuliere.points);
  }

  /* ── Survol et clic ───────────────────────────────────── */
  function plusProche(mx, my) {
    let meilleur = null, dmin = 8;
    donnees.famille.forEach((s, i) => {
      let precedent = null;
      for (const p of s.points) {
        if (!p) { precedent = null; continue; }
        const X = versX(p[0]), Y = versY(p[1]);
        // distance au segment précédent → point
        const d = precedent ? distanceSegment(mx, my, precedent[0], precedent[1], X, Y) : Math.hypot(X - mx, Y - my);
        if (d < dmin) { dmin = d; meilleur = i; }
        precedent = [X, Y];
      }
    });
    return meilleur;
  }

  function distanceSegment(px, py, ax, ay, bx, by) {
    const dx = bx - ax, dy = by - ay;
    const t = Math.max(0, Math.min(1, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy || 1)));
    return Math.hypot(px - (ax + t * dx), py - (ay + t * dy));
  }

  function constantes(s) {
    return ordre === 2 ? `A = ${fmt(s.A)}, B = ${fmt(s.B)}` : `A = ${fmt(s.A)}`;
  }

  canvas.addEventListener("mousemove", ev => {
    if (!donnees) return;
    const r = canvas.getBoundingClientRect();
    const mx = ev.clientX - r.left, my = ev.clientY - r.top;
    const proche = plusProche(mx, my);
    if (proche !== survol) { survol = proche; dessiner(); }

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

  canvas.addEventListener("mouseleave", () => {
    $("tip").hidden = true;
    if (survol !== null) { survol = null; dessiner(); }
  });

  canvas.addEventListener("click", ev => {
    if (!donnees) return;
    const r = canvas.getBoundingClientRect();
    const i = plusProche(ev.clientX - r.left, ev.clientY - r.top);
    if (i === null) return;
    const s = donnees.famille[i];
    $("part-a").value = s.A;
    if (ordre === 2) $("part-b").value = s.B;
    ["part-a", "part-b"].forEach(afficherCurseur);
    planifier(0, true);
  });

  /* ── Événements ───────────────────────────────────────── */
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
  // En ne faisant varier qu'une constante, l'autre est celle de la solution particulière : la famille change aussi
  ["part-a", "part-b"].forEach(id => $(id).addEventListener("input", () => {
    afficherCurseur(id);
    const fixe = (id === "part-a" && varie() === "B") || (id === "part-b" && varie() === "A");
    planifier(40, !fixe);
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
