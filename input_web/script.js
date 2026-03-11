// ─── State ────────────────────────────────────────────────
let eleves = [];
let contraintes = [];

// ─── Données exemple ──────────────────────────────────────
const EXEMPLE = {
  eleves: [
    "BELLO Yi Nuo","BERTHIER Hector","BICLET Guillaume","BOUQUET Cléophée",
    "BRUNET Marc","BRUNET Alice","BURTIN Pauline","CLEMENTIN César",
    "DEUCHER Hortense","ESCOFFIER Pierre","GREGET Abel","HAJJAR Sébastien",
    "DE LA FOUCHARDIERE Louise","LACHAT Gauthier","LAGIER Maximilien",
    "LASBLEIZ Colombe","LEE Naeun","LEGRIS Grégoire","LEYRE Juliette",
    "MOURROUX Clément","PAILLARD Louise","DE PIREY Aubin",
    "POINT-MULON Aliénor","RAMBEAU Apolline","REGNIER Lucie","RICARD Ombline",
    "RIPOLL-GRANJOUX Astrid","SERANE Arnaud","VAILLANT Camille",
    "VALÉRY Enguerrand","VETILLART Louise","YANG Winston"
  ],
  contraintes: [
    { eleve:"BELLO Yi Nuo",      pas_cote:["BERTHIER Hector","BICLET Guillaume"], pas_ensemble:[], intervalle_rang:null, colonne:null },
    { eleve:"BERTHIER Hector",   pas_cote:["BELLO Yi Nuo"],  pas_ensemble:["BOUQUET Cléophée"], intervalle_rang:null, colonne:null },
    { eleve:"BOUQUET Cléophée",  pas_cote:[],                pas_ensemble:["BERTHIER Hector"],  intervalle_rang:[1,2], colonne:null },
    { eleve:"BRUNET Marc",       pas_cote:["BRUNET Alice"],  pas_ensemble:[],                   intervalle_rang:null, colonne:1 },
    { eleve:"LAGIER Maximilien", pas_cote:["LASBLEIZ Colombe"], pas_ensemble:[], intervalle_rang:null, colonne:null }
  ]
};

// ─── Helpers ──────────────────────────────────────────────
function toast(msg) {
  const el = document.getElementById('toast');
  el.textContent = msg;
  el.classList.add('show');
  setTimeout(() => el.classList.remove('show'), 2400);
}

function refreshSelects() {
  const sels = ['sel-eleve','sel-pas-cote','sel-pas-ensemble'];
  sels.forEach(id => {
    const sel = document.getElementById(id);
    const prev = id === 'sel-eleve'
      ? sel.value
      : Array.from(sel.selectedOptions).map(o => o.value);
    sel.innerHTML = id === 'sel-eleve' ? '<option value="">— Choisir un élève —</option>' : '';
    eleves.forEach(e => {
      const opt = document.createElement('option');
      opt.value = e; opt.textContent = e;
      sel.appendChild(opt);
    });
    if (id === 'sel-eleve') {
      sel.value = prev;
    } else {
      Array.from(sel.options).forEach(o => {
        if (prev.includes(o.value)) o.selected = true;
      });
    }
  });
}

function refreshElevesList() {
  const list = document.getElementById('eleves-list');
  list.innerHTML = '';
  eleves.forEach((e, i) => {
    const tag = document.createElement('div');
    tag.className = 'eleve-tag';
    tag.innerHTML = `<span>${e}</span><button onclick="supprimerEleve(${i})" title="Supprimer">×</button>`;
    list.appendChild(tag);
  });
  document.getElementById('badge-eleves').textContent = eleves.length;
}

function refreshContraintesList() {
  const list = document.getElementById('contraintes-list');
  list.innerHTML = '';
  document.getElementById('badge-contraintes').textContent = contraintes.length;

  if (contraintes.length === 0) {
    list.innerHTML = `<div class="empty-state">
      <svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5"><path d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2"/></svg>
      Aucune contrainte définie</div>`;
    return;
  }

  const wrap = document.createElement('div');
  wrap.className = 'contraintes-list';
  contraintes.forEach((c, i) => {
    const item = document.createElement('div');
    item.className = 'contrainte-item';
    let chips = '';
    c.pas_cote.forEach(n => chips += `<span class="chip cote">≠ côté: ${n}</span>`);
    c.pas_ensemble.forEach(n => chips += `<span class="chip ensemble">≠ col: ${n}</span>`);
    if (c.intervalle_rang) chips += `<span class="chip rang">R${c.intervalle_rang[0]}→R${c.intervalle_rang[1]}</span>`;
    if (c.colonne) chips += `<span class="chip col">Col. ${c.colonne}</span>`;
    if (!chips) chips = `<span class="chip" style="background:#f0f0f0;color:#aaa;border-color:#e0e0e0">aucune restriction</span>`;
    item.innerHTML = `
      <div class="contrainte-item-body">
        <div class="contrainte-nom">${c.eleve}</div>
        <div class="contrainte-chips">${chips}</div>
      </div>
      <button class="btn-del" onclick="supprimerContrainte(${i})" title="Supprimer">×</button>`;
    wrap.appendChild(item);
  });
  list.appendChild(wrap);
}

function buildJSON() {
  return { eleves, contraintes };
}

