
/* ─── STATE ────────────────────────────────────────────── */
const API = window.PDC_API_BASE;  // préfixe du blueprint, défini par le template
let eleves = [], contraintes = [], lastResult = null, generating = false;

const BASE = {
  eleves:[
    "BELLO Yi Nuo","BERTHIER Hector","BICLET Guillaume","BOUQUET Cléophée",
    "BRUNET Marc","BRUNET Alice","BURTIN Pauline","CLEMENTIN César",
    "DEUCHER Hortense","ESCOFFIER Pierre","GREGET Abel","HAJJAR Sébastien",
    "DE LA FOUCHARDIERE Louise","LACHAT Gauthier","LAGIER Maximilien",
    "LASBLEIZ Colombe","LEE Naeun","LEGRIS Grégoire","LEYRE Juliette",
    "MOURROUX Clément","PAILLARD Louise","DE PIREY Aubin",
    "POINT-MULON Aliénor","RAMBEAU Apolline","REGNIER Lucie","RICARD Ombline",
    "RIPOLL-GRANJOUX Astrid","SERANE Arnaud","VAILLANT Camille",
    "VALÉRY Enguerrand","VETILLART Louise","YANG Winston"
  ]
};
const TYPE_VOISINAGE_LABELS = {
  voisin_table: "Voisin table",
  voisin_devant_derriere: "Devant/Derrière",
  a_cote: "À côté (couloir)",
  diagonale: "Diagonale",
};
/* ─── TABS ─────────────────────────────────────────────── */
function switchTab(name, btn) {
  document.querySelectorAll('.tab-btn').forEach(b=>b.classList.remove('active'));
  document.querySelectorAll('.tab-panel').forEach(p=>p.classList.remove('active'));
  btn.classList.add('active');
  document.getElementById('panel-'+name).classList.add('active');
  if(name==='generator') syncGenPanel();
}
function allerGenerer() {
  if(!eleves.length){toast('Ajoutez des élèves d\'abord');return}
  switchTab('generator', document.querySelectorAll('.tab-btn')[1]);
}

/* ─── API HEALTH ───────────────────────────────────────── */
async function checkApi() {
  try {
    const r = await fetch(`${API}/api/health`, { method: 'GET' });
    if(r.ok){document.getElementById('api-dot').className='api-dot ok';document.getElementById('api-status').textContent='api · connecté'}
    else throw 0;
  } catch {
    document.getElementById('api-dot').className='api-dot err';
    document.getElementById('api-status').textContent='api · hors ligne';
  }
}
checkApi();

/* ─── TOAST ────────────────────────────────────────────── */
function toast(msg){
  const container=document.getElementById('toast-container');
  const el=document.createElement('div');
  el.className='toast';
  el.textContent=msg;
  container.appendChild(el);
  // trigger animation after paint
  requestAnimationFrame(()=>requestAnimationFrame(()=>el.classList.add('show')));
  setTimeout(()=>{
    el.classList.remove('show');
    setTimeout(()=>el.remove(),350);
  },2600);
}

/* ─── EDITOR HELPERS ───────────────────────────────────── */
function refreshSelects() {
  // Regular single selects
  ['sel-eleve','sel-voisinage-eleve'].forEach(id=>{
    const sel=document.getElementById(id);
    if(!sel)return;
    const prev=sel.value;
    sel.innerHTML=id==='sel-voisinage-eleve'?'<option value="">— Aucun —</option>':'<option value="">— Choisir un élève —</option>';
    eleves.forEach(e=>{const opt=document.createElement('option');opt.value=e;opt.textContent=e;sel.appendChild(opt)});
    sel.value=prev;
  });
  // Checkbox lists
  ['sel-pas-cote','sel-pas-ensemble'].forEach(id=>{
    const container=document.getElementById(id);
    if(!container)return;
    const prevSelected=Array.from(container.querySelectorAll('input:checked')).map(cb=>cb.value);
    container.innerHTML='';
    eleves.forEach(e=>{
      const lbl=document.createElement('label');
      lbl.className='checkbox-item';
      const cb=document.createElement('input');
      cb.type='checkbox';cb.value=e;
      if(prevSelected.includes(e))cb.checked=true;
      const span=document.createElement('span');span.textContent=e;
      lbl.appendChild(cb);lbl.appendChild(span);
      container.appendChild(lbl);
    });
  });
}
document.getElementById('sel-voisinage-eleve').addEventListener('change', function(){
  document.getElementById('voisinage-type-row').style.display = this.value ? '' : 'none';
});

