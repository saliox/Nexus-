// Votes à l'Assemblée : liste des textes, puis un scrutin en détail, groupe par groupe et député par député.
import { esc, lien, nb, jour } from './outils.js';
import { norm } from './donnees.js';
const N = { p: 'Pour', c: 'Contre', a: 'Abstention', n: 'Non-votant', '.': 'Aucune position majoritaire' }, $ = s => document.querySelector(s);
const officiel = (leg, num) => `https://www.assemblee-nationale.fr/dyn/${leg}/scrutins/${num}`;
const part = (p, c, a) => { const t = p + c + a || 1; return `<div class="part" aria-hidden="true"><i class="p" style-w="${p / t * 100}"></i><i class="c" style-w="${c / t * 100}"></i><i class="a" style-w="${a / t * 100}"></i></div>`; };
const largeurs = () => { for (const i of document.querySelectorAll('[style-w]')) i.style.width = i.getAttribute('style-w') + '%'; }; // la politique de sécurité interdit les styles écrits dans le HTML

// thèmes : mots cherchés dans le titre officiel du texte, les mêmes pour tous
export const THEMES = { 'Agriculture et alimentation': 'agricol|agricultur|alimenta|eleveur|pesticid', 'Budget et impôts': 'finances|budget|fiscal|impot|taxe|comptes', 'École et recherche': 'ecole|educati|enseign|universit|recherche|etudiant', 'Égalité et familles': 'femmes|hommes|famil|enfan|parent|violences|discriminat|handicap', 'Énergie et climat': 'energ|climat|nucleaire|ecolog|environnement|electri|eau\\b', 'Immigration et asile': 'immigr|asile|etranger|nationalite|frontier|sejour', 'Institutions et élections': 'electora|constitution|elus|scrutin|communes|collectivites|referendum', 'Justice et police': 'securite interieure|police|gendarm|justice|penal|terroris|delinquan|narcotrafic|prison|detention|securite globale', 'Logement': 'logement|locat|habitat|immobili', 'Médias et numérique': 'numerique|audiovisuel|presse|medias|reseaux sociaux|internet|information', 'Retraites': 'retraite', 'Santé et fin de vie': 'sante|hopita|medec|soin|malad|securite sociale|fin de vie|aide a mourir', 'Surveillance et libertés': 'videosurveillance|videoprotection|algorithm|renseignement|biometri|reconnaissance facial|surveillance|donnees personnelles|jeux olympiques|etat d urgence|messagerie|cyber|securite globale|narcotrafic|haineux', 'Travail et pouvoir d’achat': 'travail|pouvoir d achat|salair|chomage|emploi|apprentissage|vie chere' };
const duTheme = th => { const r = THEMES[th] && new RegExp(THEMES[th]); return r ? t => r.test(t) : () => true; }, choixTheme = v => `<label>Thème<select name="th"><option value="">Tous</option>${Object.keys(THEMES).map(x => `<option${x === v ? ' selected' : ''}>${x}</option>`).join('')}</select></label>`;

