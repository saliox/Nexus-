import { lire, fiche, activites, index, chercher, norm } from './donnees.js';
import { esc, lien, nb, jour, euros, periode, TYPES, NOMS, forme, ligne, symbole, REL } from './outils.js';

const $ = (s, p = document) => p.querySelector(s), $$ = (s, p = document) => [...p.querySelectorAll(s)];
const page = $('#contenu');
const SIGNAL = 'https://github.com/saliox/Nexus-/issues/new?template=erreur.yml';
let tour = 0; // évite qu'une page lente écrase la suivante

const poser = html => { page.innerHTML = html; };
const champ = (q = '', id = 'q', texte = 'Nom, entreprise, dossier…') => `<form class="champ" role="search" data-cherche><input type="search" id="${id}" name="q" value="${esc(q)}" placeholder="${texte}" aria-label="Rechercher une personne, une organisation ou un dossier" autocomplete="off" autocapitalize="off" spellcheck="false" enterkeyhint="search"><button>Chercher</button></form>`;
const pile = D => `<ul class="pile">${D.map(d => `<li><span class="onglet">${esc(d.domaine)}</span><a class="chemise" href="#/fiche/${d.id}"><h3>${esc(d.titre)}</h3><p>${esc(d.accroche)}</p></a></li>`).join('')}</ul>`;
const plusieurs = (n, un, des) => `${nb(n)} ${n > 1 ? des : un}`;

/* ---------- accueil et recherche ---------- */
async function accueil() {
  poser(`<h1 tabindex="-1">Qui est lié à qui, et quel document le prouve ?</h1>${champ()}
    <p class="intro">Par exemple <a href="#/recherche?q=Legrand">Legrand</a>, <a href="#/recherche?q=eaux+min%C3%A9rales">eaux minérales</a>, <a href="#/recherche?q=Simone+Veil">Simone Veil</a></p>
    <div id="reponse" aria-live="polite"></div>
    <div class="colonnes"><section><h2>Dossiers revus récemment</h2><div id="dos" class="squelette">Chargement…</div></section>
    <section><h2>Ce que contient le registre</h2><div id="reg" class="squelette">Chargement…</div></section></div>`);
  brancher();
  const t = tour;
  const [D, E] = await Promise.all([lire('dossiers.json'), lire('etat.json')]);
  if (t !== tour) return;
  $('#dos').outerHTML = pile(D.slice(0, 4)) + `<p class="src"><a href="#/dossiers">Voir les ${D.length} dossiers</a></p>`;
  const S = E.stats, somme = Object.values(S.relations).reduce((a, b) => a + b, 0);
  const L = [['Responsables publics', S.fiches.personne, '#/acteurs?t=personne'], ['Représentants d’intérêts', S.fiches.representant, '#/acteurs?t=representant'], ['Autres organisations', S.fiches.organisation, '#/acteurs?t=organisation'],
    ['Décisions de sanction', S.fiches.decision, '#/acteurs?t=decision'], ['Relations sourcées', somme, '#/reseau'], ['Actions de lobbying déclarées', S.activites, '#/chiffres']];
  $('#reg').outerHTML = `<table><caption>Mis à jour le ${jour(E.construit)}</caption><thead><tr><th>Contenu</th><th class="num">Nombre réel</th></tr></thead><tbody>${L.map(([n, v, h]) => `<tr><td><a href="${h}">${n}</a></td><td class="num">${nb(v || 0)}</td></tr>`).join('')}</tbody></table>
    <p class="src">Tout provient de registres officiels. <a href="#/methode">Voir les sources et leurs limites</a></p>`;
}
async function resultats(q, cible, t0) {
  const r = await chercher(q, t0 ? l => NOMS[l[1]] === t0 : undefined);
  if (!r.total) { cible.innerHTML = `<h2>Aucun résultat pour « ${esc(q)} »</h2><p>Vérifie l’orthographe ou essaie un seul mot. Le registre couvre les députés depuis 2002, les sénateurs et ministres depuis 1959, les eurodéputés depuis 1979 et les représentants d’intérêts depuis 2017. Il ne couvre pas encore les maires ni les entreprises sans lien déclaré.</p>`; return; }
  cible.innerHTML = `<h2>${plusieurs(r.total, 'résultat', 'résultats')}${r.approche ? ' à l’orthographe proche' : ''}</h2><ul class="liste">${r.lignes.map(l => ligne(l[0], NOMS[l[1]], l[2], l[3], TYPES[NOMS[l[1]]][1] === 'Responsable public' ? '' : TYPES[NOMS[l[1]]][1])).join('')}</ul>${r.total > r.lignes.length ? `<p class="src">Les ${r.lignes.length} plus pertinents sont affichés. Ajoute un mot pour préciser.</p>` : ''}`;
}
function brancher() {
  const i = $('#q'), out = $('#reponse'); if (!i) return;
  let m; const t = tour;
  i.addEventListener('focus', () => index().catch(() => { }), { once: true });
  i.addEventListener('input', () => { clearTimeout(m); m = setTimeout(async () => { const q = i.value.trim(); if (q.length < 2) { out.innerHTML = ''; return; } await resultats(q, out, $('#type')?.value); if (t !== tour) return; }, 120); });
}
async function recherche(p) {
  const q = p.get('q') || '';
  poser(`<h1 tabindex="-1">Recherche</h1>${champ(q)}<div id="reponse" aria-live="polite"><p class="squelette">Recherche en cours…</p></div>`);
  brancher();
  if (q) await resultats(q, $('#reponse')); else $('#reponse').innerHTML = '';
}

