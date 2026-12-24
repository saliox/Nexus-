import { lire, fiche, activites, index, chercher, norm } from './donnees.js';
import { ISSUES, esc, lien, nb, jour, euros, periode, TYPES, NOMS, forme, ligne, symbole, REL, barres, avatar } from './outils.js';

const $ = (s, p = document) => p.querySelector(s), $$ = (s, p = document) => [...p.querySelectorAll(s)];
const page = $('#contenu');
const SIGNAL = 'https://github.com/saliox/Nexus-/issues/new?template=erreur.yml';
let tour = 0; // évite qu'une page lente écrase la suivante

const poser = html => { page.innerHTML = html; };
const champ = (q = '', id = 'q', texte = 'Nom, entreprise, dossier…') => `<form class="champ" role="search" data-cherche><input type="search" id="${id}" name="q" value="${esc(q)}" placeholder="${texte}" aria-label="Rechercher une personne, une organisation ou un dossier" autocomplete="off" autocapitalize="off" spellcheck="false" enterkeyhint="search"><button>Chercher</button></form>`;
const pile = D => `<ul class="pile">${D.map(d => `<li><span class="onglet">${esc(d.domaine)}</span><a class="chemise" href="#/fiche/${d.id}"><h3>${esc(d.titre)}</h3><p>${esc(d.accroche)}</p><p class="stade">${d.date.slice(0, 4)}. ${esc(d.procedure)}</p></a></li>`).join('')}</ul>`;
const fermeture = '<button type="button" class="rond fermer-f" data-fermer aria-label="Fermer la fiche"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="m6 6 12 12M18 6 6 18"/></svg></button>';
const plusieurs = (n, un, des) => `${nb(n)} ${n > 1 ? des : un}`;

/* ---------- accueil : éventail ou branches, et version écrite si l'appareil ne sait pas les afficher ---------- */
const MODES = { eventail: { boite: $('#eventail') }, branches: { boite: $('#vivant') } }; let mode = 'eventail', sansImage = false, retour = '#/'; try { if (localStorage.getItem('allure') === 'branches') mode = 'branches'; } catch { }
const immersif = oui => { document.body.classList.toggle('immersif', oui); document.body.classList.toggle('nuit', oui && mode === 'branches'); if (!oui) document.body.classList.remove('feuillet'); for (const [k, m] of Object.entries(MODES)) { const la = oui && k === mode; m.boite.hidden = !la; la ? m.vue?.reveiller() : m.vue?.dormir(); } $('#allure').textContent = mode === 'eventail' ? 'Voir en branches' : 'Voir en éventail'; };
const vers = i => i === 'racine' ? '#/' : '#/?de=' + encodeURIComponent(i);
async function accueil(p) {
  const id = p.get('de') || 'racine', t = tour; retour = location.hash || '#/'; if (document.body.classList.contains('feuillet')) { document.body.classList.remove('feuillet'); MODES[mode].vue?.recadrer?.(); }
  if (!sansImage) {
    const M = MODES[mode];
    if (!M.vue) {
      immersif(true); const commun = { fiche, ouvrir: i => { location.hash = vers(i); }, informer: mot, montrerFiche: i => { location.hash = '#/fiche/' + encodeURIComponent(i); } };
      if (mode === 'eventail') M.vue = (await import('./eventail.js')).monter(M.boite, { ...commun, lire }); else { const [{ monter }, arbre] = await Promise.all([import('./vivant.js'), lire('accueil.json')]); M.vue ||= monter(M.boite, { ...commun, arbre }); }
      if (t !== tour) return; sansImage = !M.vue; window.reseauVivant = MODES.branches.vue; window.eventail = MODES.eventail.vue;
    }
    if (M.vue) { immersif(true); poser(''); if (M.id !== id) { M.id = id; await M.vue.montrer(id); } const h = $('h1', M.boite); if (h && t === tour) document.title = id === 'racine' ? 'Nexus' : h.textContent + ' | Nexus'; return; }
  }
  immersif(false);
  if (id !== 'racine' && !id.includes('|')) { location.replace('#/fiche/' + encodeURIComponent(id)); return; }
  poser(`<h1 tabindex="-1">Qui est lié à qui, et quel document le prouve ?</h1>
    <p class="intro">Cherche un nom, ou commence par <a href="#/recherche?q=Legrand">Legrand</a>, <a href="#/recherche?q=eaux+min%C3%A9rales">eaux minérales</a>, <a href="#/recherche?q=Simone+Veil">Simone Veil</a>.</p>
    <div class="colonnes"><section><h2>Dossiers revus récemment</h2><div id="dos" class="squelette">Chargement…</div></section>
    <section><h2>Ce que contient le registre</h2><div id="reg" class="squelette">Chargement…</div></section></div>`);
  const [D, E] = await Promise.all([lire('dossiers.json'), lire('etat.json')]);
  if (t !== tour) return;
  $('#dos').outerHTML = pile(D.slice(0, 4)) + `<p class="src"><a href="#/dossiers">Voir les ${D.length} dossiers</a></p>`;
  const S = E.stats, somme = Object.values(S.relations).reduce((a, b) => a + b, 0);
  const L = [['Responsables publics', S.fiches.personne, '#/acteurs?t=personne'], ['Représentants d’intérêts', S.fiches.representant, '#/acteurs?t=representant'], ['Autres organisations', S.fiches.organisation, '#/acteurs?t=organisation'],
    ['Décisions de sanction', S.fiches.decision, '#/acteurs?t=decision'], ['Relations sourcées', somme, '#/reseau'], ['Actions de lobbying déclarées', S.activites, '#/chiffres'], ...(S.fiches.sondage ? [['Sondages électoraux', S.fiches.sondage, '#/sondages']] : []), ...(S.scrutins ? [['Scrutins à l’Assemblée', S.scrutins, '#/acteurs?t=personne']] : []), ...(S.fiches.media ? [['Médias et leurs propriétaires', S.fiches.media, '#/medias']] : [])];
  $('#reg').outerHTML = `<table><caption>Mis à jour le ${jour(E.construit)}</caption><thead><tr><th>Contenu</th><th class="num">Nombre réel</th></tr></thead><tbody>${L.map(([n, v, h]) => `<tr><td><a href="${h}">${n}</a></td><td class="num">${nb(v || 0)}</td></tr>`).join('')}</tbody></table>
    <p class="src">Tout provient de registres officiels. <a href="#/methode">Voir les sources et leurs limites</a></p>`;
}
// Maires, présidents d'intercommunalité et conseillers : trop nombreux pour l'index principal, cherchés dans de petits fichiers rangés par deux premières lettres.
async function chercherLocaux(q, n = 12) {
  const m = norm(q).split(' ').filter(w => w.length > 1), k = m.filter(w => !/^(saint|sainte|de|du|des|la|le|les|sur|sous|en|et|maire|mairie)$/.test(w)).sort((a, b) => b.length - a.length)[0]; if (!k) return { total: 0, lignes: [] };
  const L = (await lire(`locaux/noms/${k.slice(0, 2)}.json`).catch(() => [])).filter(l => { const t = norm(`${l[0]} ${l[1]} ${l[2]}`).split(' '); return m.every(w => /^maire/.test(w) || t.some(x => x.startsWith(w))); }), exact = l => (norm(l[1]) === norm(q) || norm(l[0]) === m.filter(w => !/^maire/.test(w)).join(' ') ? 0 : 2) + (l[2] === 'Maire' ? 0 : 1);
  return { total: L.length, lignes: L.sort((a, b) => exact(a) - exact(b)).slice(0, n) };
}
const ligneLocale = l => `<li><a class="ligne" href="${l[4] ? '#/fiche/' + encodeURIComponent(l[4]) : `#/locaux?d=${encodeURIComponent(l[3])}&q=${encodeURIComponent(/^reg/.test(l[3]) ? l[1] : l[0])}`}">${forme('personne')}<span><b>${esc(l[1])}</b><span class="s">${esc(l[2])}${l[0] ? `, ${esc(l[0])}` : ''}</span></span><span class="d">${/^reg/.test(l[3]) ? '' : esc(l[3])}</span></a></li>`;
// Rubriques du menu qui répondent à la recherche : « sondage », « rappel », « 49.3 »
const rubriques = (q, n = 3) => { const m = norm(q).split(' ').filter(w => w.length > 2 || /\d/.test(w)); if (!m.length) return []; return $$('#volet nav a[href]').map(a => { const t = norm(a.textContent).split(' '), x = norm(a.dataset.mots || '').split(' '); return [m.every(w => t.some(y => y.startsWith(w))) ? 2 : m.every(w => [...t, ...x].some(y => y.startsWith(w))) ? 1 : 0, a.getAttribute('href'), a.textContent]; }).filter(x => x[0]).sort((a, b) => b[0] - a[0]).slice(0, n); };
const blocRub = L => L.length ? `<h2>${L.length > 1 ? 'Rubriques' : 'Rubrique'}</h2><ul class="liste">${L.map(x => `<li class="act"><a href="${esc(x[1])}"><b>${esc(x[2])}</b></a></li>`).join('')}</ul>` : '';
async function resultats(q, cible, t0) {
  const k = tour, elus = lo => lo.total ? `<h2>${plusieurs(lo.total, 'élu local', 'élus locaux')}</h2><ul class="liste">${lo.lignes.map(ligneLocale).join('')}</ul>${lo.total > lo.lignes.length ? '<p class="src">Ajoute le nom de la commune ou de l’élu pour préciser.</p>' : ''}` : '';
  let fini = false; const attente = t0 ? Promise.resolve({ total: 0 }) : chercherLocaux(q); attente.then(lo => { if (!fini && lo.total && k === tour) cible.innerHTML = elus(lo); }); // les élus locaux arrivent les premiers : on les montre sans attendre
  const [r, lo] = await Promise.all([chercher(q, t0 ? l => NOMS[l[1]] === t0 : undefined), attente]), local = elus(lo); fini = true; if (k !== tour) return;
  const rub0 = t0 ? '' : blocRub(rubriques(q, 6));
  if (local && (!r.total || r.approche)) { cible.innerHTML = rub0 + local; return; }
  if (!r.total && rub0) { cible.innerHTML = rub0; return; }
  if (!r.total) { cible.innerHTML = `<h2>Aucun résultat pour « ${esc(q)} »</h2><p>Vérifie l’orthographe ou essaie un seul mot. Le registre couvre les députés depuis 2002, les sénateurs et ministres depuis 1959, les eurodéputés depuis 1979 et les représentants d’intérêts depuis 2017. Il couvre aussi les maires et les conseillers départementaux et régionaux en fonction. Une entreprise sans lien déclaré n’y est pas.</p>`; return; }
  cible.innerHTML = `<h2>${plusieurs(r.total, 'résultat', 'résultats')}${r.approche ? ' à l’orthographe proche' : ''}</h2><ul class="liste">${r.lignes.map(l => ligne(l[0], NOMS[l[1]], l[2], l[3], TYPES[NOMS[l[1]]][1] === 'Responsable public' ? '' : TYPES[NOMS[l[1]]][1])).join('')}</ul>${r.total > r.lignes.length ? `<p class="src">Les ${r.lignes.length} plus pertinents sont affichés. Ajoute un mot pour préciser.</p>` : ''}`;
  if (rub0) cible.insertAdjacentHTML('afterbegin', rub0);
  if (local) cible.insertAdjacentHTML(r.total > 12 && lo.lignes.some(l => norm(l[1]) === norm(q) || norm(l[0]) === norm(q)) ? 'afterbegin' : 'beforeend', local);
}
async function recherche(p) {
  const q = p.get('q') || ''; $('#q').value = q;
  poser(`<h1 tabindex="-1">Recherche</h1><div id="reponse" aria-live="polite">${q ? '<p class="squelette">Recherche en cours…</p>' : '<p>Écris un nom dans le champ du haut, ou dicte-le avec le micro.</p>'}</div>`);
  if (q) await resultats(q, $('#reponse'));
}