/* ---------- votes d'une personne, d'un groupe ou d'un parti, loi par loi, dans les trois chambres ---------- */
const ETAT = { p: 'Pour', c: 'Contre', a: 'Abstention', n: 'N’a pas pris part', x: 'Aucune majorité' };
const decompte = n => `${n[0]} pour, ${n[1]} contre, ${n[2]} ${n[2] > 1 ? 'abstentions' : 'abstention'}`, majorite = n => n[0] > n[1] && n[0] > n[2] ? 'p' : n[1] > n[0] && n[1] > n[2] ? 'c' : n[2] > n[0] && n[2] > n[1] ? 'a' : 'x';
const CHAMBRES = {
  async an(o, f) {
    const L0 = await o.lire('votes/lois.json'), T = [], fait = (l, v, c, plus) => T.push({ titre: l[1], date: v[1], ok: v[2], c, href: `#/vote/${l[0]}-${v[0]}`, off: officiel(l[0], v[0]), nuit: v[7] & 1, veille: v[7] & 2, ...plus });
    if (f.votes) {
      const { part } = await import('./donnees.js'), V = (await o.lire(`votes/${part(f.id)}.json`))[f.id], siege = d => (f.mandats || []).some(m => /^Député/.test(m[0]) && m[2] <= d && (!m[3] || m[3] >= d));
      for (const l of L0) { const v = l[4].at(-1); if (!v || !V[l[0]]) continue; const c = V[l[0]][v[6]] || '.'; if (c === '.' && !siege(v[1])) continue; fait(l, v, /[pca]/i.test(c) ? c.toLowerCase() : 'n', { d: /[PCA]/.test(c) }); }
    } else { const G = await o.lire('votes/groupes.json'); for (const [g, nom] of f.gpv) for (const [i, c, ...n] of G.groupes[g] || []) fait(L0[i], L0[i][4].at(-1), n[0] + n[1] + n[2] ? majorite(n) : 'n', { g: f.gpv.length > 1 ? nom : '', n }); }
    return T;
  },
  async ue(o, f) {
    const E = await o.lire('votes/europe.json'), T = [], fait = (v, c, plus) => T.push({ titre: v[2], en: v[9], date: v[1], ok: v[4], c, off: `https://howtheyvote.eu/votes/${v[0]}`, ...plus });
    if (f.veu) { const r = await o.lire(`votes/europe/${f.id}.json`); E.votes.forEach((v, i) => { const c = r[i]; if (c && c !== '.') fait(v, c); }); }
    else for (const P of await Promise.all(f.gpe.map(g => o.lire(`votes/europe/partis/${g}.json`).catch(() => ({}))))) for (const [i, n] of Object.entries(P)) fait(E.votes[i], majorite(n), { n });
    return T;
  },
  async senat(o, f) {
    const E = await o.lire('votes/senat.json'), T = [], fait = (v, c, plus) => T.push({ titre: v[2], date: v[1], ok: v[3], c, off: v[4], ...plus });
    if (f.vse) { const r = await o.lire(`votes/senat/${f.id.toLowerCase()}.json`); E.votes.forEach((v, i) => { const c = r[i]; if (c && c !== '.') fait(v, c); }); }
    else for (const [i, n] of Object.entries(E.groupes[f.id] || {})) fait(E.votes[i], majorite(n), { n });
    return T;
  }
};
export async function parActeur(o, f, z) {
  const encore = o.actuel(), ou = z.dataset.chambre, T = await CHAMBRES[ou](o, f), elu = ou === 'an' ? !!f.votes : ou === 'ue' ? !!f.veu : !!f.vse;
  if (!encore() || !z.isConnected) return;
  T.sort((a, b) => b.date.localeCompare(a.date)); const et = elu ? ['p', 'c', 'a', 'n'] : ['p', 'c', 'a', 'x', ...ou === 'an' ? ['n'] : []], mot = ou === 'ue' ? ['texte', 'textes'] : ['loi', 'lois'];
  if (!T.length) { z.innerHTML = '<p>Aucun vote public sur un texte entier dans la période couverte.</p>'; return; }
  for (const x of T) x.m = norm(x.titre); const parTheme = Object.keys(THEMES).map(th => { const r = duTheme(th), L = T.filter(x => r(x.m)); return [th, L.length, ...et.map(c => L.filter(x => x.c === c).length)]; }).filter(x => x[1]);
  z.innerHTML = `<details class="themes"><summary><b>Résumé par thème</b></summary><div><ul class="liste">${parTheme.map(([th, , ...n]) => `<li><button type="button" class="lien" data-th="${esc(th)}">${esc(th)}</button>${part(n[0], n[1], n[2])}<p class="etiq">${et.map((c, i) => n[i] || i < 2 ? `${nb(n[i])} ${c === 'a' && n[i] > 1 ? 'abstentions' : ETAT[c].toLowerCase()}` : '').filter(Boolean).join(', ')}</p></li>`).join('')}</ul><p class="note">Compare avec ce que l’élu ou le parti déclare. Voter contre un texte ne veut pas dire être contre le sujet : le texte peut contenir d’autres mesures. Un texte peut compter dans deux thèmes.</p></div></details><form class="filtres">${choixTheme('')}<label>Position<select name="c"><option value="">Toutes</option>${et.map(c => `<option value="${c}">${ETAT[c]}</option>`).join('')}${elu && ou === 'an' ? '<option value="d">Différente de son groupe</option>' : ''}</select></label><label>Mot du titre<input class="texte" name="q" autocomplete="off" placeholder="retraites, budget…"></label></form><p class="note" role="status"></p><ul class="liste votes"></ul><p class="actions"><button class="bouton creux" type="button" hidden>Afficher la suite</button></p>`;
  largeurs(); const F = z.querySelector('form'), U = z.querySelector('ul.votes'), S = z.querySelector('[role=status]'), B = z.querySelector('button'); let n = 12;
  const voir = () => { const D = new FormData(F), m = norm(D.get('q')).split(' ').filter(Boolean), th = duTheme(D.get('th')), c = D.get('c'), L = T.filter(t => (t.m ??= norm(t.titre), th(t.m) && m.every(w => t.m.includes(w)) && (!c || (c === 'd' ? t.d : t.c === c))));
    S.textContent = `${o.plusieurs(L.length, ...mot)} : ${et.map(e => [L.filter(t => t.c === e).length, e]).filter(([k, e]) => k || 'pc'.includes(e)).map(([k, e]) => `${nb(k)} ${{ a: k > 1 ? 'abstentions' : 'abstention', x: 'sans majorité', n: 'sans vote' }[e] || ETAT[e].toLowerCase()}`).join(', ')}`; B.hidden = L.length <= n;
    U.innerHTML = L.slice(0, n).map(t => `<li class="act v-${t.c}"><p class="gp">${t.href ? `<a href="${t.href}">${esc(t.titre)}</a>` : `<span${t.en ? ' lang="en"' : ''}>${esc(t.titre)}</span>`}<b>${ETAT[t.c]}</b></p><p class="etiq">${jour(t.date)}. ${t.ok ? 'Adopté' : 'Rejeté'}${t.nuit ? '. Séance de nuit' : ''}${t.veille ? '. Derniers jours avant une interruption' : ''}${t.n ? `. Dans le groupe : ${decompte(t.n)}` : ''}${t.g ? `. ${esc(t.g)}` : ''}${t.d ? '. <b>Différent de la majorité de son groupe</b>' : ''}. <a href="${lien(t.off)}" rel="noopener">${ou === 'ue' ? 'Détail du vote' : 'Scrutin officiel'}</a></p></li>`).join(''); };
  z.querySelector('.themes').addEventListener('click', e => { const b = e.target.closest('[data-th]'); if (b) { F.elements.th.value = b.dataset.th; n = 12; voir(); F.scrollIntoView({ block: 'center' }); } }); F.addEventListener('input', () => { n = 12; voir(); }); F.addEventListener('submit', e => e.preventDefault()); B.addEventListener('click', () => { n += 40; voir(); }); voir();
}

