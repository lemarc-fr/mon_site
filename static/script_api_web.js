
/* ─── STATE ────────────────────────────────────────────── */
const API = window.location.origin;
let eleves = [], contraintes = [], lastResult = null, generating = false;

const TYPE_VOISINAGE_LABELS = {
  voisin_table: "Voisin table",
  voisin_devant_derriere: "Devant/Derrière",
  a_cote: "À côté (couloir)",
  diagonale: "Diagonale",
};

const EXEMPLE = {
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
  ],
  contraintes:[
    {eleve:"BELLO Yi Nuo",     pas_cote:["BERTHIER Hector","BICLET Guillaume"],pas_ensemble:[],intervalle_rang:null,colonne:null,doit_etre_a_cote_de:null},
    {eleve:"BERTHIER Hector",  pas_cote:["BELLO Yi Nuo"],pas_ensemble:["BOUQUET Cléophée"],intervalle_rang:null,colonne:null,doit_etre_a_cote_de:null},
    {eleve:"BOUQUET Cléophée", pas_cote:[],pas_ensemble:["BERTHIER Hector"],intervalle_rang:[1,2],colonne:null,doit_etre_a_cote_de:null},
    {eleve:"BRUNET Marc",      pas_cote:["BRUNET Alice"],pas_ensemble:[],intervalle_rang:null,colonne:1,doit_etre_a_cote_de:{eleve:"BRUNET Alice",type:"voisin_table"}},
    {eleve:"LAGIER Maximilien",pas_cote:["LASBLEIZ Colombe"],pas_ensemble:[],intervalle_rang:null,colonne:null,doit_etre_a_cote_de:null}
  ]
};

/* ─── TABS ─────────────────────────────────────────────── */
function switchTab(name, btn) {
  document.querySelectorAll('.tab-btn').forEach(b=>b.classList.remove('active'));
  document.querySelectorAll('.tab-panel').forEach(p=>p.classList.remove('active'));
  btn.classList.add('active');
  document.getElementById('panel-'+name).classList.add('active');
  if(name==='generator') syncGenPanel();
  if(name==='voisinage') refreshVoisinageTable();
}
function allerGenerer() {
  if(!eleves.length){toast('Ajoutez des élèves d\'abord');return}
  switchTab('generator', document.querySelectorAll('.tab-btn')[2]);
}

/* ─── API HEALTH ───────────────────────────────────────── */
async function checkApi() {
  try {
    const r = await fetch(`${API}/api/example`);
    if(r.ok){document.getElementById('api-dot').className='api-dot ok';document.getElementById('api-status').textContent='api · connecté'}
    else throw 0;
  } catch {
    document.getElementById('api-dot').className='api-dot err';
    document.getElementById('api-status').textContent='api · hors ligne';
  }
}
checkApi();

/* ─── TOAST ────────────────────────────────────────────── */
let _toastTimer;
function toast(msg){
  clearTimeout(_toastTimer);
  const el=document.getElementById('toast');
  el.textContent=msg;el.classList.add('show');
  _toastTimer=setTimeout(()=>el.classList.remove('show'),2600);
}

/* ─── EDITOR HELPERS ───────────────────────────────────── */
function refreshSelects() {
  ['sel-eleve','sel-pas-cote','sel-pas-ensemble','sel-doit-cote'].forEach(id=>{
    const sel=document.getElementById(id);
    if(!sel)return;
    const isMulti=sel.multiple;
    const prev=isMulti?Array.from(sel.selectedOptions).map(o=>o.value):sel.value;
    sel.innerHTML=(id==='sel-eleve'||id==='sel-doit-cote')?
      (id==='sel-eleve'?'<option value="">— Choisir un élève —</option>':'<option value="">— Aucune préférence —</option>'):'';
    eleves.forEach(e=>{const opt=document.createElement('option');opt.value=e;opt.textContent=e;sel.appendChild(opt)});
    if(!isMulti)sel.value=prev;
    else Array.from(sel.options).forEach(o=>{if(prev.includes(o.value))o.selected=true});
  });
}

function toggleTypeVoisinage() {
  const sel=document.getElementById('sel-doit-cote');
  const wrap=document.getElementById('type-voisinage-wrap');
  if(wrap) wrap.style.display=sel.value?'block':'none';
}