/* ---------- annuaire ---------- */
async function acteurs(p) {
  const t = p.get('t') || 'personne', g = p.get('g') || '', a = p.get('a') ?? (t === 'personne' ? '1' : ''), n = Math.max(1, +p.get('p') || 1), q = p.get('q') || '';
  poser(`<h1 tabindex="-1">Acteurs</h1><p class="squelette">Chargement de l’annuaire…</p>`);
  const k = tour, I = await index(t === 'organisation'); if (k !== tour) return;
  const mots = norm(q).split(' ').filter(Boolean);
  let L = I.lignes.filter((l, i) => NOMS[l[1]] === t && (!a || l[6]) && (!g || I.facettes[l[7]] === g) && mots.every(m => I.mots[i].some(w => w.startsWith(m))));
  const tri = p.get('o') || (t === 'personne' ? 'nom' : 'liens');
  if (tri === 'nom') L = [...L].sort((x, y) => x[2].split(' ').slice(1).join(' ').localeCompare(y[2].split(' ').slice(1).join(' '), 'fr') || x[2].localeCompare(y[2], 'fr'));
  if (t !== 'personne' && tri === 'nom') L.sort((x, y) => x[2].localeCompare(y[2], 'fr'));
  const PAR = 50, pages = Math.max(1, Math.ceil(L.length / PAR)), url = o => '#/acteurs?' + new URLSearchParams(Object.entries({ t, g, a, q, o: tri, ...o }).filter(([c, v]) => v !== '' || c === 'a'));
  const types = [['personne', 'Responsables publics'], ['representant', 'Représentants d’intérêts'], ['organisation', 'Autres organisations'], ['parti', 'Partis politiques'], ['institution', 'Institutions et groupes'], ['decision', 'Décisions de sanction']];
  poser(`<h1 tabindex="-1">Acteurs</h1><form class="filtres" data-filtres>
    <label>Type<select name="t">${types.map(([v, x]) => `<option value="${v}"${v === t ? ' selected' : ''}>${x}</option>`).join('')}</select></label>
    ${t === 'personne' ? `<label>Groupe actuel<select name="g"><option value="">Tous</option>${I.facettes.map(f => `<option${f === g ? ' selected' : ''}>${esc(f)}</option>`).join('')}</select></label>` : ''}
    ${['personne', 'representant'].includes(t) ? `<label>Situation<select name="a"><option value="1"${a ? ' selected' : ''}>${t === 'personne' ? 'En fonction' : 'Inscrits actuellement'}</option><option value=""${a ? '' : ' selected'}>Tous, avec les anciens</option></select></label>` : ''}
    <label>Trier par<select name="o"><option value="nom"${tri === 'nom' ? ' selected' : ''}>Nom</option><option value="liens"${tri === 'liens' ? ' selected' : ''}>Nombre de relations</option></select></label>
    <label>Contient<input class="texte" name="q" value="${esc(q)}" autocomplete="off"></label></form>
    <p class="note" role="status">${plusieurs(L.length, 'fiche', 'fiches')}${pages > 1 ? `, page ${n} sur ${pages}` : ''}</p>
    <ul class="liste">${L.slice((n - 1) * PAR, n * PAR).map(l => ligne(l[0], t, l[2], l[3], l[5] ? plusieurs(l[5], 'relation', 'relations') : '')).join('')}</ul>
    ${pages > 1 ? `<nav class="actions" aria-label="Pages">${n > 1 ? `<a class="bouton creux" href="${url({ p: n - 1 })}">Page précédente</a>` : ''}${n < pages ? `<a class="bouton creux" href="${url({ p: n + 1 })}">Page suivante</a>` : ''}</nav>` : ''}`);
}
async function listeDossiers(p) {
  poser(`<h1 tabindex="-1">Dossiers</h1><p class="squelette">Chargement…</p>`);
  const D = await lire('dossiers.json'), d = p.get('d') || '', doms = [...new Set(D.map(x => x.domaine))].sort();
  const L = D.filter(x => !d || x.domaine === d);
  poser(`<h1 tabindex="-1">Dossiers</h1><p class="intro">Chaque dossier est rédigé après lecture des documents. L’étape de la procédure et la date de vérification sont toujours indiquées.</p>
    <form class="filtres" data-filtres><label>Domaine<select name="d"><option value="">Tous</option>${doms.map(x => `<option${x === d ? ' selected' : ''}>${esc(x)}</option>`).join('')}</select></label></form>
    <p class="note" role="status">${plusieurs(L.length, 'dossier', 'dossiers')}</p>${pile(L)}
    <h2>Décisions officielles</h2><p>Les sanctions de l’Autorité de la concurrence depuis 2009 sont importées automatiquement. <a href="#/acteurs?t=decision&o=liens">Parcourir les décisions</a></p>`);
}