// moments où un vote passe plus facilement inaperçu : critères mesurés, les mêmes pour tous les textes
const CAL = {
  nuit: ['Séance de nuit', v => v && v[7] & 1, 'Séances ouvertes à 21 h ou plus tard, depuis juin 2022. L’Assemblée publie l’heure d’ouverture de la séance, pas celle du vote. Siéger la nuit est courant et légal.'],
  veille: ['Derniers jours avant une interruption', v => v && v[7] & 2, 'Dernier ou avant-dernier jour de séance avant au moins dix jours sans séance, depuis juin 2022. Beaucoup de textes y sont votés pour finir la session : cela ne prouve pas une volonté de les cacher.'],
  peu: ['Moins de 100 votants', v => v && v[3] + v[4] + v[5] < 100, 'Moins de 100 suffrages sur 577 députés. Un vote peu suivi est valable. Beaucoup de textes consensuels sont votés ainsi.']
};
export async function liste(o, p) {
  o.poser('<h1 tabindex="-1">Votes des lois</h1><p class="squelette">Chargement…</p>');
  const encore = o.actuel(), [L0, PG] = await Promise.all([o.lire('votes/lois.json'), o.lire('votes/groupes.json').catch(() => ({ groupes: {}, noms: {} }))]), src = await o.releve(['votes', 'agenda']); if (!encore()) return;
  const cal = p.get('cal') || '', pos = new Map(); for (const [g, V] of Object.entries(PG.groupes)) for (const [i, c, ...n] of V) if (n[0] + n[1] + n[2]) (pos.get(i) || pos.set(i, { p: [], c: [], a: [], x: [] }).get(i))[majorite(n)].push([PG.noms[g].replace(/^Groupe /, ''), n]);
  const th = p.get('th') || '', leg = p.get('l') || '', q = p.get('q') || '', f = p.get('f') ?? '1', texte = p.get('t'), n = Math.max(1, +p.get('p') || 1), PAR = 30, legs = [...new Set(L0.map(l => l[0]))].sort((a, b) => b - a);
  if (texte) return unTexte(o, encore, L0[+texte], src);
  const m = norm(q).split(' ').filter(Boolean), L = L0.map((l, i) => [i, l]).filter(([, l]) => (!leg || l[0] === +leg) && (f !== '1' || l[4].length) && duTheme(th)(norm(l[1])) && (!cal || CAL[cal][1](l[4].at(-1))) && (!m.length || (x => m.every(w => x.includes(w)))(norm(l[1])))), url = x => '#/votes?' + new URLSearchParams({ l: leg, q, f, th, cal, ...x });
  o.poser(`<h1 tabindex="-1">Votes des lois</h1><p class="intro">Quel groupe et quel député a voté pour, contre ou s’est abstenu. Tous les scrutins publics de l’Assemblée nationale depuis 2012.</p><p><a href="#/libertes">Les lois sur la surveillance et les libertés, expliquées</a></p>
    <form class="filtres" data-filtres><label>Sujet ou nom du texte<input class="texte" name="q" value="${esc(q)}" autocomplete="off" placeholder="retraites, immigration, budget…"></label>${choixTheme(th)}<label>Législature<select name="l"><option value="">Toutes</option>${legs.map(x => `<option value="${x}"${String(x) === leg ? ' selected' : ''}>${x}e</option>`).join('')}</select></label><label>Afficher<select name="f"><option value="1"${f === '1' ? ' selected' : ''}>Votes sur l’ensemble du texte</option><option value=""${f === '1' ? '' : ' selected'}>Tous les textes, amendements compris</option></select></label><label>Moment du vote<select name="cal"><option value="">Tous</option>${Object.entries(CAL).map(([k, v]) => `<option value="${k}"${k === cal ? ' selected' : ''}>${v[0]}</option>`).join('')}</select></label></form>${cal ? `<p class="avert">${CAL[cal][2]}</p>` : ''}
    <p class="note" role="status">${o.plusieurs(L.length, 'texte', 'textes')}${L.length > PAR ? `, page ${n} sur ${Math.ceil(L.length / PAR)}` : ''}</p>
    <ul class="liste">${L.slice((n - 1) * PAR, n * PAR).map(([i, l]) => { const v = l[4][l[4].length - 1]; return `<li class="act"><p><a href="${v ? `#/vote/${l[0]}-${v[0]}` : `#/votes?t=${i}`}"><b>${esc(l[1])}</b></a></p>${v ? `${part(v[3], v[4], v[5])}<p class="etiq">${v[2] ? 'Adopté' : 'Rejeté'} le ${jour(v[1])} : ${nb(v[3])} pour, ${nb(v[4])} contre, ${nb(v[5])} ${v[5] > 1 ? 'abstentions' : 'abstention'}.${v[7] & 1 ? ' Séance de nuit.' : ''}${v[7] & 2 ? ' Derniers jours avant une interruption.' : ''}</p>${pos.has(i) ? `<details class="qui"><summary>Qui a voté quoi</summary><dl>${[['p', 'Pour'], ['c', 'Contre'], ['a', 'Abstention'], ['x', 'Partagé']].map(([c, n]) => pos.get(i)[c].length ? `<div class="v-${c}"><dt>${n}</dt><dd>${pos.get(i)[c].map(g => `${esc(g[0])} (${[[g[1][0], 'pour'], [g[1][1], 'contre'], [g[1][2], 'abst.']].filter(x => x[0]).map(x => x.join('\u00a0')).join(', ')})`).join(' ; ')}</dd></div>` : '').join('')}</dl><p class="note">Classés selon la position la plus votée dans chaque groupe.</p></details>` : ''}` : `<p class="etiq">Dernier scrutin le ${jour(l[3])}</p>`}<p class="etiq"><a href="#/votes?t=${i}">${o.plusieurs(l[2], 'scrutin public', 'scrutins publics')} sur ce texte</a></p></li>`; }).join('')}</ul>
    <nav class="actions" aria-label="Pages">${n > 1 ? `<a class="bouton creux" href="${url({ p: n - 1 })}">Page précédente</a>` : ''}${n * PAR < L.length ? `<a class="bouton creux" href="${url({ p: n + 1 })}">Page suivante</a>` : ''}</nav>
    <p class="src">Source : ${src}. Beaucoup de lois sont votées à main levée : sans scrutin public, l’Assemblée ne publie pas le vote de chacun.</p>`); largeurs();
}

