// ── Config ─────────────────────────────────────────────────────────────────
const API_BASE = window.location.origin;

// ── State ──────────────────────────────────────────────────────────────────
let state = {
data: null,          // parsed JSON input
lastResult: null,    // last API response
loading: false,
};

// ── DOM refs ───────────────────────────────────────────────────────────────
const $ = id => document.getElementById(id);
const dropzone      = $('dropzone');
const fileInput     = $('file-input');
const btnExample    = $('btn-example');
const btnClear      = $('btn-clear');
const btnGenerate   = $('btn-generate');
const btnLabel      = $('btn-label');
const planImg       = $('plan-img');
const emptyState    = $('empty-state');
const loader        = $('loader');
const loaderLabel   = $('loader-label');
const apiDot        = $('api-dot');
const apiStatus     = $('api-status');
const toast         = $('toast');

// ── API health check ───────────────────────────────────────────────────────
async function checkApi() {
try {
  const r = await fetch(`${API_BASE}/api/example`, { method: 'HEAD' });
  if (r.ok || r.status === 405) {
    apiDot.className = 'dot ok';
    apiStatus.textContent = 'api · connecté';
  } else throw new Error();
} catch {
  apiDot.className = 'dot err';
  apiStatus.textContent = 'api · hors ligne';
}
}
checkApi();

// ── Toast ──────────────────────────────────────────────────────────────────
let toastTimer;
function showToast(msg, type = 'ok') {
clearTimeout(toastTimer);
toast.textContent = msg;
toast.className = `toast ${type} show`;
toastTimer = setTimeout(() => toast.classList.remove('show'), 3500);
}

// ── Drag & drop ────────────────────────────────────────────────────────────
dropzone.addEventListener('dragover', e => {
e.preventDefault(); dropzone.classList.add('drag-over');
});
dropzone.addEventListener('dragleave', () => dropzone.classList.remove('drag-over'));
dropzone.addEventListener('drop', e => {
e.preventDefault(); dropzone.classList.remove('drag-over');
const file = e.dataTransfer.files[0];
if (file) loadFile(file);
});
fileInput.addEventListener('change', () => {
if (fileInput.files[0]) loadFile(fileInput.files[0]);
});

// ── Charger fichier ────────────────────────────────────────────────────────
function loadFile(file) {
const reader = new FileReader();
reader.onload = e => {
  try {
    const parsed = JSON.parse(e.target.result);
    applyData(parsed, file.name);
  } catch {
    showToast('JSON invalide', 'err');
  }
};
reader.readAsText(file);
}

btnExample.addEventListener('click', async () => {
try {
  const r = await fetch(`${API_BASE}/api/example`);
  if (!r.ok) throw new Error();
  const data = await r.json();
  applyData(data, 'eleves.json (exemple)');
} catch {
  showToast('Impossible de charger l\'exemple — API hors ligne ?', 'err');
}
});

function applyData(data, filename) {
if (!data.eleves || !Array.isArray(data.eleves)) {
  showToast('Format invalide : champ "eleves" manquant', 'err'); return;
}
state.data = data;
btnGenerate.disabled = false;
btnClear.disabled = false;

// Élèves preview
$('section-eleves').style.display = '';
const preview = $('eleves-preview');
preview.innerHTML = data.eleves.map(e => `<span>${e}</span>`).join('');

$('toolbar-info').textContent =
  `${data.eleves.length} élève(s) · ${(data.contraintes||[]).length} contrainte(s) · ${filename}`;

showToast(`${data.eleves.length} élèves chargés`, 'ok');
}

btnClear.addEventListener('click', () => {
state.data = null; state.lastResult = null;
btnGenerate.disabled = true; btnClear.disabled = true;
$('section-eleves').style.display = 'none';
$('section-results').style.display = 'none';
$('section-violations').style.display = 'none';
planImg.classList.remove('visible');
emptyState.style.display = '';
$('toolbar-info').textContent = 'Aucun plan généré';
$('toolbar-dims').textContent = '';
fileInput.value = '';
});

// ── Générer ────────────────────────────────────────────────────────────────
btnGenerate.addEventListener('click', generate);