/* ---------- barre du haut : recherche en direct, dictée, menu ---------- */
let effacer; function mot(t, url) { const m = $('#mot'); m.textContent = t; if (url) { const a = Object.assign(document.createElement('a'), { href: lien(url), rel: 'noopener', textContent: 'Ouvrir la source' }); m.append(' ', a); } m.hidden = false; clearTimeout(effacer); effacer = setTimeout(() => { m.hidden = true; }, 5000); }
{
  const q = $('#q'), res = $('#res'), menu = $('#menu'), volet = $('#volet'), fermer = () => { res.hidden = true; }; let m;
  const choix = l => (document.body.classList.contains('immersif') ? '#/?de=' : '#/fiche/') + encodeURIComponent(l[0]);
  let demande = 0; const voir = async () => { const v = q.value.trim(), t = ++demande; if (v.length < 2) return fermer(); const r = await chercher(v, undefined, 7), lo = v.length > 2 && (r.total < 7 || r.approche) ? await chercherLocaux(v, 4) : { total: 0 }; if (t !== demande) return; const rub = rubriques(v), sansIndex = (lo.total || rub.length) && (r.approche || !r.total); if (sansIndex) { r.total = 0; } res.innerHTML = blocRub(rub) + (r.approche && !sansIndex ? '<h2>À l’orthographe proche</h2>' : '') + (r.total ? `<ul class="liste">${r.lignes.map(l => ligne(l[0], NOMS[l[1]], l[2], l[3], '', choix(l))).join('')}</ul>${r.total > 7 ? `<p class="src"><a href="#/recherche?q=${encodeURIComponent(v)}">Voir les ${nb(r.total)} résultats</a></p>` : ''}` : lo.total || rub.length ? '' : `<p class="src">Aucun résultat pour « ${esc(v)} ». Vérifie l’orthographe ou essaie un seul mot.</p>`) + (lo.total ? `<h2>Élus locaux</h2><ul class="liste">${lo.lignes.map(ligneLocale).join('')}</ul>` : ''); res.hidden = false; };
  q.addEventListener('focus', () => { index().catch(() => { }); if (q.value.trim().length > 1 && document.body.classList.contains('immersif')) voir(); });
  q.addEventListener('input', () => { clearTimeout(m); m = setTimeout(voir, 110); });
  $('#rech').addEventListener('submit', e => { e.preventDefault(); clearTimeout(m); demande++; const v = q.value.trim(); fermer(); q.blur(); if (v) location.hash = '#/recherche?q=' + encodeURIComponent(v); });
  $('.haut').addEventListener('keydown', e => { if (e.key === 'Escape') { fermer(); q.focus(); } if (/^Arrow(Down|Up)$/.test(e.key) && !res.hidden) { const L = [q, ...$$('a', res)], i = L.indexOf(document.activeElement) + (e.key === 'ArrowDown' ? 1 : -1); if (L[i]) { e.preventDefault(); L[i].focus(); } } });
  document.addEventListener('pointerdown', e => { if (!e.target.closest('.haut')) fermer(); }); res.addEventListener('click', e => { if (e.target.closest('a')) { demande++; fermer(); q.value = ''; } });
  const ouvrir = o => { volet.classList.toggle('la', o); volet.inert = !o; menu.setAttribute('aria-expanded', o); (o ? $('#fermer') : menu).focus({ preventScroll: true }); };
  menu.onclick = () => ouvrir(true); $('#fermer').onclick = $('#voile').onclick = () => ouvrir(false); volet.addEventListener('click', e => { if (e.target.closest('a')) ouvrir(false); }); volet.addEventListener('keydown', e => { if (e.key === 'Escape') ouvrir(false); });
  // Dictée : le son est traité par le navigateur, jamais par Nexus. Voir la page Mentions légales.
  const Voix = window.SpeechRecognition || window.webkitSpeechRecognition, micro = $('#micro');
  if (Voix) { micro.hidden = false; let v; micro.onclick = () => { if (v) { v.stop(); return; } v = new Voix(); v.lang = 'fr-FR'; v.interimResults = true; micro.setAttribute('aria-pressed', 'true'); index().catch(() => { });
    v.onresult = e => { q.value = [...e.results].map(r => r[0].transcript).join(' ').replace(/[.?!]$/, '').trim(); voir(); }; v.onerror = e => { mot({ 'not-allowed': 'Le micro est bloqué pour ce site. Autorise-le dans les réglages du navigateur.', 'no-speech': 'Rien entendu. Réessaie en parlant près du micro.', network: 'La dictée demande une connexion.' }[e.error] || 'La dictée n’est pas disponible ici.'); }; v.onend = () => { v = null; micro.setAttribute('aria-pressed', 'false'); }; try { v.start(); } catch { v = null; micro.setAttribute('aria-pressed', 'false'); } }; }
}

/* ---------- annuaire ---------- */
async function acteurs(p) {
  const t = p.get('t') || 'personne', g = p.get('g') || '', a = p.get('a') ?? (t === 'personne' ? '1' : ''), n = Math.max(1, +p.get('p') || 1), q = p.get('q') || '';
  poser(`<h1 tabindex="-1">Acteurs</h1><p class="squelette">Chargement de l’annuaire…</p>`);
  const k = tour, I = await index(t === 'organisation', false); if (k !== tour) return;
  const mots = norm(q).split(' ').filter(Boolean);
  let L = I.lignes.filter((l, i) => NOMS[l[1]] === t && (!a || l[6]) && (!g || I.facettes[l[7]] === g) && mots.every(m => I.mots[i].some(w => w.startsWith(m))));
  const tri = p.get('o') || (t === 'personne' ? 'nom' : 'liens');
  if (tri === 'nom') L = [...L].sort((x, y) => x[2].split(' ').slice(1).join(' ').localeCompare(y[2].split(' ').slice(1).join(' '), 'fr') || x[2].localeCompare(y[2], 'fr'));
  if (t !== 'personne' && tri === 'nom') L.sort((x, y) => x[2].localeCompare(y[2], 'fr'));
  const PAR = 50, pages = Math.max(1, Math.ceil(L.length / PAR)), url = o => '#/acteurs?' + new URLSearchParams(Object.entries({ t, g, a, q, o: tri, ...o }).filter(([c, v]) => v !== '' || c === 'a'));
  const types = [['personne', 'Responsables publics'], ['representant', 'Représentants d’intérêts'], ['organisation', 'Autres organisations'], ['parti', 'Partis politiques'], ['institution', 'Institutions et groupes'], ['proprietaire', 'Propriétaires de médias'], ['media', 'Médias'], ['decision', 'Décisions de sanction']];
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
  poser(`<h1 tabindex="-1">Affaires et dossiers</h1><p class="squelette">Chargement…</p>`);
  const k = tour, D = [...await lire('dossiers.json')].sort((x, y) => y.date.localeCompare(x.date)), [d, f, e, q, c] = ['d', 'f', 'e', 'q', 'c'].map(x => p.get(x) || ''), uniq = L => [...new Set(L)].sort((x, y) => x.localeCompare(y, 'fr')), n = Math.max(1, +p.get('p') || 1), PAR = 20;
  if (k !== tour) return;
  // une issue favorable se cherche aussi facilement qu'une condamnation
  const m = norm(q).split(' ').filter(Boolean), L = D.filter(x => (!d || x.domaine === d) && (!f || (x.f || []).includes(f)) && (!e || !ISSUES[e] || (x.e || []).some(y => ISSUES[e][1].test(y))) && (!c || x.c === c) && (!m.length || m.every(w => norm(`${x.titre} ${x.accroche} ${x.q || ''}`).includes(w))));
  const url = o => '#/dossiers?' + new URLSearchParams(Object.entries({ d, f, e, q, c, ...o }).filter(x => x[1])), menu = (nom, t, v, O) => `<label>${t}<select name="${nom}"><option value="">Tous</option>${O.map(([a, b]) => `<option value="${esc(a)}"${a === v ? ' selected' : ''}>${esc(b)}</option>`).join('')}</select></label>`;
  poser(`<h1 tabindex="-1">${c === 'cjr' ? 'Ministres jugés' : 'Affaires et dossiers'}</h1>${c === 'cjr' ? `<p class="intro">Tous les ministres jugés depuis 1993 par la Cour de justice de la République, la seule qui peut juger un acte commis dans leurs fonctions, et un non-lieu prononcé après enquête.</p><p>Elle réunit trois magistrats et douze parlementaires. Sa suppression a été proposée en 2013 et en 2019, sans aboutir.</p><p class="src">Source : <a href="https://www.vie-publique.fr/eclairage/19542-la-cour-de-justice-de-la-republique-une-institution-contestee" rel="noopener">Vie publique, la Cour de justice de la République</a>. <a href="#/dossiers">Voir tous les dossiers</a></p>` : `<p class="intro">Chaque phrase porte sa source, et chaque source dit si le document a été lu en entier ou par extrait. L’étape de la procédure et la date de vérification sont toujours indiquées.</p><p><a href="#/dossiers?c=cjr">Ministres jugés par la Cour de justice de la République</a></p>`}
    <form class="filtres" data-filtres>${c ? `<input type="hidden" name="c" value="${esc(c)}">` : ''}${menu('d', 'Domaine', d, uniq(D.map(x => x.domaine)).map(x => [x, x]))}${menu('f', 'Parti ou gouvernement', f, uniq(D.flatMap(x => x.f || [])).map(x => [x, x]))}${menu('e', 'Issue', e, Object.entries(ISSUES).map(([a, b]) => [a, b[0]]))}<label>Contient<input class="texte" name="q" value="${esc(q)}" autocomplete="off"></label></form>
    <p class="note" role="status">${plusieurs(L.length, 'dossier', 'dossiers')}${L.length > PAR ? `, page ${n} sur ${Math.ceil(L.length / PAR)}` : ''}${e ? '. Un dossier apparaît dans chaque issue qu’il contient.' : ''}</p>${pile(L.slice((n - 1) * PAR, n * PAR))}
    ${L.length > PAR ? `<nav class="actions" aria-label="Pages">${n > 1 ? `<a class="bouton creux" href="${esc(url({ p: n - 1 }))}">Page précédente</a>` : ''}${n * PAR < L.length ? `<a class="bouton creux" href="${esc(url({ p: n + 1 }))}">Page suivante</a>` : ''}</nav>` : ''}
    <h2>Sondages</h2><p>Tous les sondages électoraux depuis 2016 : qui les commande, quelles questions sont posées, quels candidats manquent. <a href="#/sondages">Voir les sondages</a></p>
    <h2>Décisions des autorités</h2><p>Concurrence, marchés financiers, données personnelles et conventions judiciaires, importées automatiquement. <a href="#/autorites">Voir les décisions</a></p>`);
}