/* ---------- fiche ---------- */
const ORDRE = ['dossier', 'gouvernement', 'groupe', 'rattachement', 'sanction', 'client', 'membre', 'parrainage', 'enquete', 'organisme', 'commission', 'etudes', 'amitie'];
let etatSources;
const releve = async cles => { etatSources ||= (await lire('etat.json')).sources; return cles.map(c => etatSources.find(s => s.nom === c)).filter(Boolean).map(s => `<a href="${lien(s.url)}" rel="noopener">${esc(s.editeur)}, ${esc(s.titre.toLowerCase())}</a>${s.releve ? `, relevé du ${jour(s.releve)}` : ''}`).join(' ; '); };
const SRC = { groupe: ['assemblee', 'senat', 'europe'], rattachement: ['assemblee'], commission: ['assemblee'], etudes: ['assemblee'], amitie: ['assemblee'], enquete: ['assemblee'], organisme: ['assemblee'], gouvernement: ['gouvernement', 'assemblee'], client: ['lobbying'], membre: ['lobbying'], sanction: ['concurrence'], parrainage: ['parrainages'] };
const srcDe = (t, f, L) => t !== 'groupe' ? SRC[t] : [...new Set(L.map(r => { const x = r[1] ? f.id : r[2]; return x.startsWith('senat') ? 'senat' : x.startsWith('pe-') ? 'europe' : 'assemblee'; }))];

