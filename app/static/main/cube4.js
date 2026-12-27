/* ──────────────────────────────────────────────────────────────
   Figures de Rubik's cube 4x4 et lignes de formules.

   Chaque <div class="cube4"> devient une ou deux figures fixes,
   dessinées en perspective cavalière comme dans les fiches papier
   (état de départ ⇒ état d'arrivée), et la ligne .moves de la figure
   devient une suite de pictogrammes : une case par coup, la couche
   qui tourne fléchée, la lettre en dessous.

   Paramètres d'un élément <div class="cube4"> :
     data-sequence  séquence de la formule
     data-type      "solver"    : l'état décrit est celui d'arrivée
                    "generator" : l'état décrit est celui de départ
     data-init      séquence appliquée à l'état décrit, avant tout
     data-u, -l, -f, -r, -b, -d   16 couleurs par face (lecture en
                    lignes, face vue de devant), 6 = gris
     data-colors    palette (index 0 à 7)
     data-vues      vues de chaque état, parmi "droite" (haut, devant,
                    droite), "gauche" (haut, devant, gauche) et "dos"
                    (le cube vu de derrière) ; "droite" par défaut
     data-etats     "les-deux" (défaut), "debut" ou "fin"

   Notation lue :
     R L U D F B    face externe ; 2 = demi-tour, ' = sens inverse
     T + face       deux couches (Rw)
     M + face       tranche interne seule (2R)
     C + face       rotation du cube entier (x, y, z)
     S + face       les deux faces externes de l'axe
     r l u d f b    trois couches
   ────────────────────────────────────────────────────────────── */