/* ---------- fiche ---------- */
const ORDRE = ['dossier', 'influence', 'voyage', 'propriete', 'dirige', 'detient', 'marche', 'commande', 'realise', 'gouvernement', 'groupe', 'rattachement', 'sanction', 'convention', 'client', 'membre', 'parrainage', 'enquete', 'organisme', 'commission', 'etudes', 'amitie'];
let etatSources;
const releve = async cles => { etatSources ||= (await lire('etat.json')).sources; return cles.map(c => etatSources.find(s => s.nom === c)).filter(Boolean).map(s => `<a href="${lien(s.url)}" rel="noopener">${esc(s.editeur)}, ${esc(s.titre[0].toLowerCase() + s.titre.slice(1))}</a>${s.releve ? `, relevé du ${jour(s.releve)}` : ''}`).join(' ; '); };
const DEC = { A: 'Compte approuvé', AM: 'Compte approuvé', R: 'Compte rejeté par la commission', HD: 'Compte déposé hors délai' }, decision = c => DEC[c] || (/^AR/.test(c) ? 'Compte approuvé après correction' : /^A/.test(c) ? 'Compte approuvé' : '');
const SRC = { detient: ['interets'], influence: ['influence'], voyage: ['cadeaux'], groupe: ['assemblee', 'senat', 'europe'], rattachement: ['assemblee'], commission: ['assemblee'], etudes: ['assemblee'], amitie: ['assemblee'], enquete: ['assemblee'], organisme: ['assemblee'], gouvernement: ['gouvernement', 'assemblee'], client: ['lobbying'], membre: ['lobbying'], sanction: ['concurrence'], convention: ['cjip'], parrainage: ['parrainages'], propriete: ['medias'], dirige: ['entreprises'], marche: ['marches'], commande: ['sondages'], realise: ['sondages'] };
const srcDe = (t, f, L) => t === 'sanction' ? [...new Set(L.map(r => (r[1] ? f.id : r[2]).startsWith('amf-') ? 'amf' : 'concurrence'))] : t !== 'groupe' ? SRC[t] : [...new Set(L.map(r => { const x = r[1] ? f.id : r[2]; return x.startsWith('senat') ? 'senat' : x.startsWith('pe-') ? 'europe' : 'assemblee'; }))];