async function vueFiche(id) {
  poser('<p class="squelette">Chargement de la fiche…</p>');
  const k = tour, f = await fiche(id); if (k !== tour) return;
  if (!f) { poser(`<h1 tabindex="-1">Fiche introuvable</h1><p>Elle a pu être retirée ou renommée. <a href="#/corrections">Voir les corrections</a></p>${champ()}<div id="reponse"></div>`); brancher(); return; }
  if (f.t === 'dossier') return vueDossier(f);
  const [c, genre] = TYPES[f.t], G = {};
  for (const r of f.r || []) (G[r[0] + r[1]] ||= []).push(r);
  const S = [];
  if (f.mandats?.length) S.push(`<h2>Mandats</h2><ul class="liste mandats">${f.mandats.map(m => `<li><b>${esc(m[0])}</b>${m[1] && m[1] !== 'France' ? `, ${esc(m[1])}` : ''}<br><span class="note">${m[2] ? (m[3] ? `Du ${jour(m[2])} au ${jour(m[3])}` : `Depuis le ${jour(m[2])}`) : 'Dates non documentées'}${m[4] ? `. ${esc(m[4])}` : ''}</span></li>`).join('')}</ul><p class="src">Source : ${await releve([...new Set(f.mandats.map(m => /^Sénat/.test(m[0]) ? 'senat' : /europ/.test(m[0]) ? 'europe' : /^Président/.test(m[0]) ? 'gouvernement' : 'assemblee'))])}</p>`);
  if (f.dits?.length) S.push(`<h2>Ce que la personne a déclaré publiquement</h2>${f.dits.map(d => `<div class="citation"><b>${esc(d.sujet)}</b><p>${esc(d.texte)}</p><p class="src">${jour(d.date)}. <a href="${lien(d.source.url)}" rel="noopener">${esc(d.source.titre)}</a></p></div>`).join('')}`);
  if (f.montants) S.push(`<h2>Montants par entreprise</h2><div class="cadre"><table><thead><tr><th>Entreprise</th><th class="num">Sanction</th></tr></thead><tbody>${[...f.montants].sort((a, b) => b[1] - a[1]).map(([e, v]) => `<tr><td><a href="#/fiche/${encodeURIComponent(e)}">${esc((f.r.find(r => r[2] === e) || [])[3] || e)}</a></td><td class="num">${euros(v)}</td></tr>`).join('')}</tbody></table></div><p class="avert">Montants publiés par l’Autorité. Un recours a pu les modifier ou annuler la décision : cette page ne suit pas encore les recours. Source : ${await releve(['concurrence'])}</p>`);
  if (f.exercices?.length) S.push(`<h2>Moyens déclarés</h2><div class="cadre"><table class="empile"><caption>Fourchettes déclarées par l’organisation elle-même. Source : ${await releve(['lobbying'])}</caption><thead><tr><th>Exercice</th><th>Dépenses de lobbying</th><th class="num">Salariés dédiés</th><th class="num">Actions</th></tr></thead><tbody>${f.exercices.map(e => `<tr><td data-l="Exercice">${e[0]?.slice(0, 4) === e[1]?.slice(0, 4) ? e[0]?.slice(0, 4) : `${e[0]?.slice(0, 4)}–${e[1]?.slice(0, 4)}`}</td><td data-l="Dépenses">${esc(e[2] || (e[7] ? 'Déclaration manquante' : 'Non déclarées'))}</td><td class="num" data-l="Salariés">${e[4] ?? '–'}</td><td class="num" data-l="Actions">${nb(e[5])}</td></tr>`).join('')}</tbody></table></div>`);
  if (f.secteurs?.length) S.push(`<h2>Secteurs d’activité</h2><p>${f.secteurs.map(esc).join(', ')}</p><p class="src">Source : ${await releve(['lobbying'])}</p>`);
  if (f.nact) S.push(`<h2 id="actions">Actions de lobbying déclarées</h2><div id="act"><button class="bouton creux" type="button" data-act="${esc(f.id)}">Afficher ${plusieurs(f.nact, 'action', 'actions')}</button></div>`);
  for (const t of ORDRE) for (const sens of [0, 1]) {
    const L = G[t + sens]; if (!L) continue;
    S.push(`<section data-rel="${t + sens}"><h2>${REL[t][sens]} <span class="note">${nb(L.length)}</span></h2>${rendreRel(L, 12)}<p class="src">Source : ${await releve(srcDe(t, f, L))}${t === 'rattachement' ? '. Le rattachement est déclaré chaque année pour répartir l’aide publique. Il peut différer du groupe politique.' : ''}</p></section>`);
  }
  if (f.voir) S.push(`<h2>Même nom, à vérifier</h2><p class="note">Ces fiches portent un nom identique mais aucun identifiant commun ne prouve qu’il s’agit de la même entité.</p><ul class="liste">${f.voir.map(v => ligne(v[0], 'organisation', v[1], '')).join('')}</ul>`);
  const vie = f.naiss ? `Né${/^(Députée|Sénatrice)/.test(f.mandats?.[0]?.[0] || '') ? 'e' : ''} en ${f.naiss}${f.deces ? `, décès en ${f.deces}` : ''}` : '';
  poser(`<article class="fiche k-${c}"><span class="onglet p">${genre}</span><div class="feuille"><h1 tabindex="-1">${esc(f.n)}</h1><p class="chapo">${esc(f.s)}</p>
    <p class="note">${[vie, f.prof, f.al?.length ? 'Aussi connu sous : ' + f.al.join(', ') : '', f.ville, f.inscrit ? `Inscrit depuis le ${jour(f.inscrit)}` : '', f.cesse ? `Désinscrit le ${jour(f.cesse)}` : '', f.date ? jour(f.date) : '', f.total ? `Total : ${euros(f.total)}` : ''].filter(Boolean).map(esc).join('. ')}</p>
    <p class="note">${(f.liens || []).map(l => `<a href="${lien(l[1])}" rel="noopener">${esc(l[0])}</a>`).join(', ')}</p>
    ${f.rappro ? '<p class="avert">Les fonctions gouvernementales sont rapprochées par le nom et la période, sans identifiant commun entre les sources.</p>' : ''}
    <div class="actions">${f.r?.length ? `<a class="bouton" href="#/reseau?de=${encodeURIComponent(f.id)}">Voir le réseau</a>` : ''}<a class="bouton creux" href="${SIGNAL}&title=${encodeURIComponent('Erreur : ' + f.n)}&fiche=${encodeURIComponent(location.href)}" rel="noopener">Signaler une erreur</a></div>
    ${S.join('')}</div></article>`);
  titre(f.n);
  page.addEventListener('click', plus, { signal: arret.signal });
  function plus(e) {
    const b = e.target.closest('[data-tout]');
    if (b) { const s = b.closest('[data-rel]'), L = G[s.dataset.rel], n = $$('li', s).length; $('ul', s).outerHTML = $('ul', document.createRange().createContextualFragment(rendreRel(L, n + 200))).outerHTML; if (n + 200 >= L.length) b.remove(); else b.textContent = `Afficher la suite (${nb(L.length - n - 200)})`; }
  }
}
function rendreRel(L, n) {
  const det = r => [r[0] === 'sanction' ? (+r[7] ? euros(+r[7]) : '') : r[0] === 'groupe' && r[7] === 'Situation actuelle' ? '' : r[7]].filter(Boolean).join(', ');
  const LL = [...L].sort((a, b) => (a[6] ? 1 : 0) - (b[6] ? 1 : 0) || (b[5] || '').localeCompare(a[5] || '') || a[3].localeCompare(b[3], 'fr'));
  return `<ul class="liste">${LL.slice(0, n).map(r => ligne(r[2], NOMS[r[4]], r[3], det(r), r[0] === 'sanction' || r[0] === 'dossier' || r[0] === 'parrainage' ? (r[5] || '').slice(0, 4) : r[0] === 'client' ? (r[7] ? 'terminé' : r[5] ? `depuis ${r[5].slice(0, 4)}` : '') : periode(r[5], r[6]))).join('')}</ul>${LL.length > n ? `<button class="lien" type="button" data-tout>Afficher la suite (${nb(LL.length - n)})</button>` : ''}`;
}
async function montrerActions(b) {
  const id = b.dataset.act, z = $('#act'); z.innerHTML = '<p class="squelette">Chargement…</p>';
  const [A, D] = await Promise.all([activites(id), lire('activites/dico.json')]);
  const T = A.map(a => norm(a[1] + ' ' + a[2].map(d => D.domaines[d]).join(' ')));
  z.innerHTML = `<label class="note">Filtrer les actions<input class="texte" id="fa" autocomplete="off"></label><p class="note" id="na" role="status"></p><ul class="liste" id="la"></ul><button class="lien" type="button" id="pa" hidden>Afficher la suite</button><p class="src">Texte rédigé par l’organisation. Source : ${await releve(['lobbying'])}</p>`;
  let n = 15;
  const voir = () => {
    const m = norm($('#fa').value).split(' ').filter(Boolean), L = A.filter((_, i) => m.every(x => T[i].includes(x)));
    $('#na').textContent = plusieurs(L.length, 'action', 'actions'); $('#pa').hidden = L.length <= n;
    $('#la').innerHTML = L.slice(0, n).map(a => `<li class="act"><p>${esc(a[1])}</p><p class="etiq">${[a[0], a[2].map(d => D.domaines[d]).join(', ')].filter(Boolean).map(esc).join(' : ')}</p>${a[3].length ? `<p class="etiq">Auprès de : ${a[3].map(d => esc(D.publics[d])).join(' ; ')}</p>` : ''}${a[6].length ? `<p class="etiq">Pour : ${a[6].map(esc).join(', ')}</p>` : ''}</li>`).join('');
  };
  $('#fa').addEventListener('input', () => { n = 15; voir(); }); $('#pa').addEventListener('click', () => { n += 50; voir(); }); voir();
}

