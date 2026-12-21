/* ──────────────────────────────────────────────────────────────
   Animations de Rubik's cube 4x4.

   Reproduit le rendu des animations de la page francocube
   (méthode de Chris Hardwick, adaptée par Cyril Castella) à partir
   des mêmes paramètres : séquence, type « solver » ou « generator »,
   séquence initiale, couleurs de chaque autocollant, palette et
   angles de vue. Le code est écrit pour ce site.

   Paramètres d'un élément <div class="cube4"> :
     data-sequence  séquence animée
     data-type      "solver"    : l'état de départ est l'inverse de la
                                  séquence, on arrive à l'état décrit
                    "generator" : on part de l'état décrit
     data-init      séquence appliquée avant, sans animation
     data-u, -l, -f, -r, -b, -d   16 couleurs par face (lecture en
                    lignes, face vue de devant), 6 = gris
     data-colors    palette (index 0 à 7)
     data-angles    angles de vue X,Y,Z en degrés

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
  var COULEURS = [
    [1.0, 1.0, 0.0], [1.0, 0.3, 0.0], [0.0, 0.0, 0.8], [1.0, 0.0, 0.0],
    [0.0, 0.4, 0.0], [1.0, 1.0, 1.0], [0.375, 0.375, 0.375], [0.5, 1.0, 0.25],
  ];
  var INTERIEUR = [0.1, 0.1, 0.1];
  var RECUL = 7;                          // distance de la caméra
  var FOCALE = 1 / Math.tan(45 / 2);      // même champ que l'original
  var DUREE_QUART = 300;                  // ms par quart de tour

  // Lumières (repère caméra) : ambiante + directionnelles
  function norm(v) { var n = Math.hypot(v[0], v[1], v[2]); return [v[0] / n, v[1] / n, v[2] / n]; }
  var L1 = norm([1, 1, 1]), L2 = norm([-1, -1, -1]), L3 = norm([1, -1, 1]),
      L4 = norm([0, 1, -1]), L5 = norm([0, -1, 1]);
  var LUMIERES_AUTOCOLLANT = [L1, L2, L4, L5];
  var LUMIERES_CORPS = [L1, L2, L3, L4];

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
    if (Math.abs(n) % 4 === 0) return "↻";
    var q = ((n % 4) + 4) % 4;
    return base + (q === 2 ? "2" : q === 3 ? "'" : "");
  }

  // ── Le cube ──────────────────────────────────────────────────
  function creerCubies(faces) {
    var cubies = [], v = [-1.5, -0.5, 0.5, 1.5];
    function c(face, i) { var x = faces[face][i]; return x === undefined || x < 0 ? -1 : x; }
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

  // ── Rendu ────────────────────────────────────────────────────
  var FACES = [[1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1]];

  function base(n) {                       // deux vecteurs du plan de la face
    var u = Math.abs(n[0]) > 0.5 ? [0, 1, 0] : [1, 0, 0];
    var w = [n[1] * u[2] - n[2] * u[1], n[2] * u[0] - n[0] * u[2], n[0] * u[1] - n[1] * u[0]];
    return [u, w];
  }

  function eclairage(couleur, n, lumieres) {
    var k = 0.8;
    lumieres.forEach(function (l) { k += 0.8 * Math.max(0, n[0] * l[0] + n[1] * l[1] + n[2] * l[2]); });
    return "rgb(" + couleur.map(function (x) { return Math.round(Math.min(1, x * k) * 255); }).join(",") + ")";
  }

  function Animation(el) {
    var self = this;
    this.el = el;
    var d = el.dataset;
    this.couleurs = COULEURS.slice();
    if (d.colors) d.colors.split(",").forEach(function (s, i) {
      s = s.trim().replace(/^#|^0x/i, "");
      if (s) self.couleurs[i] = [0, 2, 4].map(function (k) { return parseInt(s.substr(k, 2), 16) / 255; });
    });
    this.faces = {};
    ["u", "l", "f", "r", "b", "d"].forEach(function (f, i) {
      self.faces[f] = d[f] ? d[f].split(",").map(Number) : new Array(16).fill(i);
    });
    var angles = (d.angles || "-45,-36,-30").split(",").map(function (a) { return Number(a) * Math.PI / 180; });
    // Caméra = Rz · Ry · Rx, comme l'original
    this.camera = mul(rotation([0, 0, 1], angles[2]), mul(rotation([0, 1, 0], angles[1]), rotation([1, 0, 0], angles[0])));
    this.solver = d.type !== "generator";
    this.coups = lireSequence(d.sequence || "");
    this.init = lireSequence(d.init || "");
    this.curseur = 0;
    this.lecture = false;
    this.anim = null;

    this.construireInterface();
    this.positionner(0);
  }

  Animation.prototype.construireInterface = function () {
    var self = this, el = this.el;
    var canvas = document.createElement("canvas");
    canvas.className = "cube4-vue";
    canvas.setAttribute("role", "img");
    canvas.setAttribute("aria-label", "Animation du cube 4x4");
    el.appendChild(canvas);
    this.canvas = canvas;
    this.ctx = canvas.getContext("2d");

    var barre = document.createElement("div");
    barre.className = "cube4-barre";
    function bouton(texte, titre, action) {
      var b = document.createElement("button");
      b.type = "button"; b.textContent = texte; b.title = titre; b.setAttribute("aria-label", titre);
      b.addEventListener("click", action);
      barre.appendChild(b);
      return b;
    }
    bouton("⏮", "Revenir au début", function () { self.stop(); self.positionner(0); });
    this.btnLecture = bouton("▶", "Lecture", function () { self.lecture ? self.stop() : self.jouer(); });
    var piste = document.createElement("input");
    piste.type = "range"; piste.min = 0; piste.max = this.coups.length; piste.value = 0;
    piste.className = "cube4-piste"; piste.setAttribute("aria-label", "Avancement");
    piste.addEventListener("input", function () { self.stop(); self.positionner(Number(piste.value)); });
    barre.appendChild(piste);
    this.piste = piste;
    bouton("◀", "Coup précédent", function () { self.stop(); if (self.curseur > 0) self.animer(self.curseur - 1); });
    bouton("▶", "Coup suivant", function () { self.stop(); if (self.curseur < self.coups.length) self.animer(self.curseur + 1); });
    el.appendChild(barre);

    // Ligne de séquence : la légende de la figure si elle existe
    var figure = el.closest("figure");
    var ligne = figure && figure.querySelector(".moves");
    if (!ligne) { ligne = document.createElement("p"); ligne.className = "moves"; el.appendChild(ligne); }
    ligne.textContent = "";
    this.etiquettes = this.coups.map(function (coup, i) {
      var s = document.createElement("span");
      s.className = "coup";
      s.textContent = libelle(coup);
      if (s.textContent === "↻") s.title = "Tour complet du cube, pour le voir sous tous les angles";
      s.addEventListener("click", function () { self.stop(); self.positionner(i + 1); });
      ligne.appendChild(s);
      ligne.appendChild(document.createTextNode(" "));
      return s;
    });

    // Glisser pour tourner la vue
    var dernier = null;
    canvas.addEventListener("pointerdown", function (e) { dernier = [e.clientX, e.clientY]; canvas.setPointerCapture(e.pointerId); });
    canvas.addEventListener("pointermove", function (e) {
      if (!dernier) return;
      var dx = e.clientX - dernier[0], dy = e.clientY - dernier[1];
      dernier = [e.clientX, e.clientY];
      var t = canvas.clientWidth || 1;
      self.camera = mul(mul(rotation([0, 1, 0], dx * 2 * Math.PI / t), rotation([1, 0, 0], dy * 2 * Math.PI / t)), self.camera);
      self.dessiner();
    });
    function fin() { dernier = null; }
    canvas.addEventListener("pointerup", fin);
    canvas.addEventListener("pointercancel", fin);

    new ResizeObserver(function () { self.dessiner(); }).observe(canvas);
  };

  // État du cube après « n » coups de la séquence
  Animation.prototype.positionner = function (n) {
    var self = this;
    this.cubies = creerCubies(this.faces);
    this.init.forEach(function (c) { appliquer(self.cubies, c, 1); });
    if (this.solver) {
      for (var i = this.coups.length - 1; i >= n; i--) appliquer(this.cubies, this.coups[i], -1);
    } else {
      for (var j = 0; j < n; j++) appliquer(this.cubies, this.coups[j], 1);
    }
    this.curseur = n;
    this.enCours = null;
    this.majInterface();
    this.dessiner();
  };

  // Anime le passage du curseur actuel à « cible » (un coup d'écart)
  Animation.prototype.animer = function (cible, suite) {
    var self = this, avance = cible > this.curseur;
    var coup = this.coups[avance ? this.curseur : cible];
    var duree = DUREE_QUART * Math.abs(coup.n);
    var debut = performance.now();
    cancelAnimationFrame(this.anim);
    function etape(t) {
      var p = Math.min(1, (t - debut) / duree);
      self.enCours = { coup: coup, angle: -(avance ? 1 : -1) * coup.n * p * Math.PI / 2 };
      self.dessiner();
      if (p < 1) { self.anim = requestAnimationFrame(etape); return; }
      appliquer(self.cubies, coup, avance ? 1 : -1);
      self.enCours = null;
      self.curseur = cible;
      self.majInterface();
      self.dessiner();
      if (suite) suite();
    }
    this.anim = requestAnimationFrame(etape);
  };

  Animation.prototype.jouer = function () {
    var self = this;
    if (this.curseur >= this.coups.length) this.positionner(0);
    this.lecture = true;
    this.majInterface();
    (function suivant() {
      if (!self.lecture) return;
      if (self.curseur >= self.coups.length) { self.lecture = false; self.majInterface(); return; }
      self.animer(self.curseur + 1, suivant);
    })();
  };

  Animation.prototype.stop = function () {
    if (!this.lecture && !this.enCours) return;
    this.lecture = false;
    cancelAnimationFrame(this.anim);
    if (this.enCours) this.positionner(this.curseur);
    this.majInterface();
  };

  Animation.prototype.majInterface = function () {
    var self = this;
    this.btnLecture.textContent = this.lecture ? "❚❚" : "▶";
    this.btnLecture.title = this.lecture ? "Pause" : "Lecture";
    this.piste.value = this.curseur;
    this.etiquettes.forEach(function (s, i) {
      s.classList.toggle("fait", i < self.curseur);
      s.classList.toggle("actuel", i === self.curseur - 1);
    });
  };

  Animation.prototype.dessiner = function () {
    var canvas = this.canvas, ctx = this.ctx;
    var taille = canvas.clientWidth, dpr = window.devicePixelRatio || 1;
    if (!taille) return;
    if (canvas.width !== Math.round(taille * dpr)) { canvas.width = canvas.height = Math.round(taille * dpr); }
    var W = canvas.width, cam = this.camera, couleurs = this.couleurs;
    ctx.clearRect(0, 0, W, W);

    var enCours = this.enCours, rotAnim = enCours ? rotation(AXES[enCours.coup.face], enCours.angle) : null;

    function projeter(p) {
      var z = p[2] - RECUL;
      return [(1 + FOCALE * p[0] / -z) * W / 2, (1 - FOCALE * p[1] / -z) * W / 2];
    }

    var dessins = this.cubies.map(function (q) {
      var m = q.rot, centre = q.pos;
      if (rotAnim && concerne(enCours.coup, q.pos)) { m = mul(rotAnim, m); centre = app(rotAnim, centre); }
      var mc = mul(cam, m), cc = app(cam, centre);
      return { q: q, mc: mc, cc: cc, dist: Math.hypot(cc[0], cc[1], cc[2] - RECUL) };
    });
    dessins.sort(function (a, b) { return b.dist - a.dist; });

    dessins.forEach(function (d) {
      var mc = d.mc, cc = d.cc;
      function polygone(nLocal, demi, decalage) {
        var n = app(mc, nLocal), b = base(nLocal), u = app(mc, b[0]), w = app(mc, b[1]);
        var c = [cc[0] + n[0] * decalage, cc[1] + n[1] * decalage, cc[2] + n[2] * decalage];
        var vue = [-c[0], -c[1], RECUL - c[2]];
        if (n[0] * vue[0] + n[1] * vue[1] + n[2] * vue[2] <= 0) return null;
        ctx.beginPath();
        [[1, 1], [1, -1], [-1, -1], [-1, 1]].forEach(function (s, i) {
          var pt = projeter([c[0] + demi * (s[0] * u[0] + s[1] * w[0]), c[1] + demi * (s[0] * u[1] + s[1] * w[1]), c[2] + demi * (s[0] * u[2] + s[1] * w[2])]);
          if (i) ctx.lineTo(pt[0], pt[1]); else ctx.moveTo(pt[0], pt[1]);
        });
        ctx.closePath();
        return n;
      }
      FACES.forEach(function (f) {
        var n = polygone(f, 0.5, 0.5);
        if (!n) return;
        ctx.fillStyle = eclairage(INTERIEUR, n, LUMIERES_CORPS);
        ctx.fill();
        ctx.strokeStyle = ctx.fillStyle; ctx.lineWidth = 1; ctx.stroke();
      });
      d.q.autocollants.forEach(function (a) {
        if (a.c < 0) return;
        var n = polygone(a.n, 0.4, 0.501);
        if (!n) return;
        ctx.fillStyle = eclairage(couleurs[a.c] || couleurs[6], n, LUMIERES_AUTOCOLLANT);
        ctx.fill();
      });
    });
  };

  function demarrer() {
    document.querySelectorAll(".cube4").forEach(function (el) { new Animation(el); });
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", demarrer);
  else demarrer();

  // Exporté pour les tests
  window.Cube4 = { lireSequence: lireSequence, libelle: libelle, creerCubies: creerCubies, appliquer: appliquer };
})();