function refreshElevesList() {
  const list=document.getElementById('eleves-list');
  list.innerHTML='';
  eleves.forEach((e,i)=>{
    const tag=document.createElement('div');tag.className='eleve-tag';
    const nameSpan=document.createElement('span');
    nameSpan.className='eleve-tag-name';nameSpan.textContent=e;
    nameSpan.title='Cliquer pour éditer la contrainte';
    nameSpan.addEventListener('click',()=>remplirFormulaireParEleve(e));
    const btn=document.createElement('button');
    btn.title='Supprimer';btn.textContent='×';
    btn.addEventListener('click',()=>supprimerEleve(i));
    tag.appendChild(nameSpan);tag.appendChild(btn);
    list.appendChild(tag);
  });
  const n=eleves.length;
  document.getElementById('badge-eleves').textContent=n;
  document.getElementById('tbadge-eleves').textContent=n;
}

function refreshContraintesList() {
  const list=document.getElementById('contraintes-list');
  const n=contraintes.length;
  document.getElementById('badge-contraintes').textContent=n;
  if(!n){
    list.innerHTML=`<div class="empty-state"><svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5"><path d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2"/></svg>Aucune contrainte définie</div>`;
    return;
  }
  const wrap=document.createElement('div');wrap.className='contraintes-list';
  contraintes.forEach((c,i)=>{
    const item=document.createElement('div');item.className='contrainte-item';
    let chips='';
    c.pas_cote.forEach(n=>chips+=`<span class="chip cote">≠ côté: ${n}</span>`);
    c.pas_ensemble.forEach(n=>chips+=`<span class="chip ensemble">≠ col: ${n}</span>`);
    if(c.intervalle_rang)chips+=`<span class="chip rang">R${c.intervalle_rang[0]}→R${c.intervalle_rang[1]}</span>`;
    if(c.colonne)chips+=`<span class="chip col">Col. ${c.colonne}</span>`;
    if(c.doit_etre_a_cote_de)chips+=`<span class="chip voisinage">↔ ${TYPE_VOISINAGE_LABELS[c.doit_etre_a_cote_de.type]||c.doit_etre_a_cote_de.type}: ${c.doit_etre_a_cote_de.eleve}</span>`;
    if(!chips)chips=`<span class="chip" style="background:#f0f0f0;color:#aaa;border-color:#e0e0e0">aucune restriction</span>`;
    item.innerHTML=`<div class="contrainte-item-body"><div class="contrainte-nom">${c.eleve}</div><div class="contrainte-chips">${chips}</div></div><button class="btn-del" title="Supprimer">×</button>`;
    item.querySelector('.btn-del').addEventListener('click',(ev)=>{ev.stopPropagation();supprimerContrainte(i)});
    item.addEventListener('click',()=>remplirFormulaire(c));
    wrap.appendChild(item);
  });
  list.innerHTML='';list.appendChild(wrap);
}

function syntaxHighlight(json) {
  return json.replace(/("(\\u[a-zA-Z0-9]{4}|\\[^u]|[^\\"])*"(\s*:)?|\b(true|false|null)\b|-?\d+\.?\d*([eE][+-]?\d+)?)/g,m=>{
    if(/^"/.test(m))return/:$/.test(m)?`<span class="key">${m}</span>`:`<span class="str">${m}</span>`;
    if(/null/.test(m))return`<span class="null">${m}</span>`;
    return`<span class="num">${m}</span>`;
  });
}

function resetFormulaire() {
  document.getElementById('sel-eleve').value='';
  document.querySelectorAll('#sel-pas-cote input[type=checkbox]').forEach(cb=>cb.checked=false);
  document.querySelectorAll('#sel-pas-ensemble input[type=checkbox]').forEach(cb=>cb.checked=false);
  document.getElementById('rang-min').value='';
  document.getElementById('rang-max').value='';
  document.getElementById('col-none').checked=true;
  document.getElementById('sel-voisinage-eleve').value='';
  document.getElementById('voisinage-type-row').style.display='none';
  document.getElementById('vois-table').checked=true;
}