async function vueFiche(id) {
  poser('<p class="squelette">Chargement de la fiche…</p>');
  const k = tour, f = await fiche(id); if (k !== tour) return;
  if (!f) { poser(`<h1 tabindex="-1">Fiche introuvable</h1><p>Elle a pu être retirée ou renommée. <a href="#/corrections">Voir les corrections</a></p>`); return; }
  if (f.t === 'dossier') return vueDossier(f);
  if (f.t === 'sondage') return vueSondage(f);
  const [c, genre] = TYPES[f.t], G = {};
  for (const r of f.r || []) (G[r[0] + r[1]] ||= []).push(r);
  const S = [], tard = async (m, L) => { for (const c of L) if (f[c]) { const [t, so, u, v] = (await import(m)).TITRES[c]; S.push(`<h2>${t}</h2><div data-tard="${c}" class="squelette">Chargement…</div><p class="src">Source : ${await releve([so])}${u ? `. <a href="${u}">${v}</a>` : ''}</p>`); } };
  const bloc = f.aff || f.fui || f.camp ? (await import('./affaires.js')).affaires(f) : '';
  if (f.mandats?.length) S.push(`<h2>Mandats</h2><ul class="liste mandats">${f.mandats.map(m => `<li><b>${esc(m[0])}</b>${m[1] && m[1] !== 'France' ? `, ${esc(m[1])}` : ''}<br><span class="note">${m[2] ? (m[3] ? `Du ${jour(m[2])} au ${jour(m[3])}` : `Depuis le ${jour(m[2])}`) : 'Dates non documentées'}${m[4] ? `. ${esc(m[4])}` : ''}</span></li>`).join('')}</ul><p class="src">Source : ${await releve([...new Set(f.mandats.map(m => /^Sénat/.test(m[0]) ? 'senat' : /europ/.test(m[0]) ? 'europe' : /^Président/.test(m[0]) ? 'gouvernement' : 'assemblee'))])}</p>`);
  await tard('./registres.js', ['com', 'sco']); await tard('./etat.js', ['pdr']);
  if (f.loc) S.push(`<h2>Mandats locaux</h2><ul class="liste mandats">${f.loc.map(m => `<li><b>${esc(m[0])}</b>${m[1] ? `, ${esc(m[1])}` : ''}<br><span class="note">${m[2] ? `Depuis le ${jour(m[2])}` : 'Date non documentée'}</span></li>`).join('')}</ul><p class="src">Source : ${await releve(['elus_locaux'])}. <a href="#/locaux">Tous les élus locaux</a></p>`);
  if (f.dits?.length) S.push(`<h2>Déclarations publiques</h2><p class="note">Ce que la personne a dit elle-même.</p>${f.dits.map(d => `<div class="citation"><b>${esc(d.sujet)}</b><p>${esc(d.texte)}</p><p class="src">${jour(d.date)}. <a href="${lien(d.source.url)}" rel="noopener">${esc(d.source.titre)}</a></p></div>`).join('')}`);
  if (f.cand || f.pr22) S.push(`<h2>Présidentielle</h2>${f.cand ? `<p><b>2027</b> : ${f.cand[0] === 'declaree' ? 'candidature déclarée' : 'candidature évoquée, sans annonce'}${f.cand[1] ? `. ${esc(f.cand[1])}` : ''}. <a href="${lien(f.cand[2])}" rel="noopener">Source</a>, relevé du ${jour(f.cand[3])}.</p>` : ''}${f.pr22 ? `<p><b>2022</b> : ${f.pr22[0][1].toLocaleString('fr-FR')} % des voix au premier tour (${nb(f.pr22[0][0])})${f.pr22[1] ? `, ${f.pr22[1][1].toLocaleString('fr-FR')} % au second (${nb(f.pr22[1][0])})` : ''}.${f.pr22[2] ? ` Compte de campagne : ${euros(f.pr22[2][1])} de dépenses retenues, ${euros(f.pr22[2][2])} remboursés par l’État.` : ''}</p>` : ''}<p class="src"><a href="#/presidentielle">Comparer avec les autres candidats</a>. Sources : ${await releve(['presidentielle'])}</p>`);
  if (f.verif) S.push(`<h2>Affirmations vérifiées <span class="note">${f.verif.length}</span></h2><p class="note">Le média choisit ce qu’il vérifie : ce nombre ne mesure pas la fiabilité de la personne.</p><ul class="liste">${f.verif.map(v => `<li class="act"><p>« ${esc(v.dit)} »</p><p class="etiq"><b>${esc(v.verdict)}</b>, selon ${esc(v.media)}, ${jour(v.date)}. <a href="${lien(v.url)}" rel="noopener">Lire la vérification</a></p></li>`).join('')}</ul><p class="src">Source : ${await releve(['verifications'])}. <a href="#/verifications">Toutes les vérifications</a></p>`);
  const fil = positions(f); if (fil) S.push(fil + `<p class="src">Sources : ${await releve(['assemblee', 'senat', 'europe'].filter(s => (f.r || []).some(r => r[0] === 'groupe' && !r[1] && srcDe('groupe', f, [r])[0] === s) || (s === 'assemblee' && G.rattachement0)))}</p>`);
  if (f.camp) S.push(`<h2>Comptes de campagne</h2><p class="note">Montants retenus par la commission de contrôle. Le remboursement vient de l’État.</p>${f.camp.map(c => `<div class="citation"><b>${esc(c[1])} ${esc(c[0])}</b><p class="note">${esc(c[2])}</p><dl class="etat">${[['Dépenses', c[3]], ['Recettes', c[4]], ['Dons', c[5]], ['Apport des partis', c[6]], ['Apport personnel', c[7]], ['Remboursement', c[8]]].map(([n, v]) => `<div><dt>${n}</dt><dd>${v == null ? 'Non publié' : euros(v)}</dd></div>`).join('')}${decision(c[9]) ? `<div><dt>Décision</dt><dd>${decision(c[9])}</dd></div>` : ''}</dl><p class="src"><a href="${lien(c[10])}" rel="noopener">Tableau officiel</a></p></div>`).join('')}${f.camp.some(c => c[9] === 'R') ? '<p class="avert">Un compte rejeté est ensuite examiné par le juge de l’élection, qui peut décider autrement. Sa décision, quand Nexus l’a retrouvée, est en haut de la fiche.</p>' : ''}<p class="src">Source : ${await releve(['campagnes'])}</p>`);
  if (f.votes || f.gpv) S.push(`<h2 id="votes">Votes à l’Assemblée, loi par loi</h2><p class="note">${f.votes ? 'Le dernier vote public de l’Assemblée sur chaque loi. « N’a pas pris part » ne prouve pas une absence : l’élu pouvait être en commission ou avoir choisi de ne pas voter.' : `Position de la majorité du groupe${f.t === 'parti' ? ` correspondant à l’Assemblée (${f.gpv.map(g => esc(g[1])).filter((x, i, L) => L.indexOf(x) === i).join(', ')})` : ''} au dernier vote public sur chaque loi.`}</p><p class="actions">${f.prg || f.votes?.some(v => v[0] === '17') ? `<a class="bouton creux" href="#/programmes?${f.prg ? `pr=${f.prg}` : `e=${encodeURIComponent(f.id)}`}">Comparer au programme de 2024</a>` : ''}<a class="bouton creux" href="${f.votes ? `#/duel?a=${encodeURIComponent(f.id)}&l=${f.votes[0][0]}">Comparer à un autre député` : `#/accords?g=${encodeURIComponent(f.gpv[0][0])}">Avec qui vote ce groupe ?`}</a></p><div data-chambre="an" class="squelette">Chargement des votes…</div>${f.votes ? `<details><summary>Tous ses votes, amendements compris</summary><div class="cadre" tabindex="0" role="region" aria-label="Tableau"><table><thead><tr><th>Législature</th><th class="num">Votes exprimés</th><th class="num">Différents du groupe</th></tr></thead><tbody>${f.votes.map(v => `<tr><td>${v[0]}e</td><td class="num">${nb(v[1])}</td><td class="num">${nb(v[2])}${v[1] ? ` (${(v[2] / v[1] * 100).toLocaleString('fr-FR', { maximumFractionDigits: 1 })} %)` : ''}</td></tr>`).join('')}</tbody></table></div><div id="zv"><p class="actions"><button class="bouton creux" type="button" data-votes="${esc(f.id)}">Chercher dans tous ses votes</button></p></div></details>` : ''}<p class="src">Source : ${await releve(['votes'])}. Beaucoup de lois sont votées à main levée : l’Assemblée ne publie alors pas le vote de chacun.</p>`);
  if (f.veu || f.gpe) S.push(`<h2>Votes au Parlement européen</h2><p class="note">${f.veu ? 'Textes entiers votés par appel nominal depuis 2019.' : 'Position de la majorité des eurodéputés du parti, sur les textes entiers votés depuis 2019.'} Un titre en anglais est celui d’origine, quand le titre français n’a pas été trouvé.</p><div data-chambre="ue" class="squelette">Chargement des votes…</div><p class="src">Source : ${await releve(['europe_votes'])}</p>`);
  if (f.vse || f.gse) S.push(`<h2>Votes au Sénat</h2><p class="note">Scrutins publics sur l’ensemble d’un texte. ${f.vse ? 'Au Sénat, un groupe peut voter pour ses membres absents : une position publiée ne prouve pas la présence.' : 'Position de la majorité du groupe.'}</p><div data-chambre="senat" class="squelette">Chargement des votes…</div><p class="src">Source : ${await releve(['senat_votes'])}</p>`);
  await tard('./registres.js', ['ini']); await tard('./elus.js', ['pre', 'qst']);
  if (f.amd || f.amo) S.push(`<h2>Amendements</h2><div data-tard="${f.amd ? 'amd' : 'amo'}" class="squelette">Chargement…</div><p class="src">Source : ${await releve(f.amo ? ['amendements', 'amendements_senat'] : [f.mandats?.some(m => /^Député/.test(m[0])) && 'amendements', f.mandats?.some(m => /^Sénat/.test(m[0])) && 'amendements_senat'])}. <a href="#/amendements">Toutes les organisations</a></p>`);
  if (f.cc || f.aidp || f.sub) { const T = await import('./textes.js'); if (f.cc) S.push(T.conseilConst(f, await releve(['constit']))); if (f.aidp) S.push(T.presseFiche(f, await releve(['presse']))); if (f.sub) S.push(T.subFiche(f, await releve(['associations']))); }
  if (f.comptes) S.push(await vueComptes(f));
  if (f.ref) S.push((await import('./referendums.js')).bloc(f, await releve(['constit'])));
  if (f.a49) S.push(`<h2>Article 49.3, sans vote de l’Assemblée</h2><div data-tard="art49" class="squelette">Chargement…</div><p class="src">Source : ${await releve(['art49'])}</p>`);
  if (f.cad) { const { don } = await import('./argent.js'), V = f.cad.map(x => ({ date: x[0], genre: x[1], objet: x[2], lieu: x[3], dates: x[4], payeur: x[5], valeur: x[6], url: x[7] })); S.push(`<h2>Voyages et cadeaux déclarés <span class="note">${V.length}</span></h2><p class="note">Déclarés par l’élu lui-même. Accepter est légal si c’est déclaré.</p><ul class="liste">${V.slice(0, 5).map(x => don(x)).join('')}</ul>${V.length > 5 ? `<details><summary><b>Voir les ${V.length - 5} autres</b></summary><ul class="liste">${V.slice(5).map(x => don(x)).join('')}</ul></details>` : ''}<p class="src">Source : ${await releve(['cadeaux'])}. <a href="#/etranger">Tous les élus</a></p>`); }
  await tard('./elus.js', ['itv', 'res']); await tard('./registres.js', ['dep', 'ade', 'bru']); await tard('./entreprises.js', ['bil', 'lab', 'rsa', 'rap', 'ega']); await tard('./etat.js', ['rfs']); await tard('./budget.js', ['ope', 'fue', 'ges']);
  if (f.rpt) S.push(`<h2>Rapport</h2><p>Rapport publié${f.rpt[0] ? ` le ${jour(f.rpt[0])}` : ''} : <a href="${lien(f.rpt[1])}" rel="noopener">lire le texte officiel</a>.</p><p class="src">Source : ${await releve(['enquetes'])}. <a href="#/enquetes">Toutes les commissions d’enquête</a></p>`);
  if (f.arc) S.push((await import('./medias.js')).arcom(f) + `<p class="src">Source : ${await releve(['arcom'])}</p>`);
  if (f.par) S.push(`<h2>Temps de parole des partis</h2><div data-tard="parole" class="squelette">Chargement…</div><p class="src">Source : ${await releve(['parole'])}. Responsables politiques seulement, hors périodes électorales.</p>`);
  if (f.genre === 'cjip') S.push(`<p class="avert">Une convention judiciaire d’intérêt public éteint les poursuites contre le paiement d’une amende. Ce n’est pas une condamnation et elle ne vaut pas reconnaissance de culpabilité.${f.total ? '' : ' Le montant est à lire dans le document signé.'}</p>`);
  if (f.genre === 'amf') S.push(`<p class="avert">${f.recours ? 'La page de l’AMF signale un recours contre cette décision.' : 'Aucun recours signalé sur la page de l’AMF au dernier relevé.'} Le montant est à lire dans la décision. Les personnes physiques visées ne sont pas nommées ici.</p>`);
  if (Array.isArray(f.rec?.[1]) && f.rec[1].length) S.push(`<h2>Suites en justice</h2><ol class="chrono">${f.rec[1].map(x => `<li><b>${x[0] ? jour(x[0]) : 'Date non lue'}</b><a href="${lien(x[2])}" rel="noopener">${esc(x[1])}</a></li>`).join('')}</ol><p class="note">« Réformation » veut dire que le juge a modifié la décision, souvent le montant. « Rejet » d’un pourvoi veut dire que l’arrêt attaqué est maintenu.</p><p class="src">Page officielle lue le ${jour(f.rec[0])}. Source : ${await releve(['recours'])}</p>`);
  if (f.montants) S.push(`<h2>Montants par entreprise</h2><div class="cadre" tabindex="0" role="region" aria-label="Tableau"><table><thead><tr><th>Entreprise</th><th class="num">Sanction</th></tr></thead><tbody>${[...f.montants].sort((a, b) => b[1] - a[1]).map(([e, v]) => `<tr><td><a href="#/fiche/${encodeURIComponent(e)}">${esc((f.r.find(r => r[2] === e) || [])[3] || e)}</a></td><td class="num">${euros(v)}</td></tr>`).join('')}</tbody></table></div><p class="avert">Montants publiés par l’Autorité à la date de la décision. ${f.rec?.[1]?.length && f.rec[1] !== 'definitive' ? 'Des juges ont ensuite statué : lire les suites ci-dessous.' : f.rec?.[1] === 'definitive' ? 'La décision est définitive : aucun recours n’a été formé.' : 'Aucun recours signalé sur la page officielle.'} Source : ${await releve(['concurrence'])}</p>`);
  if (f.missions) S.push(`<h2>Missions auprès d’un ministre</h2><p class="note">Un parlementaire en mission aide un ministre pendant quelques mois. Il n’est pas membre du gouvernement.</p><ul class="liste mandats">${f.missions.map(m => `<li><b>${esc(m[0])}</b><br><span class="note">${m[2] ? `Du ${jour(m[1])} au ${jour(m[2])}` : `Depuis le ${jour(m[1])}`}</span></li>`).join('')}</ul><p class="src">Source : ${await releve(['assemblee'])}</p>`);
  if (f.marches?.derniers) { const m = f.marches; S.push(`<h2>Marchés publics</h2><p>${plusieurs(m.n, 'marché distinct', 'marchés distincts')} dans les données publiées par les acheteurs${m.cadres ? `, dont ${plusieurs(m.cadres, 'accord-cadre', 'accords-cadres')}` : ''}.</p><p class="avert">Nexus n’affiche pas de total en euros : les données répètent un marché à chaque modification, et beaucoup de montants sont des plafonds, pas des dépenses. Obtenir un marché n’a rien d’irrégulier.</p>${m.ans.length > 1 ? `<h3>Marchés par année de notification</h3>${barres(m.ans, nb)}` : ''}<h3>Les plus récents</h3><ul class="liste">${m.derniers.map(g => `<li class="act"><p>${esc(g[1])}</p><p class="etiq">${g[3] ? jour(g[3]) + '. ' : ''}${esc(g[2])}. ${g[0] ? `<b>${euros(g[0])}</b> ${g[5] ? 'au plus (accord-cadre)' : 'annoncés'}` : 'Montant absent ou jugé aberrant'}. Identifiant ${esc(g[4])}</p></li>`).join('')}</ul><p class="src">Source : ${await releve(['marches'])}</p>`); }
  if (f.exercices?.length) S.push(`<h2>Moyens déclarés</h2><div class="cadre" tabindex="0" role="region" aria-label="Tableau"><table class="empile"><caption>Fourchettes déclarées par l’organisation elle-même. Source : ${await releve(['lobbying'])}</caption><thead><tr><th>Exercice</th><th>Dépenses de lobbying</th><th class="num">Salariés dédiés</th><th class="num">Actions</th></tr></thead><tbody>${f.exercices.map(e => `<tr><td data-l="Exercice">${e[0]?.slice(0, 4) === e[1]?.slice(0, 4) ? e[0]?.slice(0, 4) : `${e[0]?.slice(0, 4)}–${e[1]?.slice(0, 4)}`}</td><td data-l="Dépenses">${esc(e[2] || (e[7] ? 'Déclaration manquante' : 'Non déclarées'))}</td><td class="num" data-l="Salariés">${e[4] ?? '–'}</td><td class="num" data-l="Actions">${nb(e[5])}</td></tr>`).join('')}</tbody></table></div>`);
  if (f.secteurs?.length) S.push(`<h2>Secteurs d’activité</h2><p>${f.secteurs.map(esc).join(', ')}</p><p class="src">Source : ${await releve(['lobbying'])}</p>`);
  if (f.nact) S.push(`<h2 id="actions">Actions de lobbying déclarées</h2><div id="act"><button class="bouton creux" type="button" data-act="${esc(f.id)}">Afficher ${plusieurs(f.nact, 'action', 'actions')}</button></div>`);
  for (const t of ORDRE) for (const sens of [0, 1]) {
    const L = G[t + sens]; if (!L || (t === 'dossier' && bloc)) continue; // déjà en tête de fiche
    S.push(`<section data-rel="${t + sens}"><h2>${REL[t][sens]} <span class="note">${nb(L.length)}</span></h2>${rendreRel(L, 12)}<p class="src">${SRC[t] ? 'Source : ' + await releve(srcDe(t, f, L)) : 'Les sources sont dans chaque dossier, phrase par phrase.'}${t === 'rattachement' ? '. Le rattachement est déclaré chaque année pour répartir l’aide publique. Il peut différer du groupe politique.' : t === 'gouvernement' && f.rappro ? '. Ces fonctions sont rapprochées par le nom et la période, sans identifiant commun entre les sources.' : ''}</p></section>`);
  }
  if (f.voir) S.push(`<h2>Même nom, à vérifier</h2><p class="note">Ces fiches portent un nom identique mais aucun identifiant commun ne prouve qu’il s’agit de la même entité.</p><ul class="liste">${f.voir.map(v => ligne(v[0], 'organisation', v[1], '')).join('')}</ul>`);
  const vie = f.naiss ? `${f.fem || /^(Députée|Sénatrice)/.test(f.mandats?.[0]?.[0] || '') ? 'Née' : f.mandats?.some(m => /^(Député|Sénateur)$/.test(m[0])) ? 'Né' : 'Naissance'} en ${f.naiss}${f.deces ? `, décès en ${f.deces}` : ''}` : '';
  if (k !== tour) return;
  const rail = S.map((s, i) => [i, (s.match(/<h2[^>]*>([^<]+)/) || [])[1]?.trim()]).filter(x => x[1]);
  poser(`${fermeture}<article class="fiche k-${c}"><div class="feuille"><header class="ft">${avatar(f.t, f.n)}<div><h1 tabindex="-1">${esc(f.n)}</h1><p class="chapo">${esc(f.s)}</p></div></header>
    <p class="note">${[genre, vie, f.prof, f.al?.length ? 'Aussi connu sous : ' + f.al.join(', ') : '', f.ville, f.inscrit ? `Inscrit depuis le ${jour(f.inscrit)}` : '', f.cesse ? `Désinscrit le ${jour(f.cesse)}` : '', f.date ? jour(f.date) : '', f.total ? `${f.rec?.[1]?.length && f.rec[1] !== 'definitive' ? 'Total avant les recours' : 'Total'} : ${euros(f.total)}` : ''].filter(Boolean).map(esc).join('. ')}</p>
    <p class="note">${(f.liens || []).map(l => `<a href="${lien(l[1])}" rel="noopener">${esc(l[0])}</a>`).join(', ')}</p>
    ${bloc}${enBref(f, rail)}
    <div class="actions">${f.r?.length ? `<a class="bouton" href="#/?de=${encodeURIComponent(f.id)}">Voir le réseau</a>` : ''}<a class="bouton creux" href="${SIGNAL}&title=${encodeURIComponent('Erreur : ' + f.n)}&fiche=${encodeURIComponent(location.href)}" rel="noopener">Signaler une erreur</a></div>
    ${rail.length > 2 ? `<nav class="rail" aria-label="Sur cette fiche">${rail.map(([i, n]) => `<a href="#sec${i}" data-sec="${i}">${n}</a>`).join('')}</nav>` : ''}
    ${S.map((s, i) => `<div id="sec${i}">${s}</div>`).join('')}</div></article>`);
  titre(f.n);
  for (const z of $$('[data-chambre]', page)) import('./votes.js').then(m => m.parActeur(outils, f, z)).catch(() => { z.innerHTML = '<p>Votes momentanément indisponibles.</p>'; }).finally(() => z.classList.remove('squelette'));
  for (const z of $$('[data-tard]', page)) (z.dataset.tard === 'art49' ? import('./argent.js').then(m => m.bloc49(outils, f, z)) : z.dataset.tard === 'parole' ? import('./medias.js').then(m => m.parole(outils, f, z)) : import(/^am/.test(z.dataset.tard) ? './textes.js' : /^(com|sco|ini|dep|ade|bru)$/.test(z.dataset.tard) ? './registres.js' : /^(bil|lab|rsa|rap|ega)$/.test(z.dataset.tard) ? './entreprises.js' : /^(pdr|rfs)$/.test(z.dataset.tard) ? './etat.js' : /^(ope|fue|ges)$/.test(z.dataset.tard) ? './budget.js' : './elus.js').then(m => m.blocs[z.dataset.tard](outils, f, z))).catch(() => { z.innerHTML = '<p>Données momentanément indisponibles.</p>'; }).finally(() => z.classList.remove('squelette'));
  page.addEventListener('click', plus, { signal: arret.signal });
  function plus(e) {
    const b = e.target.closest('[data-tout]');
    if (b) { const s = b.closest('[data-rel]'), L = G[s.dataset.rel], n = $$('li', s).length; $('ul', s).outerHTML = $('ul', document.createRange().createContextualFragment(rendreRel(L, n + 200))).outerHTML; if (n + 200 >= L.length) b.remove(); else b.textContent = `Afficher la suite (${nb(L.length - n - 200)})`; }
  }
}
// Les chiffres clés d'une fiche. Chacun mène à la rubrique qui l'explique : un chiffre seul ne dit pas s'il est bon ou mauvais.
function enBref(f, rail) {
  const v = f.votes?.at(0), p = f.pre?.at(0), som = L => L.reduce((s, x) => s + x[1], 0), nr = t => (f.r || []).filter(r => r[0] === t).length;
  const L = [[/^Votes à/, v && v[1] > 50 && `${(v[2] / v[1] * 100).toLocaleString('fr-FR', { maximumFractionDigits: 1 })} %`, `de votes différents de son groupe${v && v[0] !== '17' ? ` (${v[0]}e législature)` : ''}`], [/^Présence/, p && `${Math.round(p[1] / (p[1] + p[2] + p[3]) * 100)} %`, `de présence en commission${p && p[0] !== '17' ? ` (${p[0]}e législature)` : ''}`], [/^Amend/, f.amd?.[0] && nb(f.amd[0]), f.amd?.[2] ? `amendements, dont ${nb(f.amd[2])} écrits avec une organisation` : 'amendements déposés'], [/^Amend/, f.amo && nb(f.amo[2]), 'amendements écrits avec elle, selon des députés'],
    [/^Questions/, f.qst && nb(f.qst[0] + f.qst[1]), 'questions au gouvernement'], [/^Intérêts/, f.itv?.[1] && nb(f.itv[1]), f.itv?.[1] > 1 ? 'sociétés avec des parts déclarées' : 'société avec des parts déclarées'], [/^Voyages/, f.cad && nb(f.cad.length), f.cad?.length > 1 ? 'voyages ou cadeaux déclarés' : 'voyage ou cadeau déclaré'], [/^Réserve/, f.res && euros(som(f.res)), 'de réserve parlementaire distribués'],
    [/^Actions de lobbying/, f.nact && nb(f.nact), 'actions de lobbying déclarées'], [/^Marchés/, f.marches?.n && nb(f.marches.n), 'marchés publics'], [/^Subventions/, f.sub && euros(f.sub[0][1]), `de l’État en ${f.sub?.[0][0]}`], [/^Aides/, f.aidp && euros(f.aidp[0][1]), `d’aides publiques en ${f.aidp?.[0][0]}`], [/^Décisions de l/, f.arc && nb(f.arc.length), 'décisions du régulateur'], [/^Représentée/, nr('client') && f.t !== 'representant' && nb(nr('client')), 'cabinets ou organisations la représentent']]
    .map(([r, x, t]) => [rail.find(y => r.test(y[1]))?.[0], x, t]).filter(x => x[1] && x[0] != null).slice(0, 6);
  return L.length > 1 ? `<ul class="bref">${L.map(([i, x, t]) => `<li><a href="#sec${i}" data-sec="${i}"><b>${x}</b> ${t}</a></li>`).join('')}</ul>` : '';
}
function rendreRel(L, n) {
  const det = r => [r[0] === 'sanction' || r[0] === 'convention' ? (+r[7] ? euros(+r[7]) : '') : r[0] === 'groupe' && r[7] === 'Situation actuelle' ? '' : r[7]].filter(Boolean).join(', ');
  const LL = [...L].sort((a, b) => (a[6] ? 1 : 0) - (b[6] ? 1 : 0) || (b[5] || '').localeCompare(a[5] || '') || a[3].localeCompare(b[3], 'fr'));
  return `<ul class="liste">${LL.slice(0, n).map(r => ligne(r[2], NOMS[r[4]], r[3], det(r), r[0] === 'sanction' || r[0] === 'convention' || ['dossier', 'parrainage', 'commande', 'realise', 'voyage'].includes(r[0]) ? (r[5] || '').slice(0, 4) : r[0] === 'client' ? (r[7] ? 'terminé' : r[5] ? `depuis ${r[5].slice(0, 4)}` : '') : periode(r[5], r[6]))).join('')}</ul>${LL.length > n ? `<button class="lien" type="button" data-tout>Afficher la suite (${nb(LL.length - n)})</button>` : ''}`;
}
// Changements de groupe et de parti, mis bout à bout. Aucun jugement : des dates et des noms.
function positions(f) {
  if (f.t !== 'personne') return '';
  const L = (f.r || []).filter(r => !r[1] && (r[0] === 'groupe' || r[0] === 'rattachement') && r[5]).map(r => ({ d: r[5], fin: r[6], n: r[3], t: r[0] })).sort((a, b) => a.d.localeCompare(b.d)), O = [];
  for (const x of L) { const p = O.findLast(o => o.t === x.t); if (p && norm(p.n) === norm(x.n)) { p.fin = p.fin && x.fin ? (p.fin > x.fin ? p.fin : x.fin) : null; continue; } O.push({ ...x }); }
  if (O.length < 2) return '';
  return `<h2>Positions au fil du temps</h2><p class="note">Groupes et partis successifs. Un changement peut venir de l’élu, d’une fusion ou d’un changement de nom du groupe.</p><ol class="chrono">${O.map(o => `<li><b>${jour(o.d)}</b>${o.t === 'groupe' ? 'Groupe' : 'Rattachement au parti'} : ${esc(o.n)}${o.fin ? `, jusqu’au ${jour(o.fin)}` : ''}</li>`).join('')}</ol>`;
}
async function montrerVotes(b) {
  const id = b.dataset.votes, z = $('#zv'); z.innerHTML = '<p class="squelette">Chargement des scrutins…</p>';
  const { part } = await import('./donnees.js'), V = (await lire(`votes/${part(id)}.json`))[id], T = [], N = { p: 'Pour', c: 'Contre', a: 'Abstention' };
  for (const leg of Object.keys(V).sort((x, y) => y - x)) { const S = await lire(`votes/scrutins-${leg}.json`); for (let i = S.length - 1; i >= 0; i--) { const c = V[leg][i]; if (/[pca]/i.test(c)) T.push({ leg, s: S[i], c: c.toLowerCase(), diff: c !== c.toLowerCase(), m: null }); } }
  z.innerHTML = `<div class="filtres"><label>Sujet du vote<input class="texte" id="fv" autocomplete="off" placeholder="retraites, budget, nucléaire…"></label><label>Afficher<select id="fd"><option value="">Tous ses votes</option><option value="1">Différents de son groupe</option></select></label></div><p class="note" id="nv" role="status"></p><ul class="liste" id="lv"></ul><button class="lien" type="button" id="pv" hidden>Afficher la suite</button>`;
  let n = 20;
  const voir = () => {
    const m = norm($('#fv').value).split(' ').filter(Boolean), d = $('#fd').value, L = T.filter(t => (!d || t.diff) && (!m.length || m.every(x => (t.m ??= norm(t.s[2] + ' ' + (t.s[7] || ''))).includes(x))));
    $('#nv').textContent = `${plusieurs(L.length, 'vote', 'votes')} : ${['p', 'c', 'a'].map(c => `${nb(L.filter(t => t.c === c).length)} ${N[c].toLowerCase()}`).join(', ')}`; $('#pv').hidden = L.length <= n;
    $('#lv').innerHTML = L.slice(0, n).map(t => `<li class="act"><p><b>${N[t.c]}</b> : ${esc(t.s[2])}</p><p class="etiq">${jour(t.s[1])}. ${t.s[3] ? 'Adopté' : 'Rejeté'}, ${nb(t.s[4])} pour, ${nb(t.s[5])} contre.${t.diff ? ' <b>Différent de la majorité de son groupe.</b>' : ''} <a href="https://www.assemblee-nationale.fr/dyn/${t.leg}/scrutins/${t.s[0]}" rel="noopener">Scrutin officiel n° ${t.s[0]}</a></p></li>`).join('');
  };
  $('#fv').addEventListener('input', () => { n = 20; voir(); }); $('#fd').addEventListener('change', () => { n = 20; voir(); }); $('#pv').addEventListener('click', () => { n += 60; voir(); }); voir(); $('#fv').focus();
}
async function vueComptes(f) {
  const [R, D] = await lire('comptes-libelles.json'), C = f.comptes, d = C[0];
  const dettes = D.map((l, i) => [l, d[4][i]]).filter(x => x[1]);
  return `<h2>Comptes du parti</h2><p>En ${esc(d[0])} : ${euros(d[1])} de recettes, dont ${euros(d[3][0])} d’aide publique et ${euros(d[3][1])} de dons de particuliers.${dettes.length ? ` Emprunts et dettes financières : ${dettes.map(x => `${esc(x[0].toLowerCase())}, ${euros(x[1])}`).join(' ; ')}.` : ''}</p>
    <div class="cadre" tabindex="0" role="region" aria-label="Tableau"><table class="empile"><thead><tr><th>Exercice</th><th class="num">Recettes</th><th class="num">Dépenses</th>${R.map(x => `<th class="num">${esc(x)}</th>`).join('')}</tr></thead><tbody>${C.map(c => `<tr><td data-l="Exercice">${esc(c[0])}</td><td class="num" data-l="Recettes">${euros(c[1])}</td><td class="num" data-l="Dépenses">${euros(c[2])}</td>${c[3].map((v, i) => `<td class="num" data-l="${esc(R[i])}">${euros(v)}</td>`).join('')}</tr>`).join('')}</tbody></table></div><p class="src">Source : ${await releve(['partis'])}. Les partis déposent eux-mêmes ces comptes, certifiés par des commissaires aux comptes.</p>`;
}

/* ---------- sondages et propriétaires ---------- */
async function chaine(id, prof = 0, vus = new Set()) { // remonte les propriétaires, quatre niveaux au plus
  if (prof > 3 || vus.has(id)) return ''; vus.add(id);
  const f = await fiche(id), P = (f?.r || []).filter(r => r[0] === 'propriete' && r[1]); if (!P.length) return '';
  return `<ul>${(await Promise.all(P.map(async p => `<li><a href="#/fiche/${encodeURIComponent(p[2])}">${esc(p[3])}</a>${p[7] ? ` (${esc(p[7])})` : ''}${await chaine(p[2], prof + 1, vus)}</li>`))).join('')}</ul>`;
}
// différence avec le sondage précédent du même institut pour le même commanditaire
const ecart = ([avant, plus, moins, h0, h1], noms, titre) => `${titre ? '<h2>Changements depuis le sondage précédent</h2>' : ''}<p${titre ? '' : ' class="etiq"'}>${[plus.length ? `Noms ajoutés : ${plus.map(i => esc(noms[i])).join(', ')}` : '', moins.length ? `Noms retirés : ${moins.map(i => esc(noms[i])).join(', ')}` : '', h0 !== h1 ? `Hypothèses testées : ${h1} au lieu de ${h0}` : ''].filter(Boolean).join('. ') || 'Mêmes noms et même nombre d’hypothèses'}.${titre ? ` <a href="#/fiche/sondage-${avant}">Voir le sondage précédent</a>` : ''}</p>${titre ? '<p class="note">Même institut, même commanditaire. Un nom peut disparaître parce que la personne renonce ou parce qu’un autre candidat du même camp est testé. Les documents ne disent pas pourquoi : Nexus n’attribue pas d’intention.</p>' : ''}`;
async function vueSondage(f) {
  const k = tour, d = f.sd, Q = d.questions || [], V = Q.filter(q => q[2]), tous = [...new Set(V.flatMap(q => q[1]))], com = (f.r || []).filter(r => r[0] === 'commande'), inst = (f.r || []).find(r => r[0] === 'realise');
  const prop = (await Promise.all(com.map(async c => { const h = await chaine(c[2]); return h ? `<p>${esc(c[3])} appartient à :</p>${h}` : `<p>Propriétaire de ${esc(c[3])} non renseigné dans la source utilisée.</p>`; }))).join(''), src = await releve(['sondages']), srcM = com.length ? await releve(['medias']) : '', TS = await lire('sondages.json'), W = TS.lignes.find(l => 'sondage-' + l[0] === f.id)?.[10], vague = W ? ecart(W, TS.noms, true) : ''; if (k !== tour) return;
  poser(`${fermeture}<article class="fiche"><span class="onglet">Sondage</span><div class="feuille"><h1 tabindex="-1">${esc(d.objet || 'Sondage')}</h1><p class="chapo">${esc(f.s)}</p>
    <dl class="etat"><div><dt>Institut</dt><dd>${inst ? `<a href="#/fiche/${encodeURIComponent(inst[2])}">${esc(inst[3])}</a>` : 'Non reconnu dans le titre'}</dd></div><div><dt>Commandé par</dt><dd>${com.length ? com.map(c => `<a href="#/fiche/${encodeURIComponent(c[2])}">${esc(c[3])}</a>`).join(', ') : esc(d.commande || d.pour || 'Non indiqué dans le titre de la notice')}</dd></div><div><dt>Publié</dt><dd class="n">${f.date.length > 7 ? jour(f.date) : jour(f.date + '-01').replace(/^1er /, '')}</dd></div>${d.terrain ? `<div><dt>Terrain</dt><dd class="n">du ${esc(d.terrain)}</dd></div>` : ''}<div><dt>Échantillon</dt><dd class="n">${d.n ? nb(d.n) + ' personnes' : 'Non lu automatiquement'}</dd></div><div><dt>Sans opinion</dt><dd class="n">${Q.length ? (d.sans_avis ? 'La notice mentionne les personnes qui ne se prononcent pas' : 'Aucune mention trouvée dans la notice') : 'Notice pas encore lue'}</dd></div></dl>
    <p class="actions"><a class="bouton" href="${lien(f.liens[0][1])}" rel="noopener">Ouvrir la notice officielle</a><a class="bouton creux" href="#/?de=${f.id}">Voir le réseau</a></p>
    ${vague}
    ${prop ? `<h2>À qui appartient le commanditaire</h2>${prop}<p class="src">Source : ${srcM}</p>` : ''}
    ${V.length > 1 ? `<h2>Candidats testés selon l’hypothèse</h2><p class="note">Un candidat absent d’une hypothèse peut l’être parce qu’un autre du même camp est testé à sa place. L’absence n’indique pas l’intention de l’institut.</p>${V.map((q, i) => `<div class="act"><p><b>Hypothèse ${i + 1}</b> : ${q[1].map(esc).join(', ')}</p><p class="etiq">${(a => a.length ? 'Absents de cette hypothèse mais testés dans une autre : ' + a.map(esc).join(', ') : 'Tous les candidats testés dans ce sondage y figurent')(tous.filter(n => !q[1].includes(n)))}</p></div>`).join('')}` : ''}
    <h2>Questions relevées <span class="note">${Q.length || ''}</span></h2>${Q.length ? `<ol>${Q.map(q => `<li class="act"><p>${esc(q[0])}</p>${q[1].length ? `<p class="etiq">Noms proposés ou cités : ${q[1].map(esc).join(', ')}</p>` : ''}</li>`).join('')}</ol>` : `<p>${d.erreur ? 'La notice n’a pas pu être ouverte automatiquement.' : 'signes' in d ? 'Aucune question reconnue automatiquement : le document est sans doute une image.' : 'Cette notice sera lue automatiquement dans les prochains jours.'}</p>`}
    <p class="src">Source : <a href="${lien(f.liens[0][1])}" rel="noopener">notice n° ${esc(d.num)}</a>, ${src}. Texte extrait automatiquement : des questions peuvent manquer ou être mal découpées. La notice fait foi.</p></div></article>`);
  titre(d.objet || 'Sondage');
}
async function sondages(p) {
  poser('<h1 tabindex="-1">Sondages</h1><p class="squelette">Chargement…</p>');
  const k = tour, [{ noms, lignes, medias: NM = {} }, MP0] = await Promise.all([lire('sondages.json'), lire('mises-au-point.json').catch(() => [])]), src = await releve(['sondages']), srcMP = await releve(['mises_au_point']); if (k !== tour) return; const MP = MP0.filter(x => /mise au point|faux sondage|mise en garde|avertissement|rectif|allégation|interdi|publi[ée]e? par|diffusion/i.test(x[1])), qui = l => l[9]?.length ? l[9].map(c => NM[c] || l[4]) : l[4] ? [l[4]] : [];
  const th = p.get('th') ?? 'Présidentielle', i = p.get('i') || '', m = p.get('m') || '', n = Math.max(1, +p.get('p') || 1), PAR = 40, ths = [...new Set(lignes.map(l => l[2]))].sort(), ins = [...new Set(lignes.map(l => l[3]).filter(Boolean))].sort((a, b) => a.localeCompare(b, 'fr'));
  const v = p.get('v') || '', L = lignes.filter(l => (!th || l[2] === th) && (!i || l[3] === i) && (!m || norm(`${l[4] || ''} ${qui(l).join(' ')}`).includes(norm(m))) && (!v || l[10]?.[1].length || l[10]?.[2].length)), K = [...L.reduce((c, l) => { for (const x of qui(l)) c.set(x, (c.get(x) || 0) + 1); return c; }, new Map())].sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0], 'fr')), an = new Date(Date.now() - 365 * 864e5).toISOString().slice(0, 10);
  const R = L.filter(l => l[1] >= an && l[7].length && l[2] === 'Présidentielle'), C = noms.map((x, j) => [x, R.filter(l => l[7].some(h => h.includes(j))).length, R.flatMap(l => l[7]).filter(h => h.includes(j)).length]).filter(x => x[1]).sort((a, b) => b[1] - a[1] || b[2] - a[2]), H = R.reduce((s, l) => s + l[7].length, 0), lus = L.filter(l => l[6]).length;
  const url = o => '#/sondages?' + new URLSearchParams({ th, i, m, v, ...o });
  poser(`<h1 tabindex="-1">Sondages</h1><p class="intro">Tous les sondages électoraux déposés depuis 2016, avec leur commanditaire et leurs questions. Aucune moyenne ni prévision.</p>
    <form class="filtres" data-filtres><label>Scrutin<select name="th"><option value="">Tous</option>${ths.map(t => `<option${t === th ? ' selected' : ''}>${esc(t)}</option>`).join('')}</select></label><label>Institut<select name="i"><option value="">Tous</option>${ins.map(t => `<option${t === i ? ' selected' : ''}>${esc(t)}</option>`).join('')}</select></label><label>Commanditaire<input class="texte" name="m" value="${esc(m)}" autocomplete="off" placeholder="CNews, Le Monde…"></label><label>Afficher<select name="v"><option value="">Tous</option><option value="1"${v ? ' selected' : ''}>Liste de noms modifiée</option></select></label></form>
    ${K.length ? `<h2>Qui commande</h2><div class="cadre" tabindex="0" role="region" aria-label="Tableau"><table><thead><tr><th>Commanditaire</th><th class="num">Sondages</th></tr></thead><tbody>${K.slice(0, 12).map(([c, x]) => `<tr><td><a href="${url({ m: c, p: '' })}">${esc(c)}</a></td><td class="num">${nb(x)}</td></tr>`).join('')}</tbody></table></div><p class="note">Selon ces filtres. Chaque média est relié à son propriétaire sur la fiche du sondage.</p>` : ''}
    ${MP.length ? `<h2>Sondages corrigés ou contestés</h2><p>La commission des sondages publie une mise au point quand un sondage pose problème.</p><ul class="liste">${MP.slice(0, 8).map(x => `<li class="act"><p>${esc(x[1])}</p><p class="etiq">${x[0] ? jour(x[0]) + '. ' : ''}<a href="${lien(x[2])}" rel="noopener">Texte officiel</a></p></li>`).join('')}</ul>${MP.length > 8 ? `<details><summary><b>Voir les ${MP.length - 8} autres</b></summary><ul class="liste">${MP.slice(8).map(x => `<li class="act"><p>${esc(x[1])}</p><p class="etiq">${x[0] ? jour(x[0]) + '. ' : ''}<a href="${lien(x[2])}" rel="noopener">Texte officiel</a></p></li>`).join('')}</ul></details>` : ''}<p class="note">Les instituts corrigent aussi leurs résultats bruts pour représenter la population : c’est le redressement. Sa méthode figure dans la notice, les chiffres bruts n’y sont pas toujours.</p><p class="src">Source : ${srcMP}</p>` : ''}
    ${C.length ? `<h2>Qui est testé, qui est absent</h2><p>Sur ${plusieurs(R.length, 'sondage présidentiel lu', 'sondages présidentiels lus')} depuis un an avec ces filtres, soit ${plusieurs(H, 'hypothèse', 'hypothèses')} de vote.</p><div class="cadre" tabindex="0" role="region" aria-label="Tableau"><table><thead><tr><th>Personnalité</th><th class="num">Présente dans</th><th class="num">Part des sondages</th><th class="num">Part des hypothèses</th></tr></thead><tbody>${C.slice(0, 40).map(c => `<tr><td>${esc(c[0])}</td><td class="num">${c[1]} sur ${R.length}</td><td class="num">${Math.round(c[1] / R.length * 100)} %</td><td class="num">${Math.round(c[2] / H * 100)} %</td></tr>`).join('')}</tbody></table></div><p class="note">Une faible présence peut venir d’une candidature tardive, retirée ou jamais déclarée. Change d’institut ou de commanditaire pour comparer.</p>` : ''}
    <h2>${plusieurs(L.length, 'sondage', 'sondages')}</h2><p class="note" role="status">Questions déjà extraites pour ${nb(lus)}. ${L.length > PAR ? `Page ${n} sur ${Math.ceil(L.length / PAR)}` : ''}</p>
    <ul class="liste">${L.slice((n - 1) * PAR, n * PAR).map(l => `<li class="act"><p><a href="#/fiche/sondage-${l[0]}"><b>${esc(l[2])}, ${l[1].length > 7 ? jour(l[1]) : l[1].split('-').reverse().join('/')}</b></a></p><p>Commandé par : <b>${l[9]?.length ? l[9].map(c => `<a href="#/fiche/${encodeURIComponent(c)}">${esc(NM[c] || l[4])}</a>`).join(', ') : esc(l[4] || 'non indiqué dans la notice')}</b></p><p class="etiq">Réalisé par ${esc(l[3] || 'un institut non reconnu')}${l[5] ? ` auprès de ${nb(l[5])} personnes` : ''}. ${l[6] ? plusieurs(l[6], 'question lue', 'questions lues') : 'Notice pas encore lue'}${l[7].length ? `, ${plusieurs(l[7].length, 'hypothèse de vote', 'hypothèses de vote')}` : ''}.</p>${l[10] && (l[10][1].length || l[10][2].length) ? ecart(l[10], noms) : ''}</li>`).join('')}</ul>
    <nav class="actions" aria-label="Pages">${n > 1 ? `<a class="bouton creux" href="${url({ p: n - 1 })}">Page précédente</a>` : ''}${n * PAR < L.length ? `<a class="bouton creux" href="${url({ p: n + 1 })}">Page suivante</a>` : ''}</nav><p class="src">Source : ${src}</p>`);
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
  poser(`${fermeture}<article class="fiche"><span class="onglet">${esc(d.domaine)}</span><div class="feuille"><h1 tabindex="-1">${esc(d.titre)}</h1>
    <dl class="etat"><div><dt>Procédure</dt><dd>${symbole(d.procedure)}${esc(d.procedure)}</dd></div><div><dt>Preuve</dt><dd>${esc(d.preuve)}</dd></div><div><dt>Consulté</dt><dd class="n">${jour(d.verifie_le)}${(Date.now() - new Date(d.verifie_le)) / 864e5 > (/cours|appel|contest|nquête|examen|inconnue|renvoi/.test(d.procedure) ? 30 : 183) ? ' (à revérifier)' : ''}</dd></div></dl>
    ${d.resume.map(bloc).join('')}
    <div class="actions"><a class="bouton" href="#/?de=${f.id}">Voir le réseau</a><a class="bouton creux" href="dossiers/${esc(f.id.slice(8))}.html">Page à partager</a><a class="bouton creux" href="${SIGNAL}&title=${encodeURIComponent('Erreur : ' + d.titre)}" rel="noopener">Signaler une erreur</a></div>
    <h2>Chronologie</h2><ol class="chrono">${d.chronologie.map(c => `<li><b>${c.d.length > 4 && c.d.length < 10 ? jour(c.d + '-01').replace(/^1er /, '') : jour(c.d)}</b>${esc(c.t)}${ap(c.s)}</li>`).join('')}</ol>
    ${d.faits?.length ? `<h2>Ce que disent les documents</h2>${d.faits.map(bloc).join('')}` : ''}
    <h2>Acteurs et rôle exact</h2><div class="cadre" tabindex="0" role="region" aria-label="Tableau"><table class="empile"><thead><tr><th>Acteur</th><th>Rôle</th><th>Étape le concernant</th>${d.acteurs.some(a => a.montant) ? '<th class="num">Montant</th>' : ''}</tr></thead><tbody>${d.acteurs.map(a => `<tr><td data-l="Acteur"><a href="#/fiche/${encodeURIComponent(a.id)}">${esc(a.nom)}</a></td><td data-l="Rôle">${esc(a.role)}</td><td data-l="Étape">${esc(a.etape)}</td>${d.acteurs.some(x => x.montant) ? `<td class="num" data-l="Montant">${a.montant ? euros(a.montant) : '–'}</td>` : ''}</tr>`).join('')}</tbody></table></div>
    ${d.reponses?.length ? `<h2>Réponses des intéressés</h2>${d.reponses.map(r => `<p><b>${esc(r.de)}</b> : ${esc(r.t)}${ap(r.s)}</p>`).join('')}` : '<h2>Réponses des intéressés</h2><p>Aucune réponse relevée dans les documents consultés.</p>'}
    <h2>Limites</h2><ul>${d.limites.map(l => `<li>${esc(l)}</li>`).join('')}</ul>
    <h2>Sources</h2><ol class="sources">${d.sources.map(s => `<li id="s${s.n}" value="${s.n}"><a href="${lien(s.url)}" rel="noopener">${esc(s.titre)}</a>. ${esc(s.editeur)}${s.date ? `, ${jour(s.date)}` : ''}. ${s.primaire ? 'Source primaire' : 'Source secondaire'}${s.lecture ? `, ${esc(s.lecture)}` : ''}. Consultée le ${jour(s.consulte_le)}.</li>`).join('')}</ol>
    ${d.corrections?.length ? `<h2>Corrections</h2><ul>${d.corrections.map(c => `<li>${jour(c.d)} : ${esc(c.t)}</li>`).join('')}</ul>` : ''}</div></article>`);
  titre(d.titre);
}