async function unTexte(o, encore, l, src) {
  if (!l) return o.poser('<h1 tabindex="-1">Texte introuvable</h1><p><a href="#/votes">Revenir à la liste des votes</a></p>');
  const S = await o.lire(`votes/scrutins-${l[0]}.json`); if (!encore()) return; const cle = norm(l[1]).slice(0, 150), T = S.filter(s => norm(s[2]).includes(cle)).reverse();
  o.poser(`<h1 tabindex="-1">${esc(l[1])}</h1><p class="intro">${l[0]}e législature, ${o.plusieurs(T.length, 'scrutin public', 'scrutins publics')}.</p><form class="filtres"><label>Filtrer les scrutins<input class="texte" id="ft" autocomplete="off" placeholder="amendement, article 3, nom d’un député…"></label></form><p class="note" id="nt" role="status"></p><ul class="liste" id="lt"></ul><button class="lien" type="button" id="pt" hidden>Afficher la suite</button><p class="src">Source : ${src}</p>`); o.titre(l[1].slice(0, 70));
  let n = 30; const voir = () => { const m = norm($('#ft').value).split(' ').filter(Boolean), L = T.filter(s => !m.length || (x => m.every(w => x.includes(w)))(norm(s[2]))); $('#nt').textContent = o.plusieurs(L.length, 'scrutin', 'scrutins'); $('#pt').hidden = L.length <= n; $('#lt').innerHTML = L.slice(0, n).map(s => `<li class="act"><p><a href="#/vote/${l[0]}-${s[0]}">${esc(s[2][0].toUpperCase() + s[2].slice(1))}</a></p><p class="etiq">${s[3] ? 'Adopté' : 'Rejeté'} le ${jour(s[1])} : ${nb(s[4])} pour, ${nb(s[5])} contre, ${nb(s[6])} abst.</p></li>`).join(''); };
  $('#ft').addEventListener('input', () => { n = 30; voir(); }); $('#pt').addEventListener('click', () => { n += 100; voir(); }); voir();
}