function remplirFormulaire(c) {
  document.getElementById('sel-eleve').value=c.eleve;
  document.querySelectorAll('#sel-pas-cote input[type=checkbox]').forEach(cb=>cb.checked=c.pas_cote.includes(cb.value));
  document.querySelectorAll('#sel-pas-ensemble input[type=checkbox]').forEach(cb=>cb.checked=c.pas_ensemble.includes(cb.value));
  document.getElementById('rang-min').value=c.intervalle_rang?c.intervalle_rang[0]:'';
  document.getElementById('rang-max').value=c.intervalle_rang?c.intervalle_rang[1]:'';
  const colVal=c.colonne?String(c.colonne):'';
  document.querySelectorAll('input[name="col"]').forEach(r=>r.checked=r.value===colVal);
  const ve=c.doit_etre_a_cote_de;
  document.getElementById('sel-voisinage-eleve').value=ve?ve.eleve:'';
  document.getElementById('voisinage-type-row').style.display=ve?'':'none';
  if(ve){document.querySelectorAll('input[name="voisinage"]').forEach(r=>r.checked=r.value===ve.type);}
  else{document.getElementById('vois-table').checked=true;}
}

function remplirFormulaireParEleve(nom) {
  const c=contraintes.find(x=>x.eleve===nom);
  if(c){remplirFormulaire(c);}
  else{resetFormulaire();document.getElementById('sel-eleve').value=nom;}
}

function refreshPreview() {
  document.getElementById('stat-eleves').textContent=eleves.length;
  document.getElementById('stat-contraintes').textContent=contraintes.length;
}

function syncGenPanel() {
  document.getElementById('gen-nb-eleves').textContent=eleves.length;
  document.getElementById('gen-nb-contraintes').textContent=contraintes.length;
  document.getElementById('btn-generate').disabled=eleves.length===0;
}

/* ─── EDITOR ACTIONS ───────────────────────────────────── */
function ajouterEleve() {
  const inp=document.getElementById('input-eleve');
  const val=inp.value.trim();
  if(!val){toast("Entrez un nom d'élève");return}
  if(eleves.includes(val)){toast("Cet élève existe déjà");return}
  if(eleves.length>=32){toast("Maximum 32 élèves");return}
  eleves.push(val);inp.value='';inp.focus();
  refreshElevesList();refreshSelects();refreshPreview();
}

function supprimerEleve(i) {
  const nom=eleves[i];eleves.splice(i,1);
  contraintes=contraintes.filter(c=>c.eleve!==nom);
  contraintes.forEach(c=>{c.pas_cote=c.pas_cote.filter(n=>n!==nom);c.pas_ensemble=c.pas_ensemble.filter(n=>n!==nom)});
  refreshElevesList();refreshSelects();refreshContraintesList();refreshPreview();
}

function ajouterContrainte() {
  const eleve=document.getElementById('sel-eleve').value;
  if(!eleve){toast("Sélectionnez un élève");return}
  const pasCote=Array.from(document.querySelectorAll('#sel-pas-cote input:checked')).map(cb=>cb.value);
  const pasEnsemble=Array.from(document.querySelectorAll('#sel-pas-ensemble input:checked')).map(cb=>cb.value);
  const rangMin=document.getElementById('rang-min').value;
  const rangMax=document.getElementById('rang-max').value;
  const col=document.querySelector('input[name="col"]:checked').value;
  const voisinageEleve=document.getElementById('sel-voisinage-eleve').value;
  const voisinageType=voisinageEleve?(document.querySelector('input[name="voisinage"]:checked')?.value||'diagonale'):null;
  let intervalle_rang=null;
  if(rangMin&&rangMax){
    const mn=parseInt(rangMin),mx=parseInt(rangMax);
    if(mn>mx){toast("Rang min ≤ rang max");return}
    if(mn<1||mx>6){toast("Rangs entre 1 et 6");return}
    intervalle_rang=[mn,mx];
  }
  const doit_etre_a_cote_de=voisinageEleve?{eleve:voisinageEleve,type:voisinageType}:null;
  const c={eleve,pas_cote:pasCote,pas_ensemble:pasEnsemble,intervalle_rang,colonne:col?parseInt(col):null,doit_etre_a_cote_de};
  const idx=contraintes.findIndex(x=>x.eleve===eleve);
  if(idx>=0){contraintes[idx]=c;toast("Contrainte mise à jour")}else{contraintes.push(c);toast("Contrainte ajoutée ✓")}
  resetFormulaire();
  refreshContraintesList();refreshPreview();
}