/* ---------- chiffres ---------- */
async function votesParAn(S) {
  const V = Object.entries(S.lois_annee || {}).sort(), part = (a, b) => `${Math.round(a / b * 100)}\u00a0%`; if (!V.length) return '';
  return `<h2>Votes publics sur des textes entiers, à l’Assemblée</h2><p>Un texte peut être voté plusieurs fois. Beaucoup de lois sont votées à main levée et ne sont pas comptées ici. « Peu de votants » : moins de 100 députés sur 577. L’horaire des séances est connu depuis juin 2022.</p><div class="cadre" tabindex="0" role="region" aria-label="Tableau"><table><thead><tr><th>Année</th><th class="num">Votes</th><th class="num">Adoptés</th><th class="num">Peu de votants</th><th class="num">La nuit</th></tr></thead><tbody>${V.map(([a, v]) => `<tr><td>${a}</td><td class="num">${nb(v[0])}</td><td class="num">${part(v[1], v[0])}</td><td class="num">${part(v[2], v[0])}</td><td class="num">${a > '2022' ? part(v[3], v[0]) : 'Inconnu'}</td></tr>`).join('')}</tbody></table></div><p class="src">Source : ${await releve(['votes', 'agenda'])}. <a href="#/votes?cal=nuit">Votes de nuit</a></p>`;
}
async function chiffres() {
  poser('<h1 tabindex="-1">Chiffres</h1><p class="squelette">Chargement…</p>'); const k = tour;
  const S = (await lire('etat.json')).stats;
  const A = Object.entries(S.activites_annee).filter(([a]) => a >= '2017' && +a <= new Date().getFullYear()).sort(), C = Object.entries(S.sanctions_annee).sort();
  const maxC = C.reduce((a, b) => b[1][1] > a[1][1] ? b : a), maxA = A.reduce((a, b) => b[1] > a[1] ? b : a);
  const [sl, sc, se] = [await releve(['lobbying']), await releve(['concurrence']), await releve(['assemblee', 'senat', 'europe'])];
  if (k !== tour) return;
  poser(`<h1 tabindex="-1">Chiffres</h1><p class="intro">Calculés à chaque mise à jour à partir des registres. Une hausse peut venir d’une obligation nouvelle ou de meilleures déclarations, pas seulement d’une activité plus forte.</p>
    <h2>Actions de lobbying déclarées par année</h2><p>Le maximum est atteint en ${maxA[0]}, avec ${nb(maxA[1])} actions. L’année en cours est incomplète : les déclarations arrivent l’année suivante. Les exercices les plus anciens ne sont plus publiés par la Haute Autorité.</p>${barres(A)}<p class="src">Source : ${sl}</p>
    <h2>Domaines les plus visés</h2><div class="cadre" tabindex="0" role="region" aria-label="Tableau"><table><thead><tr><th>Domaine</th><th class="num">Actions</th></tr></thead><tbody>${S.domaines.slice(0, 15).map(([d, n]) => `<tr><td>${esc(d)}</td><td class="num">${nb(n)}</td></tr>`).join('')}</tbody></table></div>
    <p class="src">Source : ${sl}</p><h2>Publics contactés</h2><div class="cadre" tabindex="0" role="region" aria-label="Tableau"><table><thead><tr><th>Catégorie</th><th class="num">Actions</th></tr></thead><tbody>${S.publics.slice(0, 8).map(([d, n]) => `<tr><td>${esc(d)}</td><td class="num">${nb(n)}</td></tr>`).join('')}</tbody></table></div>
    <p class="src">Source : ${sl}</p><h2>Dépenses de lobbying les plus élevées</h2><p class="note">Dernier exercice déclaré. Le registre publie des fourchettes, pas des montants exacts. Les exercices sans aucune action déclarée sont écartés, car ils contiennent des erreurs de saisie. À fourchette égale, l’ordre suit le nombre d’actions.</p><div class="cadre" tabindex="0" role="region" aria-label="Tableau"><table class="empile"><thead><tr><th>Organisation</th><th>Fourchette</th><th class="num">Exercice</th></tr></thead><tbody>${S.depenses.slice(0, 40).map(d => `<tr><td data-l="Organisation"><a href="#/fiche/${encodeURIComponent(d[0])}">${esc(d[1])}</a></td><td data-l="Fourchette">${esc(d[2])}</td><td class="num" data-l="Exercice">${d[4]}</td></tr>`).join('')}</tbody></table></div>
    <p class="src">Source : ${sl}</p><h2>Sanctions de l’Autorité de la concurrence</h2><p>L’année ${maxC[0]} totalise ${euros(maxC[1][1])}, avant recours éventuels.</p>${barres(C.map(([a, v]) => [a, v[1]]), euros)}
    <div class="cadre" tabindex="0" role="region" aria-label="Tableau"><table><thead><tr><th>Année</th><th class="num">Décisions</th><th class="num">Montant</th></tr></thead><tbody>${C.map(([a, v]) => `<tr><td>${a}</td><td class="num">${v[0]}</td><td class="num">${euros(v[1])}</td></tr>`).join('')}</tbody></table></div>
    <p class="src">Source : ${sc}</p>${await votesParAn(S)}<h2>Élus en fonction par groupe</h2><div class="cadre" tabindex="0" role="region" aria-label="Tableau"><table><thead><tr><th>Groupe</th><th class="num">Élus</th></tr></thead><tbody>${Object.entries(S.elus).sort((a, b) => b[1] - a[1]).map(([g, n]) => `<tr><td><a href="#/acteurs?t=personne&a=1&g=${encodeURIComponent(g)}">${esc(g)}</a></td><td class="num">${n}</td></tr>`).join('')}</tbody></table></div><p class="src">Source : ${se}</p>`);
  const ind = await (await import('./public.js')).indicateurs(outils); if (k === tour && ind) page.insertAdjacentHTML('beforeend', ind);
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
    z.innerHTML = `<div class="cadre" tabindex="0" role="region" aria-label="Tableau"><table class="empile"><caption>Dernière construction : ${jour(E.construit)} à ${E.construit.slice(11, 16)} UTC</caption><thead><tr><th>Source</th><th>Relevé</th><th>État</th><th>Licence</th></tr></thead><tbody>${E.sources.map(s => `<tr><td data-l="Source"><a href="${lien(s.url)}" rel="noopener">${esc(s.titre)}</a><br><span class="note">${esc(s.editeur)}</span></td><td data-l="Relevé">${s.releve ? jour(s.releve) : 'jamais'}</td><td data-l="État">${s.etat === 'ok' ? 'À jour' : 'En panne, dernière version valide affichée'}</td><td data-l="Licence">${esc(s.licence)}</td></tr>`).join('')}</tbody></table></div>${E.sources.flatMap(s => s.notes || []).filter(n => !/^Détail manquant/.test(n)).map(n => `<p class="note">${esc(n)}</p>`).join('')}`;
  }
}