function vueDossier(f) {
  const d = f.dossier, ap = s => (s || []).map(n => ` <a class="ap" href="#s${n}" data-source="${n}" aria-label="Source ${n}">${n}</a>`).join('');
  const bloc = b => `<p>${esc(b.t)}${ap(b.s)}</p>`;
  poser(`<article class="fiche"><span class="onglet">${esc(d.domaine)}</span><div class="feuille"><h1 tabindex="-1">${esc(d.titre)}</h1>
    <dl class="etat"><div><dt>Procédure</dt><dd>${symbole(d.procedure)}${esc(d.procedure)}</dd></div><div><dt>Preuve</dt><dd>${esc(d.preuve)}</dd></div><div><dt>Vérifié</dt><dd class="n">${jour(d.verifie_le)}${(Date.now() - new Date(d.verifie_le)) / 864e5 > (/cours|appel|contest/.test(d.procedure) ? 30 : 183) ? ' (à revérifier)' : ''}</dd></div></dl>
    ${d.resume.map(bloc).join('')}
    <div class="actions"><a class="bouton" href="#/reseau?de=${f.id}">Voir le réseau</a><a class="bouton creux" href="${SIGNAL}&title=${encodeURIComponent('Erreur : ' + d.titre)}" rel="noopener">Signaler une erreur</a></div>
    <h2>Chronologie</h2><ol class="chrono">${d.chronologie.map(c => `<li><b>${c.d.length > 4 && c.d.length < 10 ? jour(c.d + '-01').replace(/^1er /, '') : jour(c.d)}</b>${esc(c.t)}${ap(c.s)}</li>`).join('')}</ol>
    ${d.faits?.length ? `<h2>Ce que disent les documents</h2>${d.faits.map(bloc).join('')}` : ''}
    <h2>Acteurs et rôle exact</h2><div class="cadre"><table class="empile"><thead><tr><th>Acteur</th><th>Rôle</th><th>Étape le concernant</th>${d.acteurs.some(a => a.montant) ? '<th class="num">Montant</th>' : ''}</tr></thead><tbody>${d.acteurs.map(a => `<tr><td data-l="Acteur"><a href="#/fiche/${encodeURIComponent(a.id)}">${esc(a.nom)}</a></td><td data-l="Rôle">${esc(a.role)}</td><td data-l="Étape">${esc(a.etape)}</td>${d.acteurs.some(x => x.montant) ? `<td class="num" data-l="Montant">${a.montant ? euros(a.montant) : '–'}</td>` : ''}</tr>`).join('')}</tbody></table></div>
    ${d.reponses?.length ? `<h2>Réponses des intéressés</h2>${d.reponses.map(r => `<p><b>${esc(r.de)}</b> : ${esc(r.t)}${ap(r.s)}</p>`).join('')}` : '<h2>Réponses des intéressés</h2><p>Aucune réponse relevée dans les documents consultés.</p>'}
    <h2>Limites</h2><ul>${d.limites.map(l => `<li>${esc(l)}</li>`).join('')}</ul>
    <h2>Sources</h2><ol class="sources">${d.sources.map(s => `<li id="s${s.n}" value="${s.n}"><a href="${lien(s.url)}" rel="noopener">${esc(s.titre)}</a>. ${esc(s.editeur)}${s.date ? `, ${jour(s.date)}` : ''}. ${s.primaire ? 'Source primaire' : 'Source secondaire'}${s.lecture ? `, ${esc(s.lecture)}` : ''}. Consultée le ${jour(s.consulte_le)}.</li>`).join('')}</ol>
    ${d.corrections?.length ? `<h2>Corrections</h2><ul>${d.corrections.map(c => `<li>${jour(c.d)} : ${esc(c.t)}</li>`).join('')}</ul>` : ''}</div></article>`);
  titre(d.titre);
}