function syntaxHighlight(json) {
  return json
    .replace(/("(\\u[a-zA-Z0-9]{4}|\\[^u]|[^\\"])*"(\s*:)?|\b(true|false|null)\b|-?\d+\.?\d*([eE][+-]?\d+)?)/g, match => {
      if (/^"/.test(match)) {
        if (/:$/.test(match)) return `<span class="key">${match}</span>`;
        return `<span class="str">${match}</span>`;
      }
      if (/null/.test(match)) return `<span class="null">${match}</span>`;
      return `<span class="num">${match}</span>`;
    });
}

function refreshPreview() {
  const data = buildJSON();
  const raw = JSON.stringify(data, null, 2);
  document.getElementById('json-preview').innerHTML = syntaxHighlight(raw);
  document.getElementById('stat-eleves').textContent = eleves.length;
  document.getElementById('stat-contraintes').textContent = contraintes.length;
  document.getElementById('stat-libres').textContent = Math.max(0, 32 - eleves.length);
}

// ─── Actions élèves ───────────────────────────────────────
function ajouterEleve() {
  const inp = document.getElementById('input-eleve');
  const val = inp.value.trim();
  if (!val) { toast('Entrez un nom d\'élève'); return; }
  if (eleves.includes(val)) { toast('Cet élève existe déjà'); return; }
  if (eleves.length >= 32) { toast('Maximum 32 élèves (32 places disponibles)'); return; }
  eleves.push(val);
  inp.value = '';
  inp.focus();
  refreshElevesList();
  refreshSelects();
  refreshPreview();
}

function supprimerEleve(i) {
  const nom = eleves[i];
  eleves.splice(i, 1);
  // Nettoyer les contraintes qui référencent cet élève
  contraintes = contraintes.filter(c => c.eleve !== nom);
  contraintes.forEach(c => {
    c.pas_cote = c.pas_cote.filter(n => n !== nom);
    c.pas_ensemble = c.pas_ensemble.filter(n => n !== nom);
  });
  refreshElevesList();
  refreshSelects();
  refreshContraintesList();
  refreshPreview();
}

// ─── Actions contraintes ──────────────────────────────────
function ajouterContrainte() {
  const eleve = document.getElementById('sel-eleve').value;
  if (!eleve) { toast('Sélectionnez un élève'); return; }

  const pasCote = Array.from(document.getElementById('sel-pas-cote').selectedOptions).map(o => o.value);
  const pasEnsemble = Array.from(document.getElementById('sel-pas-ensemble').selectedOptions).map(o => o.value);
  const rangMin = document.getElementById('rang-min').value;
  const rangMax = document.getElementById('rang-max').value;
  const col = document.querySelector('input[name="col"]:checked').value;

  let intervalle_rang = null;
  if (rangMin && rangMax) {
    const mn = parseInt(rangMin), mx = parseInt(rangMax);
    if (mn > mx) { toast('Rang min doit être ≤ rang max'); return; }
    if (mn < 1 || mx > 6) { toast('Les rangs sont entre 1 et 6'); return; }
    intervalle_rang = [mn, mx];
  }

  // Remplacer si existe déjà
  const idx = contraintes.findIndex(c => c.eleve === eleve);
  const contrainte = {
    eleve,
    pas_cote: pasCote,
    pas_ensemble: pasEnsemble,
    intervalle_rang,
    colonne: col ? parseInt(col) : null
  };

  if (idx >= 0) {
    contraintes[idx] = contrainte;
    toast('Contrainte mise à jour');
  } else {
    contraintes.push(contrainte);
    toast('Contrainte ajoutée');
  }

  // Reset form
  document.getElementById('sel-eleve').value = '';
  document.querySelectorAll('.multi-select option').forEach(o => o.selected = false);
  document.getElementById('rang-min').value = '';
  document.getElementById('rang-max').value = '';
  document.getElementById('col-none').checked = true;

  refreshContraintesList();
  refreshPreview();
}

function supprimerContrainte(i) {
  contraintes.splice(i, 1);
  refreshContraintesList();
  refreshPreview();
}

// ─── Export ───────────────────────────────────────────────
function exporterJSON() {
  if (eleves.length === 0) { toast('Ajoutez des élèves d\'abord'); return; }
  const data = buildJSON();
  const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' });
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob);
  a.download = 'eleves.json';
  a.click();
  toast('eleves.json téléchargé ✓');
}

function copierJSON() {
  const data = buildJSON();
  navigator.clipboard.writeText(JSON.stringify(data, null, 2))
    .then(() => toast('JSON copié dans le presse-papiers ✓'))
    .catch(() => toast('Erreur de copie'));
}

function toutReinitialiser() {
  if (eleves.length === 0 && contraintes.length === 0) return;
  eleves = [];
  contraintes = [];
  refreshElevesList();
  refreshSelects();
  refreshContraintesList();
  refreshPreview();
  toast('Données réinitialisées');
}

function chargerExemple() {
  eleves = [...EXEMPLE.eleves];
  contraintes = EXEMPLE.contraintes.map(c => ({ ...c,
    pas_cote: [...c.pas_cote],
    pas_ensemble: [...c.pas_ensemble],
    intervalle_rang: c.intervalle_rang ? [...c.intervalle_rang] : null
  }));
  refreshElevesList();
  refreshSelects();
  refreshContraintesList();
  refreshPreview();
  toast('Exemple chargé (32 élèves, 5 contraintes) ✓');
}

// ─── Init ─────────────────────────────────────────────────
eleves = [...EXEMPLE.eleves];
refreshElevesList();
refreshSelects();
refreshPreview();