/* ---------- navigation ---------- */
let arret = new AbortController();
const titre = t => { document.title = t ? `${t} | Nexus` : 'Nexus'; };
const outils = { page, poser, lire, titre, releve: c => releve(c), actuel: () => { const k = tour; return () => k === tour; }, plusieurs };
const ROUTES = {
  '': ['reseau', '', (_, p) => accueil(p)], recherche: ['chercher', 'Recherche', (_, p) => recherche(p)], acteurs: ['acteurs', 'Acteurs', (_, p) => acteurs(p)], dossiers: ['dossiers', 'Dossiers', (_, p) => listeDossiers(p)],
  fiche: ['', '', vueFiche], reseau: ['chemins', 'Chemins et tableau', async (_, p) => (await import('./reseau.js')).vue(page, p, { champ, titre, signal: arret.signal, actuel: (k => () => k === tour)(tour) })],
  chiffres: ['chiffres', 'Chiffres', chiffres], sondages: ['sondages', 'Sondages', (_, p) => sondages(p)], medias: ['medias', 'Médias et milliardaires', async (_, p) => (await import('./medias.js')).page(outils, p)], etranger: ['etranger', 'Voyages et cadeaux des élus', async (_, p) => (await import('./argent.js')).etranger(outils, p)], '49-3': ['art49', 'Article 49.3', async (_, p) => (await import('./argent.js')).art49(outils, p)], ...Object.fromEntries([['interets', 'Intérêts déclarés'], ['reserve', 'Réserve parlementaire'], ['questions', 'Questions identiques'], ['locaux', 'Élus locaux']].map(([k, t]) => [k, [k, t, async (_, p) => (await import('./elus.js'))[k](outils, p)]])), ...Object.fromEntries([['amendements', 'Origine des amendements'], ['identiques', 'Amendements identiques'], ['constitution', 'Conseil constitutionnel'], ['aides-presse', 'Aides à la presse', 'aidesPresse'], ['subventions', 'Subventions aux associations'], ['conseil', 'Cabinets de conseil'], ['exception', 'Sans vote ordinaire']].map(([k, t, f]) => [k, [k, t, async (_, p) => (await import('./textes.js'))[f || k](outils, p)]])), ...Object.fromEntries([['legislatives', 'Résultats des législatives'], ['petitions', 'Pétitions'], ['deports', 'Déports'], ['bruxelles', 'Lobbying à Bruxelles'], ['ademe', 'Aides écologiques']].map(([k, t]) => [k, [k, t, async (_, p) => (await import('./registres.js'))[k](outils, p)]])), fuites: ['fuites', 'Enquêtes et fuites', async (_, p) => (await import('./argent.js')).fuites(outils, p)], votes: ['votes', 'Votes des lois', async (_, p) => (await import('./votes.js')).liste(outils, p)], autorites: ['dossiers', 'Décisions des autorités', async (_, p) => (await import('./public.js')).autorites(outils, p)], dates: ['dates', 'Dates', async (_, p) => (await import('./vues.js')).dates(outils, p)], carte: ['carte', 'Carte', async (_, p) => (await import('./vues.js')).carte(outils, p)], synthese: ['synthese', 'Synthèse', async () => (await import('./vues.js')).synthese(outils)], presidentielle: ['presidentielle', 'Présidentielle 2027', async (_, p) => (await import('./public.js')).presidentielle(outils, p)], force: ['force', 'Violences policières et usage de la force', async (_, p) => (await import('./public.js')).force(outils, p)], verifications: ['verifications', 'Affirmations vérifiées', async (_, p) => (await import('./public.js')).verifications(outils, p)], programmes: ['programmes', 'Programmes et votes', async (_, p) => (await import('./programmes.js')).programmes(outils, p)], ...Object.fromEntries([['accords', 'Qui vote comme qui ?'], ['duel', 'Comparer deux députés']].map(([k, t]) => [k, [k, t, async (_, p) => (await import('./accords.js'))[k](outils, p)]])), ...Object.fromEntries([['commune', 'Ma commune'], ['argent-europeen', 'Argent européen', 'argentEuropeen'], ['operateurs', 'Agences et opérateurs de l’État'], ['rapports', 'Rapports de la Cour des comptes'], ['emissions', 'Émissions déclarées']].map(([k, t, f]) => [k, [k, t, async (_, p) => (await import('./budget.js'))[f || k](outils, p)]])), entreprises: ['entreprises', 'Comptes et lobbying', async (_, p) => (await import('./entreprises.js')).entreprises(outils, p)], laboratoires: ['laboratoires', 'Argent des laboratoires', async (_, p) => (await import('./entreprises.js')).laboratoires(outils, p)], rappels: ['rappels', 'Rappels de produits', async (_, p) => (await import('./entreprises.js')).rappels(outils, p)], refus: ['refus', 'Documents refusés', async (_, p) => (await import('./etat.js')).refus(outils, p)], enquetes: ['enquetes', 'Commissions d’enquête', async (_, p) => (await import('./etat.js')).enquetes(outils, p)], elections: ['elections', 'Présidentielles depuis 1965', async (_, p) => (await import('./etat.js')).elections(outils, p)], referendums: ['referendums', 'Référendums', async (_, p) => (await import('./referendums.js')).page(outils, p)], libertes: ['libertes', 'Surveillance et libertés', async (_, p) => (await import('./programmes.js')).libertes(outils, p)], vote: ['votes', 'Vote', async (id, p) => (await import('./votes.js')).scrutin(outils, id, p)], methode: ['methode', 'Méthode', () => fixe('methode', 'Méthode')], mentions: ['methode', 'Mentions légales', () => fixe('mentions', 'Mentions légales')], corrections: ['methode', 'Corrections', () => fixe('corrections', 'Corrections')]
};
async function aller(premier) {
  if (/^#s(ec)?\d+$/.test(location.hash)) return;
  const ici = location.hash; tour++; arret.abort(); arret = new AbortController(); $('#res').hidden = true;
  const [chemin, req] = location.hash.replace(/^#\/?/, '').split('?'), [nom, ...reste] = chemin.split('/'), r = ROUTES[nom] || ROUTES[''], id = decodeURIComponent(reste.join('/')); if (r === ROUTES.fiche && document.body.classList.contains('immersif')) { document.body.classList.add('feuillet'); MODES[mode].vue?.recadrer?.(); } else if (r !== ROUTES['']) immersif(false);
  titre(r[1]);
  const actif = nom === 'fiche' ? (id.startsWith('dossier-') ? 'dossiers' : 'acteurs') : r[0];
  $$('[data-nav]').forEach(a => a.dataset.nav === actif ? a.setAttribute('aria-current', 'page') : a.removeAttribute('aria-current'));
  // le bouton du menu porte le nom de la rubrique ouverte
  const h = location.hash.split('&')[0], choix = $$('#volet li a'), lm = nom === 'fiche' ? null : choix.find(a => a.getAttribute('href') === h) || choix.find(a => a.getAttribute('href') === h.split('?')[0]) || choix.find(a => a.dataset.nav && a.dataset.nav === r[0] && r[0]) || (nom === 'synthese' ? { textContent: 'Synthèse', dataset: {} } : null);
  const ou = nom === 'fiche' ? (id.startsWith('dossier-') ? 'Affaire' : 'Fiche') : nom === 'vote' ? 'Vote' : nom === 'recherche' ? 'Recherche' : lm ? lm.dataset.court || lm.textContent : r[1] || 'Réseau'; $('#ici').textContent = ou; if (lm?.closest) { const d = lm.closest('details'); $$('#volet details').forEach(x => { x.open = x === d; }); } $('#menu').setAttribute('aria-label', `${ou}, ouvrir le menu`);
  const k = tour;
  try { await r[2](id, new URLSearchParams(req || '')); }
  catch (e) {
    console.error(e); if (k !== tour) return;
    poser(`<h1 tabindex="-1">Données indisponibles</h1><p>${navigator.onLine === false ? 'Tu es hors ligne et cette page n’a jamais été ouverte sur cet appareil.' : 'Le chargement a échoué. Le site est peut-être en cours de mise à jour.'}</p><p class="actions"><button class="bouton" type="button" data-reessayer>Réessayer</button></p>`);
  }
  if (k === tour) page.dataset.pret = ici;
  if (!premier && k === tour) { scrollTo(0, 0); page.scrollTop = 0; const nu = document.body.classList.contains('immersif') && !document.body.classList.contains('feuillet'); ($('h1', nu ? MODES[mode].boite : page) || page).focus({ preventScroll: true }); }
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
  const sec = e.target.closest('[data-sec]'); if (sec) { e.preventDefault(); const c = document.getElementById('sec' + sec.dataset.sec), h = $('h2', c); c.scrollIntoView({ block: 'start' }); if (h) { h.tabIndex = -1; h.focus({ preventScroll: true }); } }
  if (e.target.closest('[data-fermer]')) location.hash = retour;
  if (e.target.closest('#allure')) { mode = mode === 'eventail' ? 'branches' : 'eventail'; try { localStorage.setItem('allure', mode); } catch { } aller(); }
  if (e.target.closest('.evite')) { e.preventDefault(); page.focus(); }
  if (e.target.closest('[data-reessayer]')) location.reload();
  const a = e.target.closest('[data-act]'); if (a) montrerActions(a);
  const v = e.target.closest('[data-votes]'); if (v) montrerVotes(v);
  if (e.target.id === 'theme') { const r = document.documentElement, n = r.dataset.theme === 'clair' ? 'sombre' : 'clair'; r.dataset.theme = n; try { localStorage.setItem('apparence', n); } catch { } nomTheme(); }
});
const nomTheme = () => { $('#theme').textContent = document.documentElement.dataset.theme === 'clair' ? 'Passer au thème sombre' : 'Passer au thème clair'; };
document.addEventListener('keydown', e => { if (e.key === 'Escape' && document.body.classList.contains('feuillet') && !e.target.closest('.haut,.volet')) location.hash = retour; });
nomTheme(); aller(true);

/* ---------- hors ligne et mises à jour ---------- */
const alerte = $('#alerte'), dire = h => { alerte.innerHTML = h; alerte.hidden = !h; };
addEventListener('offline', () => dire('Hors ligne. Les pages déjà ouvertes restent lisibles, sans garantie d’être à jour.'));
addEventListener('online', () => dire(''));
if (navigator.onLine === false) dispatchEvent(new Event('offline'));
if ('serviceWorker' in navigator && location.protocol === 'https:') navigator.serviceWorker.register('sw.js').catch(() => { });