/* ---------- chiffres ---------- */
const barres = (L, fmt = nb) => { const m = Math.max(...L.map(l => l[1])), h = 30; return `<svg class="barres" viewBox="0 0 640 ${L.length * h}" role="img" aria-label="Graphique en barres, détail dans le tableau">${L.map(([n, v], i) => `<text class="l" x="0" y="${i * h + 20}">${esc(n)}</text><rect x="70" y="${i * h + 6}" width="${Math.max(2, v / m * 440)}" height="18" rx="2"/><text x="${78 + v / m * 440}" y="${i * h + 20}">${fmt(v)}</text>`).join('')}</svg>`; };
async function chiffres() {
  poser('<h1 tabindex="-1">Chiffres</h1><p class="squelette">Chargement…</p>');
  const S = (await lire('etat.json')).stats;
  const A = Object.entries(S.activites_annee).filter(([a]) => a >= '2017' && +a <= new Date().getFullYear()).sort(), C = Object.entries(S.sanctions_annee).sort();
  const maxC = C.reduce((a, b) => b[1][1] > a[1][1] ? b : a), maxA = A.reduce((a, b) => b[1] > a[1] ? b : a);
  const [sl, sc, se] = [await releve(['lobbying']), await releve(['concurrence']), await releve(['assemblee', 'senat', 'europe'])];
  poser(`<h1 tabindex="-1">Chiffres</h1><p class="intro">Calculés à chaque mise à jour à partir des registres. Une hausse peut venir d’une obligation nouvelle ou de meilleures déclarations, pas seulement d’une activité plus forte.</p>
    <h2>Actions de lobbying déclarées par année</h2><p>Le maximum est atteint en ${maxA[0]}, avec ${nb(maxA[1])} actions. L’année en cours est incomplète : les déclarations arrivent l’année suivante. Les exercices les plus anciens ne sont plus publiés par la Haute Autorité.</p>${barres(A)}<p class="src">Source : ${sl}</p>
    <h2>Domaines les plus visés</h2><div class="cadre"><table><thead><tr><th>Domaine</th><th class="num">Actions</th></tr></thead><tbody>${S.domaines.slice(0, 15).map(([d, n]) => `<tr><td>${esc(d)}</td><td class="num">${nb(n)}</td></tr>`).join('')}</tbody></table></div>
    <p class="src">Source : ${sl}</p><h2>Publics contactés</h2><div class="cadre"><table><thead><tr><th>Catégorie</th><th class="num">Actions</th></tr></thead><tbody>${S.publics.slice(0, 8).map(([d, n]) => `<tr><td>${esc(d)}</td><td class="num">${nb(n)}</td></tr>`).join('')}</tbody></table></div>
    <p class="src">Source : ${sl}</p><h2>Dépenses de lobbying les plus élevées</h2><p class="note">Dernier exercice déclaré. Le registre publie des fourchettes, pas des montants exacts. Les exercices sans aucune action déclarée sont écartés, car ils contiennent des erreurs de saisie. À fourchette égale, l’ordre suit le nombre d’actions.</p><div class="cadre"><table class="empile"><thead><tr><th>Organisation</th><th>Fourchette</th><th class="num">Exercice</th></tr></thead><tbody>${S.depenses.slice(0, 40).map(d => `<tr><td data-l="Organisation"><a href="#/fiche/${encodeURIComponent(d[0])}">${esc(d[1])}</a></td><td data-l="Fourchette">${esc(d[2])}</td><td class="num" data-l="Exercice">${d[4]}</td></tr>`).join('')}</tbody></table></div>
    <p class="src">Source : ${sl}</p><h2>Sanctions de l’Autorité de la concurrence</h2><p>L’année ${maxC[0]} totalise ${euros(maxC[1][1])}, avant recours éventuels.</p>${barres(C.map(([a, v]) => [a, v[1]]), euros)}
    <div class="cadre"><table><thead><tr><th>Année</th><th class="num">Décisions</th><th class="num">Montant</th></tr></thead><tbody>${C.map(([a, v]) => `<tr><td>${a}</td><td class="num">${v[0]}</td><td class="num">${euros(v[1])}</td></tr>`).join('')}</tbody></table></div>
    <p class="src">Source : ${sc}</p><h2>Élus en fonction par groupe</h2><div class="cadre"><table><thead><tr><th>Groupe</th><th class="num">Élus</th></tr></thead><tbody>${Object.entries(S.elus).sort((a, b) => b[1] - a[1]).map(([g, n]) => `<tr><td><a href="#/acteurs?t=personne&a=1&g=${encodeURIComponent(g)}">${esc(g)}</a></td><td class="num">${n}</td></tr>`).join('')}</tbody></table></div><p class="src">Source : ${se}</p>`);
}