export async function scrutin(o, id) {
  o.poser('<p class="squelette">Chargement du scrutin…</p>');
  const encore = o.actuel(), [leg, num] = id.split('-').map(Number), [B, E, src] = await Promise.all([o.lire(`votes/detail/${leg}-${Math.floor(num / 100)}.json`), o.lire(`votes/elus-${leg}.json`), o.releve(['votes'])]); if (!encore()) return;
  const x = B[num]; if (!x) return o.poser('<h1 tabindex="-1">Scrutin introuvable</h1><p><a href="#/votes">Revenir à la liste des votes</a></p>');
  const [k, s, ruban, G] = x, titre = s[2][0].toUpperCase() + s[2].slice(1), par = new Map(); // groupe de chacun le jour du vote
  E.elus.forEach(([i, nom, A], j) => { const c = ruban[j]; if (c === '.') return; let g = -1; for (const [d, v] of A) if (d <= k) g = v; if (!par.has(g)) par.set(g, []); par.get(g).push([i, nom, c.toLowerCase(), c !== c.toLowerCase()]); });
  const tri = G.map(g => [g, par.get(g[0]) || []]).sort((a, b) => E.groupes[a[0][0]][1].localeCompare(E.groupes[b[0][0]][1], 'fr')), diff = tri.reduce((n, [, L]) => n + L.filter(e => e[3]).length, 0);
  o.poser(`<article class="fiche k-in"><span class="onglet v">Vote à l’Assemblée nationale</span><div class="feuille"><h1 tabindex="-1">${esc(titre)}</h1>
    <p class="chapo"><b>${s[3] ? 'Adopté' : 'Rejeté'}</b> le ${jour(s[1])} : ${nb(s[4])} pour, ${nb(s[5])} contre, ${nb(s[6])} ${s[6] > 1 ? 'abstentions' : 'abstention'}.</p>${part(s[4], s[5], s[6])}
    ${/motion de censure/i.test(s[2]) ? '<p class="avert">Pour une motion de censure, seuls les votes pour sont comptés. Ne pas voter revient à ne pas soutenir la motion. Elle est adoptée si elle réunit la majorité absolue des députés.</p>' : ''}${s[7] ? `<p class="note">Dossier : ${esc(s[7])}</p>` : ''}
    <div class="actions"><a class="bouton" href="${officiel(leg, num)}" rel="noopener">Page officielle du scrutin</a><a class="bouton creux" href="#/votes">Tous les votes</a></div>
    <h2>Position de chaque groupe</h2><ul class="liste groupes">${tri.map(([g]) => `<li class="act"><p class="gp"><a href="#/fiche/${encodeURIComponent(E.groupes[g[0]][0])}">${esc(E.groupes[g[0]][1])}</a><b>${g[2] + g[3] + g[4] ? N[g[1]] : 'Aucun vote exprimé'}</b></p>${g[2] + g[3] + g[4] ? `${part(g[2], g[3], g[4])}<p class="etiq">${g[2]} pour, ${g[3]} contre, ${g[4]} ${g[4] > 1 ? 'abstentions' : 'abstention'}</p>` : ''}</li>`).join('')}</ul>
    <h2>Vote de chaque député</h2><p class="note">${diff ? `${o.plusieurs(diff, 'député a voté', 'députés ont voté')} autrement que la majorité de leur groupe.` : 'Aucun député n’a voté autrement que la majorité de son groupe.'}</p>
    <form class="filtres"><label>Chercher un député<input class="texte" id="fd" autocomplete="off"></label></form><div id="ld">${tri.map(([g, L]) => `<details><summary><b>${esc(E.groupes[g[0]][1])}</b><span>${o.plusieurs(L.length, 'député', 'députés')}</span></summary><div>${['p', 'c', 'a', 'n'].map(c => { const V = L.filter(e => e[2] === c).sort((a, b) => a[1].split(' ').slice(1).join(' ').localeCompare(b[1].split(' ').slice(1).join(' '), 'fr')); return V.length ? `<p><b>${N[c]} (${V.length})</b> : ${V.map(e => `<a data-nom="${esc(norm(e[1]))}" href="#/fiche/${encodeURIComponent(e[0])}">${esc(e[1])}</a>${e[3] ? ' (différent du groupe)' : ''}`).join(', ')}</p>` : ''; }).join('') || '<p>Aucun vote enregistré.</p>'}</div></details>`).join('')}</div>
    <p class="note">Les députés absents de la liste n’ont pas pris part à ce scrutin. Cela ne prouve pas une absence : ils pouvaient être en commission ou en délégation. L’Assemblée ne publie pas le motif d’un vote : les explications données en séance figurent dans le compte rendu, accessible depuis la page officielle.</p>
    <p class="src">Source : <a href="${lien(officiel(leg, num))}" rel="noopener">scrutin n° ${num} de la ${leg}e législature</a>, ${src}</p></div></article>`);
  largeurs(); o.titre(titre.slice(0, 70));
  $('#fd').addEventListener('input', e => { const m = norm(e.target.value); for (const d of document.querySelectorAll('#ld details')) { const L = [...d.querySelectorAll('[data-nom]')]; let n = 0; for (const a of L) { const ok = !!m && a.dataset.nom.includes(m); a.classList.toggle('trouve', ok); n += ok; } d.hidden = !!m && !n; d.open = !!m && n > 0; } });
}