function supprimerContrainte(i){contraintes.splice(i,1);refreshContraintesList();refreshPreview()}

function exporterJSON() {
  if(!eleves.length){toast("Ajoutez des élèves d'abord");return}
  const blob=new Blob([JSON.stringify({eleves,contraintes},null,2)],{type:'application/json'});
  const a=document.createElement('a');a.href=URL.createObjectURL(blob);a.download='eleves.json';a.click();
  toast("eleves.json téléchargé ✓");
}
function copierJSON(){
  navigator.clipboard.writeText(JSON.stringify({eleves,contraintes},null,2))
    .then(()=>toast("JSON copié ✓")).catch(()=>toast("Erreur de copie"));
}
function toutReinitialiser(){
  if(!eleves.length&&!contraintes.length)return;
  eleves=[];contraintes=[];
  refreshElevesList();refreshSelects();refreshContraintesList();refreshPreview();
  toast("Données réinitialisées");
}

function initEleve(){
  eleves=[...BASE.eleves];
  refreshElevesList();refreshSelects();refreshContraintesList();refreshPreview();
}

async function chargerExemple(){
  try {
    const r = await fetch(`${API}/api/example`);
    if(!r.ok) throw new Error(`HTTP ${r.status}`);

    const data = await r.json();

    eleves = [...data.eleves];
    contraintes = data.contraintes.map(c => ({
      eleve: c.eleve,
      pas_cote: [...(c.pas_cote || [])],
      pas_ensemble: [...(c.pas_ensemble || [])],
      intervalle_rang: c.intervalle_rang ? [...c.intervalle_rang] : null,
      colonne: c.colonne ?? null,
      doit_etre_a_cote_de: c.doit_etre_a_cote_de
        ? {eleve: c.doit_etre_a_cote_de.eleve, type: c.doit_etre_a_cote_de.type}
        : null
    }));

    refreshElevesList();
    refreshSelects();
    refreshContraintesList();
    refreshPreview();

    toast(`Exemple chargé depuis l'API — ${eleves.length} élèves, ${contraintes.length} contraintes ✓`);

  } catch(err) {
    toast(`Erreur chargement exemple : ${err.message}`);
  }
}

/* ─── GENERATOR ────────────────────────────────────────── */
async function generer() {
  await checkApi();
  if(!eleves.length||generating)return;
  generating=true;
  const btn=document.getElementById('btn-generate');
  btn.disabled=true;
  document.getElementById('btn-generate-label').textContent='⏳ Calcul en cours…';
  document.getElementById('gen-empty').style.display='none';
  document.getElementById('plan-img').classList.remove('on');
  document.getElementById('gen-loader').classList.add('on');

  const steps=['Initialisation du placement…','Hill-climbing en cours…','Évaluation des contraintes…','Recherche du meilleur score…','Rendu de l\'image…'];
  let si=0;
  const t=setInterval(()=>{document.getElementById('gen-loader-step').textContent=steps[Math.min(si++,steps.length-1)]},900);

  try {
    const r=await fetch(`${API}/api/generate`,{
      method:'POST',headers:{'Content-Type':'application/json'},
      body:JSON.stringify({
        eleves,
        contraintes: contraintes.map(c=>({eleve:c.eleve,pas_cote:c.pas_cote||[],pas_ensemble:c.pas_ensemble||[],intervalle_rang:c.intervalle_rang||null,colonne:c.colonne||null, doit_etre_a_cote_de:c.doit_etre_a_cote_de||null})),
        nb_redemarrages:parseInt(document.getElementById('gen-restarts').value)||30,
        nb_iterations:parseInt(document.getElementById('gen-iters').value)||3000,
        seed:parseInt(document.getElementById('gen-seed').value)??42,
      })
    });
    if(!r.ok){const err=await r.json().catch(()=>({}));throw new Error(err.detail||`HTTP ${r.status}`)}
    const result=await r.json();
    lastResult=result;
    afficherResultat(result);
  } catch(err) {
    toast(`Erreur : ${err.message}`);
    document.getElementById('gen-empty').style.display='';
  } finally {
    clearInterval(t);
    document.getElementById('gen-loader').classList.remove('on');
    generating=false;btn.disabled=false;
    document.getElementById('btn-generate-label').textContent='⚡ Générer le plan';
  }
}