/* ---------- pages fixes ---------- */
async function fixe(nom, t) {
  poser('<p class="squelette">Chargement…</p>');
  const k = tour, h = await fetch(`pages/${nom}.html`).then(r => r.text()); if (k !== tour) return;
  page.replaceChildren(...new DOMParser().parseFromString(h, 'text/html').querySelector('main').childNodes);
  titre(t); $('h1')?.setAttribute('tabindex', '-1');
  const z = $('#sources-etat');
  if (z) {
    const E = await lire('etat.json');
    z.innerHTML = `<div class="cadre"><table class="empile"><caption>Dernière construction : ${jour(E.construit)} à ${E.construit.slice(11, 16)} UTC</caption><thead><tr><th>Source</th><th>Relevé</th><th>État</th><th>Licence</th></tr></thead><tbody>${E.sources.map(s => `<tr><td data-l="Source"><a href="${lien(s.url)}" rel="noopener">${esc(s.titre)}</a><br><span class="note">${esc(s.editeur)}</span></td><td data-l="Relevé">${s.releve ? jour(s.releve) : 'jamais'}</td><td data-l="État">${s.etat === 'ok' ? 'À jour' : 'En panne, dernière version valide affichée'}</td><td data-l="Licence">${esc(s.licence)}</td></tr>`).join('')}</tbody></table></div>${E.sources.flatMap(s => s.notes || []).filter(n => !/^Détail manquant/.test(n)).map(n => `<p class="note">${esc(n)}</p>`).join('')}`;
  }
}

