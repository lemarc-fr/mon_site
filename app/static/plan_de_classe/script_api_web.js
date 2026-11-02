/* Plan de classe : édition des élèves et contraintes, appel de l'API de génération. */
(function () {
  const API = window.PDC_API_BASE;  // préfixe du blueprint, défini par le template
  const MAX_ELEVES = 32;
  const CLE_STOCKAGE = 'plan_de_classe';

  const ELEVES_PAR_DEFAUT = [
    "BELLO Yi Nuo", "BERTHIER Hector", "BICLET Guillaume", "BOUQUET Cléophée",
    "BRUNET Marc", "BRUNET Alice", "BURTIN Pauline", "CLEMENTIN César",
    "DEUCHER Hortense", "ESCOFFIER Pierre", "GREGET Abel", "HAJJAR Sébastien",
    "DE LA FOUCHARDIERE Louise", "LACHAT Gauthier", "LAGIER Maximilien",
    "LASBLEIZ Colombe", "LEE Naeun", "LEGRIS Grégoire", "LEYRE Juliette",
    "MOURROUX Clément", "PAILLARD Louise", "DE PIREY Aubin",
    "POINT-MULON Aliénor", "RAMBEAU Apolline", "REGNIER Lucie", "RICARD Ombline",
    "RIPOLL-GRANJOUX Astrid", "SERANE Arnaud", "VAILLANT Camille",
    "VALÉRY Enguerrand", "VETILLART Louise", "YANG Winston",
  ];

  const VOISINAGES = {
    voisin_table: 'même table',
    voisin_devant_derriere: 'devant / derrière',
    a_cote: "de l'autre côté de l'allée",
    diagonale: 'en diagonale',
  };

  let eleves = [];
  let contraintes = [];
  let dernierResultat = null;
  let enCours = false;

  const $ = id => document.getElementById(id);

  /* ── Stockage local ─────────────────────────────────── */
  function sauvegarder() {
    try { localStorage.setItem(CLE_STOCKAGE, JSON.stringify({ eleves, contraintes })); } catch (e) {}
  }

  function restaurer() {
    try {
      const data = JSON.parse(localStorage.getItem(CLE_STOCKAGE));
      if (data && Array.isArray(data.eleves)) return data;
    } catch (e) {}
    return null;
  }

  /* ── Messages ───────────────────────────────────────── */
  // Message en texte simple sous les boutons (type : secondary, success, warning, danger)
  function message(texte, type = 'secondary') {
    const zone = $('message');
    zone.innerHTML = '';
    if (!texte) return;
    const classe = { danger: 'form-error', warning: 'form-error', success: 'note text-success' }[type] || 'note';
    if (Array.isArray(texte)) {
      const ul = document.createElement('ul');
      ul.className = `${classe} mb-0 ps-3`;
      texte.forEach(t => { const li = document.createElement('li'); li.textContent = t; ul.appendChild(li); });
      zone.appendChild(ul);
    } else {
      const p = document.createElement('p');
      p.className = `${classe} mb-0`;
      p.textContent = texte;
      zone.appendChild(p);
    }
  }

  /* ── Normalisation ──────────────────────────────────── */
  function normaliserContrainte(c) {
    return {
      eleve: c.eleve,
      pas_cote: [...(c.pas_cote || [])],
      pas_ensemble: [...(c.pas_ensemble || [])],
      intervalle_rang: c.intervalle_rang ? [...c.intervalle_rang] : null,
      colonne: c.colonne ?? null,
      doit_etre_a_cote_de: c.doit_etre_a_cote_de
        ? { eleve: c.doit_etre_a_cote_de.eleve, type: c.doit_etre_a_cote_de.type }
        : null,
    };
  }

  // Contraintes sans les élèves absents de la liste (on garde l'original : un nom
  // en cours de correction ne doit pas faire perdre sa contrainte)
  function contraintesValides() {
    const present = new Set(eleves);
    return contraintes
      .filter(c => present.has(c.eleve))
      .map(c => ({
        ...normaliserContrainte(c),
        pas_cote: c.pas_cote.filter(n => present.has(n)),
        pas_ensemble: c.pas_ensemble.filter(n => present.has(n)),
        doit_etre_a_cote_de: c.doit_etre_a_cote_de && present.has(c.doit_etre_a_cote_de.eleve)
          ? { ...c.doit_etre_a_cote_de } : null,
      }));
  }

  function chargerDonnees(data) {
    eleves = [...new Set((data.eleves || []).map(e => e.trim()).filter(Boolean))].slice(0, MAX_ELEVES);
    contraintes = (data.contraintes || []).map(normaliserContrainte);
    $('eleves').value = eleves.join('\n');
    resetFormulaire();
    toutRafraichir();
  }

  /* ── Élèves ─────────────────────────────────────────── */
  function lireEleves() {
    const lignes = $('eleves').value.split('\n').map(l => l.trim()).filter(Boolean);
    const uniques = [...new Set(lignes)];
    eleves = uniques.slice(0, MAX_ELEVES);

    const nb = $('nb-eleves');
    if (uniques.length > MAX_ELEVES) {
      nb.textContent = `(${uniques.length} — seuls les ${MAX_ELEVES} premiers seront placés)`;
      nb.classList.add('text-danger');
    } else {
      nb.textContent = `(${eleves.length})`;
      nb.classList.remove('text-danger');
    }
    if (lignes.length !== uniques.length) {
      nb.textContent += ' · doublons ignorés';
    }
  }

  function remplirSelect(select, vide) {
    const avant = select.value;
    select.innerHTML = '';
    const opt0 = document.createElement('option');
    opt0.value = ''; opt0.textContent = vide;
    select.appendChild(opt0);
    eleves.forEach(e => {
      const opt = document.createElement('option');
      opt.value = e; opt.textContent = e;
      select.appendChild(opt);
    });
    select.value = eleves.includes(avant) ? avant : '';
  }

  function remplirCases(conteneur) {
    const coches = new Set([...conteneur.querySelectorAll('input:checked')].map(cb => cb.value));
    conteneur.innerHTML = '';
    eleves.forEach(e => {
      const label = document.createElement('label');
      const cb = document.createElement('input');
      cb.type = 'checkbox'; cb.value = e; cb.checked = coches.has(e);
      cb.className = 'form-check-input me-1';
      label.appendChild(cb);
      label.appendChild(document.createTextNode(e));
      conteneur.appendChild(label);
    });
  }

  function rafraichirFormulaire() {
    remplirSelect($('c-eleve'), 'Choisir…');
    remplirSelect($('c-voisin'), 'Personne en particulier');
    remplirCases($('c-pas-cote'));
    remplirCases($('c-pas-ensemble'));
    masquerElevesSelectionne();
  }

  // Un élève ne peut pas avoir de contrainte avec lui-même
  function masquerElevesSelectionne() {
    const choisi = $('c-eleve').value;
    ['c-pas-cote', 'c-pas-ensemble'].forEach(id => {
      $(id).querySelectorAll('label').forEach(l => {
        l.hidden = l.querySelector('input').value === choisi;
      });
    });
    [...$('c-voisin').options].forEach(o => { o.hidden = o.value !== '' && o.value === choisi; });
  }

  /* ── Contraintes ────────────────────────────────────── */
  function decrire(c) {
    const parties = [];
    if (c.pas_cote.length) parties.push(`pas à côté de ${c.pas_cote.join(', ')}`);
    if (c.pas_ensemble.length) parties.push(`pas dans la même double colonne que ${c.pas_ensemble.join(', ')}`);
    if (c.intervalle_rang) parties.push(`rangs ${c.intervalle_rang[0]} à ${c.intervalle_rang[1]}`);
    if (c.colonne) parties.push(`double colonne ${c.colonne}`);
    if (c.doit_etre_a_cote_de) {
      const v = c.doit_etre_a_cote_de;
      parties.push(`près de ${v.eleve} (${VOISINAGES[v.type] || v.type})`);
    }
    return parties.join(' · ') || 'aucune restriction';
  }

  function rafraichirContraintes() {
    const liste = $('contraintes');
    const enEdition = $('c-eleve').dataset.edition || '';
    liste.innerHTML = '';
    contraintes.forEach((c, i) => {
      const item = document.createElement('div');
      item.className = 'contrainte d-flex gap-2 align-items-start';
      if (c.eleve === enEdition) item.classList.add('active');
      if (!eleves.includes(c.eleve)) {
        item.classList.add('opacity-50');
        item.title = "Élève absent de la liste : contrainte ignorée";
      }

      const corps = document.createElement('div');
      corps.className = 'flex-grow-1';
      const nom = document.createElement('div');
      nom.className = 'contrainte-nom';
      nom.textContent = c.eleve;
      const detail = document.createElement('div');
      detail.className = 'contrainte-detail';
      detail.textContent = decrire(c);
      corps.appendChild(nom); corps.appendChild(detail);

      const suppr = document.createElement('button');
      suppr.type = 'button';
      suppr.className = 'link-button danger small';
      suppr.textContent = 'Supprimer';
      suppr.addEventListener('click', ev => {
        ev.stopPropagation();
        contraintes.splice(i, 1);
        if (c.eleve === enEdition) resetFormulaire();
        toutRafraichir();
      });

      item.appendChild(corps); item.appendChild(suppr);
      item.addEventListener('click', () => editer(c));
      liste.appendChild(item);
    });
    $('nb-contraintes').textContent = contraintes.length ? `(${contraintes.length})` : '';
    $('contraintes-vide').hidden = contraintes.length > 0;
  }

  function cocher(id, noms) {
    $(id).querySelectorAll('input').forEach(cb => { cb.checked = noms.includes(cb.value); });
  }

  function editer(c) {
    $('c-eleve').value = c.eleve;
    $('c-eleve').dataset.edition = c.eleve;
    cocher('c-pas-cote', c.pas_cote);
    cocher('c-pas-ensemble', c.pas_ensemble);
    $('c-rang-min').value = c.intervalle_rang ? c.intervalle_rang[0] : '';
    $('c-rang-max').value = c.intervalle_rang ? c.intervalle_rang[1] : '';
    $('c-colonne').value = c.colonne ? String(c.colonne) : '';
    $('c-voisin').value = c.doit_etre_a_cote_de ? c.doit_etre_a_cote_de.eleve : '';
    $('c-voisin-type').value = c.doit_etre_a_cote_de ? c.doit_etre_a_cote_de.type : 'voisin_table';
    $('c-voisin-type').disabled = !c.doit_etre_a_cote_de;
    $('titre-formulaire').textContent = `Contrainte de ${c.eleve}`;
    $('c-enregistrer').textContent = 'Enregistrer';
    masquerElevesSelectionne();
    rafraichirContraintes();
    $('form-contrainte').scrollIntoView({ behavior: 'smooth', block: 'start' });
  }

  function resetFormulaire() {
    $('form-contrainte').reset();
    delete $('c-eleve').dataset.edition;
    $('c-voisin-type').disabled = true;
    $('titre-formulaire').textContent = 'Nouvelle contrainte';
    $('c-enregistrer').textContent = 'Ajouter';
    masquerElevesSelectionne();
  }

  function lireFormulaire() {
    const eleve = $('c-eleve').value;
    const coches = id => [...$(id).querySelectorAll('input:checked')]
      .map(cb => cb.value).filter(n => n !== eleve);
    const min = $('c-rang-min').value, max = $('c-rang-max').value;
    let intervalle_rang = null;
    if (min || max) {
      const mn = parseInt(min || '1'), mx = parseInt(max || '6');
      if (mn < 1 || mx > 6 || mn > mx) throw new Error('Rangs : de 1 à 6, et « de » ≤ « à ».');
      intervalle_rang = [mn, mx];
    }
    const voisin = $('c-voisin').value;
    return {
      eleve,
      pas_cote: coches('c-pas-cote'),
      pas_ensemble: coches('c-pas-ensemble'),
      intervalle_rang,
      colonne: $('c-colonne').value ? parseInt($('c-colonne').value) : null,
      doit_etre_a_cote_de: voisin && voisin !== eleve ? { eleve: voisin, type: $('c-voisin-type').value } : null,
    };
  }

  /* ── Rafraîchissement global ────────────────────────── */
  function toutRafraichir() {
    lireEleves();
    rafraichirFormulaire();
    rafraichirContraintes();
    $('generer').disabled = eleves.length === 0 || enCours;
    sauvegarder();
  }

  /* ── API ────────────────────────────────────────────── */
  function corpsRequete() {
    return { eleves, contraintes: contraintesValides() };
  }

  async function appeler(chemin, corps) {
    const r = await fetch(`${API}${chemin}`, {
      method: corps ? 'POST' : 'GET',
      headers: corps ? { 'Content-Type': 'application/json' } : {},
      body: corps ? JSON.stringify(corps) : undefined,
    });
    if (!r.ok) {
      const err = await r.json().catch(() => ({}));
      const detail = err.detail || err.error;
      throw new Error(typeof detail === 'string' ? detail : (detail ? JSON.stringify(detail) : `erreur ${r.status}`));
    }
    return r.json();
  }

  async function generer() {
    if (!eleves.length || enCours) return;
    enCours = true;
    $('generer').disabled = true;
    $('generer').textContent = 'Calcul en cours…';
    message('');
    try {
      const resultat = await appeler('/api/generate', {
        ...corpsRequete(),
        nb_redemarrages: parseInt($('gen-restarts').value) || 30,
        nb_iterations: parseInt($('gen-iters').value) || 3000,
        seed: parseInt($('gen-seed').value) || 0,
      });
      dernierResultat = resultat;
      afficherResultat(resultat);
    } catch (err) {
      message(`La génération a échoué : ${err.message}`, 'danger');
    } finally {
      enCours = false;
      $('generer').disabled = eleves.length === 0;
      $('generer').textContent = 'Générer le plan';
    }
  }

  function afficherResultat(r) {
    $('vide').hidden = true;
    const img = $('plan-img');
    img.src = `data:image/jpeg;base64,${r.image_base64}`;
    img.hidden = false;

    $('resultat-infos').hidden = false;
    $('score').textContent = `Score ${r.score}/5`;
    $('nb-violations').textContent = r.nb_violations === 0
      ? 'toutes les contraintes sont respectées'
      : `${r.nb_violations} contrainte${r.nb_violations > 1 ? 's' : ''} non respectée${r.nb_violations > 1 ? 's' : ''}`;
    const ul = $('violations');
    ul.innerHTML = '';
    r.violations.forEach(v => { const li = document.createElement('li'); li.textContent = v; ul.appendChild(li); });
  }

  async function verifier() {
    if (!eleves.length) { message("Ajoute d'abord des élèves.", 'warning'); return; }
    try {
      const data = await appeler('/api/incompatibilites', corpsRequete());
      if (!data.incompatibilites.length) message('Aucune contrainte incompatible.', 'success');
      else message(data.incompatibilites, 'warning');
    } catch (err) {
      message(`Vérification impossible : ${err.message}`, 'danger');
    }
  }

  /* ── Téléchargements ────────────────────────────────── */
  function telecharger(url, nom) {
    const a = document.createElement('a');
    a.href = url; a.download = nom; a.click();
  }

  function telechargerJson(objet, nom) {
    const blob = new Blob([JSON.stringify(objet, null, 2)], { type: 'application/json' });
    telecharger(URL.createObjectURL(blob), nom);
  }

  /* ── Événements ─────────────────────────────────────── */
  $('eleves').addEventListener('input', toutRafraichir);

  $('c-eleve').addEventListener('change', function () {
    const existante = contraintes.find(c => c.eleve === this.value);
    if (existante) { editer(existante); return; }
    // On passait d'une contrainte existante à un autre élève : repartir d'un formulaire vide
    if (this.dataset.edition) {
      const choisi = this.value;
      resetFormulaire();
      this.value = choisi;
    }
    masquerElevesSelectionne();
    rafraichirContraintes();
  });

  $('c-voisin').addEventListener('change', function () {
    $('c-voisin-type').disabled = !this.value;
  });

  $('form-contrainte').addEventListener('submit', function (ev) {
    ev.preventDefault();
    let c;
    try { c = lireFormulaire(); } catch (err) { message(err.message, 'warning'); return; }
    const i = contraintes.findIndex(x => x.eleve === c.eleve);
    if (i >= 0) contraintes[i] = c; else contraintes.push(c);
    message('');
    resetFormulaire();
    toutRafraichir();
  });

  $('c-annuler').addEventListener('click', () => { resetFormulaire(); rafraichirContraintes(); });

  $('generer').addEventListener('click', generer);
  $('verifier').addEventListener('click', verifier);

  $('charger-exemple').addEventListener('click', async ev => {
    ev.preventDefault();
    if ((eleves.length || contraintes.length) && !confirm("Remplacer la liste actuelle par l'exemple ?")) return;
    try {
      chargerDonnees(await appeler('/api/example'));
      message('');
    } catch (err) {
      message(`Impossible de charger l'exemple : ${err.message}`, 'danger');
    }
  });

  $('tout-effacer').addEventListener('click', ev => {
    ev.preventDefault();
    if (!confirm('Effacer tous les élèves et toutes les contraintes ?')) return;
    chargerDonnees({ eleves: [], contraintes: [] });
  });

  $('exporter').addEventListener('click', () => telechargerJson(corpsRequete(), 'plan_de_classe.json'));

  $('importer').addEventListener('change', async function () {
    const fichier = this.files[0];
    this.value = '';
    if (!fichier) return;
    try {
      const data = JSON.parse(await fichier.text());
      if (!Array.isArray(data.eleves)) throw new Error('pas de liste « eleves »');
      chargerDonnees(data);
      message(`${fichier.name} ouvert.`, 'success');
    } catch (err) {
      message(`Fichier illisible : ${err.message}`, 'danger');
    }
  });

  $('dl-img').addEventListener('click', ev => {
    ev.preventDefault();
    if (dernierResultat) telecharger(`data:image/jpeg;base64,${dernierResultat.image_base64}`, 'plan_de_classe.jpg');
  });

  $('dl-json').addEventListener('click', ev => {
    ev.preventDefault();
    if (!dernierResultat) return;
    const { score, nb_violations, violations, placement } = dernierResultat;
    telechargerJson({ score, nb_violations, violations, placement }, 'placement.json');
  });

  /* ── Démarrage ──────────────────────────────────────── */
  chargerDonnees(restaurer() || { eleves: ELEVES_PAR_DEFAUT, contraintes: [] });
})();