function afficherResultat(result) {
  const img=document.getElementById('plan-img');
  img.src=`data:image/jpeg;base64,${result.image_base64}`;
  img.classList.add('on');

  const sn=document.getElementById('gen-score-num');
  const sb=document.getElementById('gen-score-bar');
  sn.textContent=`${result.score}/5`;
  sn.className='score-big'+(result.score===5?' perfect':result.score<=2?' bad':'');
  sb.style.width=(result.score/5*100)+'%';
  sb.className='score-bar-fill'+(result.score===5?' perfect':result.score<=2?' bad':'');
  document.getElementById('gen-viol-count').textContent=result.nb_violations===0?'✓ 0 violation':`⚠ ${result.nb_violations} violation${result.nb_violations>1?'s':''}`;
  document.getElementById('gen-score-section').style.display='';

  const vlist=document.getElementById('gen-viol-list');
  vlist.innerHTML=result.violations.length===0
    ?'<div class="no-violations">✓ Toutes les contraintes sont respectées</div>'
    :result.violations.map(v=>`<div class="violation-item">• ${v}</div>`).join('');
  if(result.violations.length>0){
    result.violations.forEach((v,i)=>setTimeout(()=>toast(v),i*350));
  }
  document.getElementById('gen-viol-section').style.display='';

  const nb=Object.keys(result.placement).length;
  document.getElementById('gen-toolbar-info').textContent=`${nb} élèves placés · Score ${result.score}/5 · ${result.nb_violations} violation(s)`;
  document.getElementById('tbadge-score').textContent=`${result.score}/5`;
  toast(result.score===5?'✓ Score parfait 5/5 !': `Plan généré · Score ${result.score}/5`);
}

function dlImg() {
  if(!lastResult)return;
  const a=document.createElement('a');
  a.href=`data:image/jpeg;base64,${lastResult.image_base64}`;
  a.download=`plan_de_classe_${lastResult.score}.jpg`;a.click();
}
function dlJson() {
  if(!lastResult)return;
  const blob=new Blob([JSON.stringify({score:lastResult.score,nb_violations:lastResult.nb_violations,violations:lastResult.violations,placement:lastResult.placement},null,2)],{type:'application/json'});
  const a=document.createElement('a');a.href=URL.createObjectURL(blob);a.download=`plan_de_classe_${lastResult.score}.json`;a.click();
}

async function checkerIncompatibilites() {
  if(!eleves.length){toast("Ajoutez des élèves d'abord");return}
  try {
    const r=await fetch(`${API}/api/incompatibilites`,{
      method:'POST',headers:{'Content-Type':'application/json'},
      body:JSON.stringify({
        eleves,
        contraintes: contraintes.map(c=>({eleve:c.eleve,pas_cote:c.pas_cote||[],
          pas_ensemble:c.pas_ensemble||[],
          intervalle_rang:c.intervalle_rang??null,
          colonne:c.colonne??null, 
          doit_etre_a_cote_de:c.doit_etre_a_cote_de??null})),
      })
    });
    if(!r.ok){const err=await r.json().catch(()=>({}));throw new Error(err.detail||`HTTP ${r.status}`)}
    const data = await r.json();
    return data.incompatibilites;
  } catch(err) {
    toast(`Erreur : ${err.message}`);
    return;
  }
}
async function showIncompatibilites() {
  const liste = await checkerIncompatibilites();
  if(liste === undefined) return; // erreur réseau déjà toastée
  if(!liste.length){
    toast("✓ Aucune incompatibilité détectée");
    return;
  }
  liste.forEach((msg, i) => setTimeout(() => toast(msg), i * 400));
}

/* ─── INIT ─────────────────────────────────────────────── */
initEleve();