function refreshElevesList() {
  const list=document.getElementById('eleves-list');
  list.innerHTML='';
  eleves.forEach((e,i)=>{
    const tag=document.createElement('div');tag.className='eleve-tag';
    tag.innerHTML=`<span>${e}</span><button onclick="supprimerEleve(${i})" title="Supprimer">×</button>`;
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
  // count active voisinage constraints
  const nv=contraintes.filter(c=>c.doit_etre_a_cote_de&&c.doit_etre_a_cote_de.eleve).length;
  document.getElementById('badge-voisinage').textContent=nv;
  document.getElementById('tbadge-voisinage').textContent=nv||'0';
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
    if(c.doit_etre_a_cote_de&&c.doit_etre_a_cote_de.eleve){
      const lbl=TYPE_VOISINAGE_LABELS[c.doit_etre_a_cote_de.type]||c.doit_etre_a_cote_de.type;
      chips+=`<span class="chip voisin">🪑 ${lbl}: ${c.doit_etre_a_cote_de.eleve}</span>`;
    }
    if(!chips)chips=`<span class="chip" style="background:#f0f0f0;color:#aaa;border-color:#e0e0e0">aucune restriction</span>`;
    item.innerHTML=`<div class="contrainte-item-body"><div class="contrainte-nom">${c.eleve}</div><div class="contrainte-chips">${chips}</div></div><button class="btn-del" onclick="supprimerContrainte(${i})">×</button>`;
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

function refreshPreview() {
  document.getElementById('stat-eleves').textContent=eleves.length;
  document.getElementById('stat-contraintes').textContent=contraintes.length;
  document.getElementById('stat-libres').textContent=Math.max(0,32-eleves.length);
}

function syncGenPanel() {
  document.getElementById('gen-nb-eleves').textContent=eleves.length;
  document.getElementById('gen-nb-contraintes').textContent=contraintes.length;
  document.getElementById('btn-generate').disabled=eleves.length===0;
}

/* ─── VOISINAGE TABLE ──────────────────────────────────── */
function refreshVoisinageTable() {
  const empty=document.getElementById('voisinage-empty');
  const wrap=document.getElementById('voisinage-table-wrap');
  const tbody=document.getElementById('voisinage-tbody');
  if(!eleves.length){empty.style.display='';wrap.style.display='none';return;}
  empty.style.display='none';wrap.style.display='';
  tbody.innerHTML='';
  eleves.forEach(eleve=>{
    const c=contraintes.find(x=>x.eleve===eleve);
    const voisinage=c?c.doit_etre_a_cote_de:null;
    const autreVal=voisinage&&voisinage.eleve?voisinage.eleve:'';
    const typeVal=voisinage&&voisinage.type?voisinage.type:'voisin_table';
    const tr=document.createElement('tr');

    // Nom
    const tdNom=document.createElement('td');
    tdNom.className='vois-nom';
    tdNom.textContent=eleve;
    tr.appendChild(tdNom);

    // "Doit être à côté de" select
    const tdVois=document.createElement('td');
    const selVois=document.createElement('select');
    selVois.className='vois-select';
    selVois.dataset.eleve=eleve;
    const optNone=document.createElement('option');
    optNone.value='';optNone.textContent='— Aucun —';selVois.appendChild(optNone);
    eleves.forEach(e=>{
      if(e===eleve)return;
      const opt=document.createElement('option');
      opt.value=e;opt.textContent=e;
      if(e===autreVal)opt.selected=true;
      selVois.appendChild(opt);
    });
    tdVois.appendChild(selVois);tr.appendChild(tdVois);

    // Type select
    const tdType=document.createElement('td');
    const selType=document.createElement('select');
    selType.className='vois-type-select';
    selType.dataset.eleve=eleve;
    selType.disabled=!autreVal;
    const types=[
      {v:'voisin_table',l:'Voisin table'},
      {v:'voisin_devant_derriere',l:'Devant/Derrière'},
      {v:'a_cote',l:'À côté (couloir)'},
      {v:'diagonale',l:'Diagonale'},
    ];
    types.forEach(t=>{
      const opt=document.createElement('option');
      opt.value=t.v;opt.textContent=t.l;
      if(t.v===typeVal)opt.selected=true;
      selType.appendChild(opt);
    });
    tdType.appendChild(selType);tr.appendChild(tdType);

    // Events using dataset (avoids apostrophe/XSS issues with inline handlers)
    selVois.addEventListener('change',function(){
      const el=this.dataset.eleve;
      selType.disabled=!this.value;
      _setDitEtreCoteDe(el,this.value,selType.value);
    });
    selType.addEventListener('change',function(){
      const el=this.dataset.eleve;
      _setDitEtreCoteDe(el,selVois.value,this.value);
    });

    tbody.appendChild(tr);
  });
  // update badge
  const nv=contraintes.filter(c=>c.doit_etre_a_cote_de&&c.doit_etre_a_cote_de.eleve).length;
  document.getElementById('badge-voisinage').textContent=nv;
}

function _setDitEtreCoteDe(eleve, autreEleve, type) {
  let c=contraintes.find(x=>x.eleve===eleve);
  if(!c){
    c={eleve,pas_cote:[],pas_ensemble:[],intervalle_rang:null,colonne:null,doit_etre_a_cote_de:null};
    contraintes.push(c);
  }
  c.doit_etre_a_cote_de=autreEleve?{eleve:autreEleve,type}:null;
  // If constraint is now completely empty, remove it
  if(!autreEleve&&!c.pas_cote.length&&!c.pas_ensemble.length&&!c.intervalle_rang&&!c.colonne){
    const idx=contraintes.indexOf(c);
    if(idx>=0) contraintes.splice(idx,1);
  }
  refreshContraintesList();refreshPreview();
  const nv=contraintes.filter(x=>x.doit_etre_a_cote_de&&x.doit_etre_a_cote_de.eleve).length;
  document.getElementById('badge-voisinage').textContent=nv;
  document.getElementById('tbadge-voisinage').textContent=nv||'0';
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
  contraintes.forEach(c=>{
    c.pas_cote=c.pas_cote.filter(n=>n!==nom);
    c.pas_ensemble=c.pas_ensemble.filter(n=>n!==nom);
    if(c.doit_etre_a_cote_de&&c.doit_etre_a_cote_de.eleve===nom) c.doit_etre_a_cote_de=null;
  });
  refreshElevesList();refreshSelects();refreshContraintesList();refreshPreview();
}

function ajouterContrainte() {
  const eleve=document.getElementById('sel-eleve').value;
  if(!eleve){toast("Sélectionnez un élève");return}
  const pasCote=Array.from(document.getElementById('sel-pas-cote').selectedOptions).map(o=>o.value);
  const pasEnsemble=Array.from(document.getElementById('sel-pas-ensemble').selectedOptions).map(o=>o.value);
  const rangMin=document.getElementById('rang-min').value;
  const rangMax=document.getElementById('rang-max').value;
  const col=document.querySelector('input[name="col"]:checked').value;
  const doitCoteEleve=document.getElementById('sel-doit-cote').value;
  const typeVoisin=document.querySelector('input[name="type-voisin"]:checked')?.value||'voisin_table';
  let intervalle_rang=null;
  if(rangMin&&rangMax){
    const mn=parseInt(rangMin),mx=parseInt(rangMax);
    if(mn>mx){toast("Rang min ≤ rang max");return}
    if(mn<1||mx>6){toast("Rangs entre 1 et 6");return}
    intervalle_rang=[mn,mx];
  }
  const doit_etre_a_cote_de=doitCoteEleve?{eleve:doitCoteEleve,type:typeVoisin}:null;
  const c={eleve,pas_cote:pasCote,pas_ensemble:pasEnsemble,intervalle_rang,colonne:col?parseInt(col):null,doit_etre_a_cote_de};
  const idx=contraintes.findIndex(x=>x.eleve===eleve);
  if(idx>=0){contraintes[idx]=c;toast("Contrainte mise à jour")}else{contraintes.push(c);toast("Contrainte ajoutée ✓")}
  document.getElementById('sel-eleve').value='';
  document.querySelectorAll('.multi-select option').forEach(o=>o.selected=false);
  document.getElementById('rang-min').value='';
  document.getElementById('rang-max').value='';
  document.getElementById('col-none').checked=true;
  document.getElementById('sel-doit-cote').value='';
  document.getElementById('tv-table').checked=true;
  toggleTypeVoisinage();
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
function chargerExemple(){
  eleves=[...EXEMPLE.eleves];
  contraintes=EXEMPLE.contraintes.map(c=>({
    ...c,
    pas_cote:[...c.pas_cote],
    pas_ensemble:[...c.pas_ensemble],
    intervalle_rang:c.intervalle_rang?[...c.intervalle_rang]:null,
    doit_etre_a_cote_de:c.doit_etre_a_cote_de?{...c.doit_etre_a_cote_de}:null,
  }));
  refreshElevesList();refreshSelects();refreshContraintesList();refreshPreview();
  toast(`Exemple chargé — ${eleves.length} élèves, ${contraintes.length} contraintes ✓`);
}

/* ─── GENERATOR ────────────────────────────────────────── */
async function generer() {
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
        contraintes:contraintes.map(c=>({
          eleve:c.eleve,
          pas_cote:c.pas_cote||[],
          pas_ensemble:c.pas_ensemble||[],
          intervalle_rang:c.intervalle_rang||null,
          colonne:c.colonne||null,
          doit_etre_a_cote_de:c.doit_etre_a_cote_de||null,
        })),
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

/* ─── INIT ─────────────────────────────────────────────── */
chargerExemple();