/* ---------- navigation ---------- */
let arret = new AbortController();
const titre = t => { document.title = t ? `${t} | Nexus France` : 'Nexus France'; };
const ROUTES = {
  '': ['chercher', '', accueil], recherche: ['chercher', 'Recherche', (_, p) => recherche(p)], acteurs: ['acteurs', 'Acteurs', (_, p) => acteurs(p)], dossiers: ['dossiers', 'Dossiers', (_, p) => listeDossiers(p)],
  fiche: ['', '', vueFiche], reseau: ['reseau', 'Réseau', async (_, p) => (await import('./reseau.js')).vue(page, p, { champ, titre, signal: arret.signal, actuel: (k => () => k === tour)(tour) })],
  chiffres: ['methode', 'Chiffres', chiffres], methode: ['methode', 'Méthode', () => fixe('methode', 'Méthode')], mentions: ['methode', 'Mentions légales', () => fixe('mentions', 'Mentions légales')], corrections: ['methode', 'Corrections', () => fixe('corrections', 'Corrections')]
};
async function aller(premier) {
  if (/^#s\d+$/.test(location.hash)) return;
  tour++; arret.abort(); arret = new AbortController();
  const [chemin, req] = location.hash.replace(/^#\/?/, '').split('?'), [nom, ...reste] = chemin.split('/'), r = ROUTES[nom] || ROUTES[''], id = decodeURIComponent(reste.join('/'));
  titre(r[1]);
  const actif = nom === 'fiche' ? (id.startsWith('dossier-') ? 'dossiers' : 'acteurs') : r[0];
  $$('[data-nav]').forEach(a => a.dataset.nav === actif ? a.setAttribute('aria-current', 'page') : a.removeAttribute('aria-current'));
  const k = tour;
  try { await r[2](id, new URLSearchParams(req || '')); }
  catch (e) {
    console.error(e); if (k !== tour) return;
    poser(`<h1 tabindex="-1">Données indisponibles</h1><p>${navigator.onLine === false ? 'Tu es hors ligne et cette page n’a jamais été ouverte sur cet appareil.' : 'Le chargement a échoué. Le site est peut-être en cours de mise à jour.'}</p><p class="actions"><button class="bouton" type="button" data-reessayer>Réessayer</button></p>`);
  }
  if (!premier && k === tour) { scrollTo(0, 0); ($('h1', page) || page).focus({ preventScroll: true }); }
}
addEventListener('hashchange', () => aller());
document.addEventListener('submit', e => {
  if (e.target.matches('[data-cherche]')) { e.preventDefault(); const q = new FormData(e.target).get('q').trim(); if (q) location.hash = '#/recherche?q=' + encodeURIComponent(q); }
  if (e.target.matches('[data-filtres]')) { e.preventDefault(); filtrer(e.target); }
});
const filtrer = f => { const o = new URLSearchParams(new FormData(f)); const t = $('[name=t]', f); if (t && !new RegExp(`t=${t.value}(&|$)`).test(location.hash) && location.hash.includes('t=')) { o.delete('g'); o.delete('a'); o.delete('o'); } location.hash = location.hash.split('?')[0] + '?' + o; };
document.addEventListener('change', e => { const f = e.target.closest('[data-filtres]'); if (f) filtrer(f); });
document.addEventListener('click', e => {
  const s = e.target.closest('[data-source]'); if (s) { e.preventDefault(); const c = document.getElementById('s' + s.dataset.source); c.scrollIntoView({ block: 'center' }); c.tabIndex = -1; c.focus({ preventScroll: true }); }
  if (e.target.closest('.evite')) { e.preventDefault(); page.focus(); }
  if (e.target.closest('[data-reessayer]')) aller();
  const a = e.target.closest('[data-act]'); if (a) montrerActions(a);
  if (e.target.id === 'theme') { const c = ['auto', 'clair', 'sombre'], r = document.documentElement, n = c[(c.indexOf(r.dataset.theme || 'auto') + 1) % 3]; if (n === 'auto') delete r.dataset.theme; else r.dataset.theme = n; try { n === 'auto' ? localStorage.removeItem('theme') : localStorage.setItem('theme', n); } catch { } nomTheme(); }
});
const nomTheme = () => { $('#theme').textContent = 'Thème : ' + ({ clair: 'clair', sombre: 'sombre' }[document.documentElement.dataset.theme] || 'automatique'); };
nomTheme(); aller(true);

/* ---------- hors ligne et mises à jour ---------- */
const alerte = $('#alerte'), dire = h => { alerte.innerHTML = h; alerte.hidden = !h; };
addEventListener('offline', () => dire('Hors ligne. Les pages déjà ouvertes restent lisibles, sans garantie d’être à jour.'));
addEventListener('online', () => dire(''));
if (navigator.onLine === false) dispatchEvent(new Event('offline'));
if ('serviceWorker' in navigator && location.protocol === 'https:') navigator.serviceWorker.register('sw.js').then(r => r.addEventListener('updatefound', () => {
  const s = r.installing; s.addEventListener('statechange', () => { if (s.state === 'installed' && navigator.serviceWorker.controller) { dire('Une nouvelle version est prête. <button type="button" id="maj">Actualiser</button>'); $('#maj').onclick = () => { s.postMessage('prendre'); navigator.serviceWorker.addEventListener('controllerchange', () => location.reload(), { once: true }); }; } });
})).catch(() => { });