async function generate() {
if (!state.data || state.loading) return;
state.loading = true;
btnGenerate.disabled = true;
btnLabel.textContent = '⏳ Calcul…';
emptyState.style.display = 'none';
planImg.classList.remove('visible');
loader.classList.add('active');

// Animate loader label
const steps = [
  'Initialisation du placement…',
  'Hill-climbing en cours…',
  'Évaluation des contraintes…',
  'Recherche de la meilleure solution…',
  'Finalisation…',
];
let si = 0;
const stepTimer = setInterval(() => {
  loaderLabel.textContent = steps[Math.min(si++, steps.length - 1)];
}, 800);

try {
  const payload = {
    eleves: state.data.eleves,
    contraintes: (state.data.contraintes || []).map(c => ({
      eleve: c.eleve,
      pas_cote: c.pas_cote || [],
      pas_ensemble: c.pas_ensemble || [],
      intervalle_rang: c.intervalle_rang || null,
      colonne: c.colonne || null,
    })),
    nb_redemarrages: parseInt($('param-restarts').value) || 30,
    nb_iterations:   parseInt($('param-iters').value)    || 3000,
    seed:            parseInt($('param-seed').value)     ?? 42,
  };

  const r = await fetch(`${API_BASE}/api/generate`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  });

  if (!r.ok) {
    const err = await r.json().catch(() => ({}));
    throw new Error(err.detail || `HTTP ${r.status}`);
  }

  const result = await r.json();
  state.lastResult = result;
  renderResult(result);

} catch (err) {
  showToast(`Erreur : ${err.message}`, 'err');
  emptyState.style.display = '';
} finally {
  clearInterval(stepTimer);
  loader.classList.remove('active');
  state.loading = false;
  btnGenerate.disabled = false;
  btnLabel.textContent = '⚡ Générer';
}
}

// ── Afficher résultat ──────────────────────────────────────────────────────
function renderResult(result) {
// Image
const src = `data:image/jpeg;base64,${result.image_base64}`;
planImg.src = src;
planImg.classList.add('visible');

// Stats
const scoreEl  = $('stat-score');
const violEl   = $('stat-viol');
const fillEl   = $('score-fill');

scoreEl.textContent = `${result.score}/5`;
scoreEl.className = 'stat-val ' +
  (result.score === 5 ? 'score-5' : result.score <= 2 ? 'score-low' : '');

violEl.textContent = result.nb_violations;
violEl.className   = 'stat-val ' + (result.nb_violations === 0 ? 'score-5' : 'score-low');

const pct = (result.score / 5) * 100;
fillEl.style.width = pct + '%';
fillEl.className   = 'score-fill ' +
  (result.score === 5 ? 'full' : result.score <= 2 ? 'low' : '');

$('section-results').style.display = '';

// Violations
const vContainer = $('violations-container');
if (result.violations.length === 0) {
  vContainer.innerHTML = '<div class="no-violations">✓ Toutes les contraintes sont respectées</div>';
} else {
  vContainer.innerHTML = result.violations
    .map(v => `<div class="violation-item">${v}</div>`)
    .join('');
}
$('section-violations').style.display = '';

// Toolbar
const nb = Object.keys(result.placement).length;
$('toolbar-info').textContent = `Plan généré · ${nb} élèves placés · Score ${result.score}/5`;
$('toolbar-dims').textContent = 'A4 portrait · 794×1123px';

showToast(
  result.score === 5
    ? `✓ Score parfait 5/5 — aucune violation`
    : `Plan généré · Score ${result.score}/5 · ${result.nb_violations} violation(s)`,
  result.score >= 4 ? 'ok' : 'err'
);
}

// ── Téléchargements ────────────────────────────────────────────────────────
$('btn-dl-img').addEventListener('click', () => {
if (!state.lastResult) return;
const a = document.createElement('a');
a.href = `data:image/jpeg;base64,${state.lastResult.image_base64}`;
a.download = `plan_de_classe_${state.lastResult.score}.jpg`;
a.click();
});

$('btn-dl-json').addEventListener('click', () => {
if (!state.lastResult) return;
const payload = {
  score: state.lastResult.score,
  nb_violations: state.lastResult.nb_violations,
  violations: state.lastResult.violations,
  placement: state.lastResult.placement,
};
const blob = new Blob([JSON.stringify(payload, null, 2)], { type: 'application/json' });
const a = document.createElement('a');
a.href = URL.createObjectURL(blob);
a.download = `plan_de_classe_${state.lastResult.score}.json`;
a.click();
});