(function () {
  "use strict";

  // Palette par défaut : haut jaune, gauche orange, devant bleu,
  // droite rouge, derrière vert, bas blanc, gris, vert clair
  var COULEURS = ["#ffff00", "#ff4d00", "#0000cc", "#ff0000", "#006600", "#ffffff", "#a8a8a8", "#88ff44"];
  var NEUTRE = "#a8a8a8";                 // pièces sans importance
  var PROFONDEUR = 0.4;                   // fuite de la perspective cavalière
  var SVG = "http://www.w3.org/2000/svg";

  // Axes des faces : x vers la droite, y vers l'arrière, z vers le haut
  var AXES = {
    U: [0, 0, 1], D: [0, 0, -1], R: [1, 0, 0],
    L: [-1, 0, 0], F: [0, -1, 0], B: [0, 1, 0],
  };

  // ── Matrices 3x3 (tableaux de 9, lignes) ─────────────────────
  function mul(a, b) {
    var r = new Array(9);
    for (var i = 0; i < 3; i++)
      for (var j = 0; j < 3; j++)
        r[i * 3 + j] = a[i * 3] * b[j] + a[i * 3 + 1] * b[3 + j] + a[i * 3 + 2] * b[6 + j];
    return r;
  }
  function app(m, v) {
    return [
      m[0] * v[0] + m[1] * v[1] + m[2] * v[2],
      m[3] * v[0] + m[4] * v[1] + m[5] * v[2],
      m[6] * v[0] + m[7] * v[1] + m[8] * v[2],
    ];
  }
  function rotation(axe, a) {               // Rodrigues, axe unitaire
    var c = Math.cos(a), s = Math.sin(a), t = 1 - c, x = axe[0], y = axe[1], z = axe[2];
    return [
      t * x * x + c, t * x * y - s * z, t * x * z + s * y,
      t * x * y + s * z, t * y * y + c, t * y * z - s * x,
      t * x * z - s * y, t * y * z + s * x, t * z * z + c,
    ];
  }
  function arrondir(m) { return m.map(function (v) { return Math.round(v); }); }
  var IDENTITE = [1, 0, 0, 0, 1, 0, 0, 0, 1];

  // ── Lecture des séquences ─────────────────────────────────────
  function lireSequence(seq) {
    var coups = [], prefixe = null, couches = 2;
    for (var i = 0; i < seq.length; i++) {
      var c = seq[i];
      if (c === " " || c === "\t" || c === "\n") { prefixe = null; continue; }
      if (c === "T" || c === "C" || c === "M" || c === "S") {
        prefixe = c; couches = 2;
        if (c === "T" && /[0-9]/.test(seq[i + 1] || "")) couches = Number(seq[++i]);
        continue;
      }
      if (c === "'") { if (coups.length) coups[coups.length - 1].n *= -1; continue; }
      if (/[0-9]/.test(c)) { if (coups.length) coups[coups.length - 1].n *= Number(c); continue; }
      var face = c.toUpperCase();
      if (!AXES[face]) continue;
      var type = c !== face ? "trois" : prefixe === "T" ? "large" : prefixe === "C" ? "cube"
        : prefixe === "M" ? "tranche" : prefixe === "S" ? "externes" : "face";
      coups.push({ face: face, type: type, couches: type === "trois" ? 3 : couches, n: 1 });
      prefixe = null;
    }
    return coups;
  }

  // Le coup touche-t-il ce cubie ? (d = position le long de l'axe)
  function concerne(coup, pos) {
    var a = AXES[coup.face], d = a[0] * pos[0] + a[1] * pos[1] + a[2] * pos[2];
    switch (coup.type) {
      case "face": return d > 1;
      case "large": case "trois": return d > 1.5 - coup.couches;
      case "tranche": return d > 0 && d < 1;
      case "externes": return Math.abs(d) > 1;
      case "cube": return true;
    }
    return false;
  }

  function quarts(coup) { return ((coup.n % 4) + 4) % 4; }

  // Écriture standard d'un coup (R, Rw, 2R, y…)
  function libelle(coup) {
    var n = coup.n, base;
    if (coup.type === "cube") {
      var rot = { R: ["x", 1], L: ["x", -1], U: ["y", 1], D: ["y", -1], F: ["z", 1], B: ["z", -1] }[coup.face];
      base = rot[0]; n *= rot[1];
    } else {
      base = {
        face: coup.face,
        large: (coup.couches > 2 ? coup.couches : "") + coup.face + "w",
        trois: "3" + coup.face + "w",
        tranche: "2" + coup.face,
        externes: "S" + coup.face,
      }[coup.type];
    }
    var q = ((n % 4) + 4) % 4;
    return base + (q === 2 ? "2" : q === 3 ? "'" : "");
  }

  // ── Le cube ──────────────────────────────────────────────────
  function creerCubies(faces) {
    var cubies = [], v = [-1.5, -0.5, 0.5, 1.5];
    function c(face, i) { var x = faces[face][i]; return x === undefined || x < 0 ? 6 : x; }
    v.forEach(function (x) { v.forEach(function (y) { v.forEach(function (z) {
      if (Math.max(Math.abs(x), Math.abs(y), Math.abs(z)) < 1) return;
      var autocollants = [];
      // Index des autocollants : lignes de haut en bas, face vue de devant
      if (z > 1) autocollants.push({ n: [0, 0, 1], c: c("u", (x + 1.5) + 4 * (1.5 - y)) });
      if (z < -1) autocollants.push({ n: [0, 0, -1], c: c("d", (x + 1.5) + 4 * (1.5 + y)) });
      if (x > 1) autocollants.push({ n: [1, 0, 0], c: c("r", 4 * (1.5 - z) + (1.5 + y)) });
      if (x < -1) autocollants.push({ n: [-1, 0, 0], c: c("l", 4 * (1.5 - z) + (1.5 - y)) });
      if (y < -1) autocollants.push({ n: [0, -1, 0], c: c("f", 4 * (1.5 - z) + (x + 1.5)) });
      if (y > 1) autocollants.push({ n: [0, 1, 0], c: c("b", 4 * (1.5 - z) + (1.5 - x)) });
      cubies.push({ pos: [x, y, z], rot: IDENTITE.slice(), autocollants: autocollants });
    }); }); });
    return cubies;
  }

  function appliquer(cubies, coup, sens) {
    var m = arrondir(rotation(AXES[coup.face], -sens * coup.n * Math.PI / 2));
    cubies.forEach(function (q) {
      if (!concerne(coup, q.pos)) return;
      q.pos = app(m, q.pos);
      q.rot = mul(m, q.rot);
    });
  }

  function copier(cubies) {
    return cubies.map(function (q) { return { pos: q.pos.slice(), rot: q.rot.slice(), autocollants: q.autocollants }; });
  }

  // Autocollants visibles : centre et normale dans le repère du cube
  function autocollantsVisibles(cubies) {
    var liste = [];
    cubies.forEach(function (q) {
      q.autocollants.forEach(function (a) {
        var n = app(q.rot, a.n);
        liste.push({ n: n, c: a.c, centre: [q.pos[0] + n[0] / 2, q.pos[1] + n[1] / 2, q.pos[2] + n[2] / 2] });
      });
    });
    return liste;
  }

  // ── Figure du cube (perspective cavalière, SVG) ──────────────
  var BASES = {                             // deux vecteurs du plan de chaque face
    "0,0,1": [[1, 0, 0], [0, 1, 0]],
    "0,-1,0": [[1, 0, 0], [0, 0, 1]],
    "1,0,0": [[0, 1, 0], [0, 0, 1]],
    "-1,0,0": [[0, 1, 0], [0, 0, 1]],
  };

  function figure(cubies, vue, couleurs) {
    if (vue === "dos") {                    // le cube vu de derrière : y2, puis vue de droite
      cubies = copier(cubies);
      appliquer(cubies, { face: "U", type: "cube", n: 2 }, 1);
    }
    var gauche = vue === "gauche", k = PROFONDEUR, marge = 0.06;
    var cote = gauche ? [-1, 0, 0] : [1, 0, 0];
    function projeter(p) {
      var fuite = k * (p[1] + 2);
      return [(p[0] + 2) + (gauche ? 4 * k - fuite : fuite) + marge, (2 - p[2]) + 4 * k - fuite + marge];
    }
    var taille = 4 + 4 * k + 2 * marge;
    var svg = document.createElementNS(SVG, "svg");
    svg.setAttribute("viewBox", "0 0 " + taille.toFixed(2) + " " + taille.toFixed(2));
    svg.setAttribute("class", "cube4-figure");
    svg.setAttribute("aria-hidden", "true");
    var visibles = [[0, 0, 1], [0, -1, 0], cote].map(String);
    autocollantsVisibles(cubies).forEach(function (a) {
      var cle = String(a.n.map(Math.round));
      if (visibles.indexOf(cle) < 0) return;
      var b = BASES[cle], c = a.centre;
      var pts = [[1, 1], [1, -1], [-1, -1], [-1, 1]].map(function (s) {
        return projeter([0, 1, 2].map(function (i) { return c[i] + 0.5 * (s[0] * b[0][i] + s[1] * b[1][i]); }))
          .map(function (v) { return v.toFixed(3); }).join(",");
      });
      var poly = document.createElementNS(SVG, "polygon");
      poly.setAttribute("points", pts.join(" "));
      poly.setAttribute("fill", couleurs[a.c] || NEUTRE);
      svg.appendChild(poly);
    });
    return svg;
  }

  // ── Pictogramme d'un coup ────────────────────────────────────
  // Couches touchées, numérotées 0 à 3 de la face « positive » de l'axe
  // (gauche → droite pour R/L, haut → bas pour U/D, devant → derrière pour F/B)
  function couchesTouchees(coup) {
    var c = [];
    for (var i = 0; i < 4; i++) {
      var d = 1.5 - i;                      // position le long de l'axe de la face
      var pos = AXES[coup.face].map(function (a) { return a * d; });
      if (concerne(coup, pos)) c.push(i);
    }
    // Numéros vus de devant (pour R, la couche 0 de l'axe est à droite)
    return c.map(function (i) { return { R: 3 - i, L: i, U: i, D: 3 - i, F: i, B: 3 - i }[coup.face]; })
      .sort(function (a, b) { return a - b; });
  }

  function pictogramme(coup) {
    var q = quarts(coup), double = q === 2, s = q === 3 ? -1 : 1;
    var trait = function (attrs) {
      var el = document.createElementNS(SVG, attrs.tag);
      Object.keys(attrs).forEach(function (k) { if (k !== "tag") el.setAttribute(k, attrs[k]); });
      return el;
    };
    var svg = trait({ tag: "svg", viewBox: "0 0 24 24", class: "coup-icone", "aria-hidden": "true" });
    svg.appendChild(trait({ tag: "rect", x: 1, y: 1, width: 22, height: 22, rx: 2.5, class: "coup-cadre" }));
    var couches = couchesTouchees(coup), pos = [4.5, 9.5, 14.5, 19.5];

    function pointe(x, y, dx, dy) {          // pointe de flèche en (x, y), direction (dx, dy)
      var px = -dy, py = dx, l = 2.6;
      var d = "M" + (x - dx * l + px * l) + " " + (y - dy * l + py * l) + "L" + x + " " + y +
        "L" + (x - dx * l - px * l) + " " + (y - dy * l - py * l);
      if (double) d += "M" + (x - dx * (l + 2.6) + px * l) + " " + (y - dy * (l + 2.6) + py * l) + "L" + (x - dx * 2.6) + " " + (y - dy * 2.6) +
        "L" + (x - dx * (l + 2.6) - px * l) + " " + (y - dy * (l + 2.6) - py * l);
      return trait({ tag: "path", d: d, class: "coup-fleche" });
    }

    if (coup.face === "F" || coup.face === "B") {
      // Rotation vue de face : cercle fléché (F horaire, B anti-horaire vu de devant)
      var horaire = (coup.face === "F" ? 1 : -1) * s > 0;
      var rayons = couches.length === 4 ? [8] : couches.map(function (i) { return [7.5, 4.2, 4.2, 7.5][i]; });
      rayons.filter(function (r, i, t) { return t.indexOf(r) === i; }).forEach(function (r) {
        // Arc de 300°, ouvert en haut, terminé par une pointe
        var a0 = -Math.PI / 2 + 0.5, a1 = a0 + 2 * Math.PI - 1;
        var x0 = 12 + r * Math.cos(a0), y0 = 12 + r * Math.sin(a0), x1 = 12 + r * Math.cos(a1), y1 = 12 + r * Math.sin(a1);
        svg.appendChild(trait({ tag: "path", d: "M" + x0 + " " + y0 + "A" + r + " " + r + " 0 1 1 " + x1 + " " + y1,
          class: "coup-arc" + (coup.face === "B" ? " coup-arriere" : "") }));
        // Tangente au bout de l'arc, dans le sens du mouvement
        var bx = horaire ? x1 : x0, by = horaire ? y1 : y0, a = horaire ? a1 : a0, sg = horaire ? 1 : -1;
        svg.appendChild(pointe(bx, by, -Math.sin(a) * sg, Math.cos(a) * sg));
      });
      return svg;
    }

    var vertical = coup.face === "R" || coup.face === "L";
    // Sens vu de devant : R monte, L descend, U part à gauche, D à droite
    var sens = { R: 1, L: -1, U: -1, D: 1 }[coup.face] * s;
    pos.forEach(function (p, i) {
      var actif = couches.indexOf(i) >= 0;
      var a = vertical ? { x1: p, y1: 3.5, x2: p, y2: 20.5 } : { x1: 3.5, y1: p, x2: 20.5, y2: p };
      if (actif) {
        // On raccourcit le trait côté pointe
        if (vertical) { if (sens > 0) a.y1 = 4.5; else a.y2 = 19.5; }
        else { if (sens > 0) a.x2 = 19.5; else a.x1 = 4.5; }
      }
      svg.appendChild(trait({ tag: "line", x1: a.x1, y1: a.y1, x2: a.x2, y2: a.y2, class: actif ? "coup-actif" : "coup-fixe" }));
      if (actif) svg.appendChild(vertical
        ? pointe(p, sens > 0 ? 3.5 : 20.5, 0, sens > 0 ? -1 : 1)
        : pointe(sens > 0 ? 20.5 : 3.5, p, sens > 0 ? 1 : -1, 0));
    });
    return svg;
  }

  function ligneFormule(coups) {
    var ligne = document.createElement("div");
    ligne.className = "formule";
    coups.forEach(function (coup) {
      var span = document.createElement("span");
      span.className = "coup";
      span.appendChild(pictogramme(coup));
      var l = document.createElement("span");
      l.className = "coup-lettre";
      l.textContent = libelle(coup);
      span.appendChild(l);
      ligne.appendChild(span);
    });
    return ligne;
  }

  // ── Mise en place d'un cas ───────────────────────────────────
  function construire(el) {
    var d = el.dataset;
    var couleurs = COULEURS.slice();
    if (d.colors) d.colors.split(",").forEach(function (s, i) {
      s = s.trim().replace(/^#|^0x/i, "");
      if (s && i !== 6) couleurs[i] = "#" + s;
    });
    var faces = {};
    ["u", "l", "f", "r", "b", "d"].forEach(function (f, i) {
      faces[f] = d[f] ? d[f].split(",").map(Number) : new Array(16).fill(i);
    });
    var coups = lireSequence(d.sequence || ""), solver = d.type !== "generator";
    var depart = creerCubies(faces);
    lireSequence(d.init || "").forEach(function (c) { appliquer(depart, c, 1); });
    var arrivee = copier(depart);
    if (solver) for (var i = coups.length - 1; i >= 0; i--) appliquer(depart, coups[i], -1);
    else coups.forEach(function (c) { appliquer(arrivee, c, 1); });

    var vues = (d.vues || "droite").split(",");
    var etats = d.etats || (coups.length ? "les-deux" : "fin");
    function etat(cubies, nom) {
      var g = document.createElement("div");
      g.className = "cube4-etat";
      g.setAttribute("role", "img");
      g.setAttribute("aria-label", "Cube " + nom + (vues.length > 1 ? " (" + vues.join(", ").replace("dos", "de dos") + ")" : ""));
      vues.forEach(function (v) {
        var f = figure(cubies, v, couleurs);
        if (v === "dos") f.classList.add("cube4-dos");
        g.appendChild(f);
      });
      return g;
    }
    el.textContent = "";
    if (etats !== "fin") el.appendChild(etat(depart, "au départ"));
    if (etats !== "debut") {
      var fin = etat(arrivee, coups.length ? "à l'arrivée" : "");
      if (etats === "les-deux") {               // la flèche reste avec l'état d'arrivée au retour à la ligne
        var fl = document.createElement("span");
        fl.className = "cube4-donne"; fl.textContent = "⇒"; fl.setAttribute("aria-hidden", "true");
        fin.insertBefore(fl, fin.firstChild);
      }
      el.appendChild(fin);
    }

    var fig = el.closest("figure"), texte = fig && fig.querySelector(".moves");
    if (texte && coups.length) {
      var ligne = ligneFormule(coups);
      ligne.setAttribute("aria-label", "Formule : " + texte.textContent.trim());
      texte.replaceWith(ligne);
    }
  }

  function demarrer() {
    document.querySelectorAll(".cube4").forEach(construire);
    // Lignes de formule seules (légende de la notation)
    document.querySelectorAll(".formule[data-formule]").forEach(function (el) {
      el.replaceWith(ligneFormule(lireSequence(el.dataset.formule)));
    });
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", demarrer);
  else demarrer();

  // Exporté pour les tests
  window.Cube4 = { lireSequence: lireSequence, libelle: libelle, creerCubies: creerCubies, appliquer: appliquer };
})();
