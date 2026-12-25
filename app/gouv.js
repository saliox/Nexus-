// Quoi de neuf, gouvernement, lois en attente, niches fiscales, Cour européenne des droits de l'homme, portrait des élus. Chargé à la demande.
import { esc, lien, nb, jour, euros, barres } from './outils.js';
import { norm } from './donnees.js';
const va = id => '#/fiche/' + encodeURIComponent(id), dec = (v, n = 1) => v.toLocaleString('fr-FR', { maximumFractionDigits: n }), pc = v => `${dec(v, 0)}\u00a0%`, maj = s => s ? s[0].toUpperCase() + s.slice(1) : '', debut = (o, t) => { o.poser(`<h1 tabindex="-1">${t}</h1><p class="squelette">Chargement…</p>`); return o.actuel(); };
const plier = (L, n, t = 'Voir la suite') => L.length > n ? `<ul class="liste">${L.slice(0, n).join('')}</ul><details><summary><b>${t}</b> <span>${nb(L.length - n)}</span></summary><ul class="liste">${L.slice(n).join('')}</ul></details>` : `<ul class="liste">${L.join('')}</ul>`;
const LOI = id => `https://www.legifrance.gouv.fr/jorf/id/${encodeURIComponent(id)}`, titreLoi = t => esc(t.replace(/^LOI( organique| constitutionnelle)? n° ?[\d-]+ du/i, 'Loi$1 du').replace(/'/g, '’'));

/* ---------- quoi de neuf ---------- */
export async function nouveau(o) {
  const encore = debut(o, 'Quoi de neuf ?'), X = await o.lire('nouveau.json'), [sV, sL, sS, sC] = await Promise.all([o.releve(['votes']), o.releve(['application_lois']), o.releve(['sondages']), o.releve(['cedh'])]); if (!encore()) return;
  const ligne = (h, t, d, x) => `<li class="act"><p><a href="${h}"${h[0] === '#' ? '' : ' rel="noopener"'}>${t}</a></p><p class="etiq">${jour(d)}${x ? `. ${x}` : ''}</p></li>`, bloc = (id, t, L, s, n = 6) => L.length ? `<section id="${id}"><h2 tabindex="-1">${t}</h2>${plier(L, n)}${s ? `<p class="src">Source : ${s}</p>` : ''}</section>` : '';
  const motion = t => 'Motion de ' + t.replace(/^.*? par (?=M)/s, '').replace(/\bM(me|\.) /g, '');
  const vote = v => `${v[0] ? 'Adopté' : 'Rejeté'} : ${nb(v[1])} pour, ${nb(v[2])} contre`, B = [
    ['affaires', 'Affaires', X.affaires.map(e => ligne(e[4], esc(e[2]), e[0], esc(e[3]))), 'chaque dossier donne les siennes', 8], ['votes', 'Votes à l’Assemblée', X.votes.map(e => ligne(e[4], esc(maj(e[2])), e[0], vote(e[3]))), sV], ['censure', 'Motions de censure', X.censure.map(s => ligne(`#/vote/17-${s[0]}`, esc(motion(s[2])), s[1], `${s[3] ? 'Adoptée' : 'Rejetée'} : ${nb(s[4])} voix pour. Il faut la majorité absolue des députés`)), sV],
    ['lois', 'Lois publiées au Journal officiel', X.lois.map(l => ligne(LOI(l[0]), titreLoi(l[2]), l[1])), sL], ['sanctions', 'Sanctions et accords', X.sanctions.map(e => ligne(e[4], esc(e[2]), e[0], e[3][1] ? `${euros(e[3][1])}, avant un recours éventuel` : '')), 'chaque fiche donne la sienne'], ['sondages', 'Sondages sur la présidentielle', X.sondages.map(l => ligne(va('sondage-' + l[0]), `${esc(l[2] || 'Institut non indiqué')}${l[3] ? ` pour ${esc(l[3])}` : ''}`, l[1], l[4] ? `${nb(l[4])} personnes interrogées` : '')), sS],
    ['cedh', 'Arrêts européens sur la France', X.cedh.map(a => ligne(HUDOC(a[4]), `Requête ${esc(a[5])}`, a[0], a[1].length ? `Violation : ${a[1].map(droit).join(', ')}` : 'Aucune violation')), sC], ['venir', 'À venir', X.venir.map(e => ligne(e[4], esc(e[2]), e[0], esc(e[3]))), '', 12]].filter(b => b[2].length);
  o.poser(`<h1 tabindex="-1">Quoi de neuf ?</h1><p class="intro">Ce qui s’est passé entre le ${jour(X.du)} et le ${jour(X.au)}, d’après les sources que Nexus suit chaque jour.</p>${(Date.now() - Date.parse(X.au)) / 864e5 >= 2 ? `<p class="avert">La mise à jour automatique a pris du retard. Les derniers jours manquent.</p>` : ''}
    <nav class="sommaire" aria-label="Sur cette page"><ul>${B.map(b => `<li><a href="#${b[0]}" data-ancre="${b[0]}">${b[1]}</a></li>`).join('')}</ul></nav>${B.map(b => bloc(...b)).join('')}
    <p class="note">Tout est rangé par date. Rien n’est choisi ni mis en avant à la main. Un événement qui manque n’est peut-être pas encore dans les sources.</p><p class="actions"><a class="bouton creux" href="#/dates">Voir toute la frise</a></p>`);
  ancres();
}
const ancres = () => document.querySelectorAll('[data-ancre]').forEach(a => a.addEventListener('click', e => { e.preventDefault(); const t = document.getElementById(a.dataset.ancre); t.scrollIntoView(); t.querySelector('h2').focus({ preventScroll: true }); }));

/* ---------- gouvernement ---------- */
const BIENS = [['immobilier', 'Logements et terrains'], ['comptes', 'Comptes bancaires'], ['placements', 'Placements et parts de sociétés'], ['divers', 'Autres biens']];
export const total = T => BIENS.reduce((s, [k]) => s + (T[k]?.[1] || 0), 0);
export const patrimoine = (T, le, page) => `<p class="gp"><span>Biens déclarés</span><b>${euros(total(T))}</b></p>${T.dettes?.[1] ? `<p class="gp"><span>Dettes</span><b>${euros(T.dettes[1])}</b></p>` : '<p class="etiq">Aucune dette déclarée.</p>'}<details><summary><b>Détail</b></summary><ul class="liste">${BIENS.filter(([k]) => T[k]?.[0]).map(([k, t]) => `<li class="act"><p class="gp"><span>${t}</span><b>${euros(T[k][1])}</b></p></li>`).join('')}</ul></details><p class="etiq"><a href="${lien(page)}" rel="noopener">Déclaration du ${jour(le)}</a></p>`;
export async function ministres(o) {
  const encore = debut(o, 'Le gouvernement'), D = await o.lire('ministres.json'), [sP, sQ] = await Promise.all([o.releve(['patrimoine']), o.releve(['questions'])]); if (!encore()) return;
  o.poser(`<h1 tabindex="-1">Le gouvernement</h1><p class="intro">Ce que les ministres possèdent, et s’ils répondent aux députés.</p>
    <nav class="sommaire" aria-label="Sur cette page"><ul><li><a href="#patrimoine" data-ancre="patrimoine">Patrimoine</a></li><li><a href="#reponses" data-ancre="reponses">Réponses</a></li></ul></nav>
    <section id="patrimoine"><h2 tabindex="-1">Patrimoine déclaré</h2><p>Chaque ministre doit déclarer ses biens et ses dettes. Les montants sont ceux qu’il a écrits : en principe, seulement sa part de chaque bien. L’ordre est alphabétique.</p><ul class="liste">${D.L.map(([id, n, q, T, le, page]) => `<li class="act"><p><a href="${va(id)}"><b>${esc(n)}</b></a></p><p class="etiq">${esc(q)}</p>${T ? patrimoine(T, le, page) : '<p class="etiq">Déclaration pas encore publiée. La Haute Autorité la contrôle avant de la mettre en ligne.</p>'}</li>`).join('')}</ul>
    <p class="note">Un patrimoine élevé n’est pas une faute. Celui des députés et des sénateurs n’est pas ici : la loi interdit de le diffuser.</p><p class="src">Source : ${sP}</p></section>
    <section id="reponses"><h2 tabindex="-1">Réponses aux questions des députés</h2><p>Les députés posent des questions écrites. Le ministre a deux mois pour répondre.</p><ul class="liste">${D.rep.map(([m, p, r, d, a]) => `<li class="act"><p class="gp"><b>${esc(m.replace(/ \(MD\)$/, ', ministre délégué'))}</b><b>${pc(r / p * 100)}</b></p><svg class="jauge" viewBox="0 0 100 4" preserveAspectRatio="none" aria-hidden="true"><rect width="${(r / p * 100).toFixed(1)}" height="4"/></svg><p class="etiq">${nb(r)} réponses pour ${nb(p)} questions.${d ? ` La moitié des réponses a pris plus de ${nb(d)} jours.` : ''}${a ? ` <b>${nb(a)}</b> ${a > 1 ? 'questions attendent' : 'question attend'} depuis plus de deux mois.` : ''}</p></li>`).join('')}</ul>
    <p class="note">Législature en cours. Le nom des ministères change à chaque gouvernement : un même sujet peut apparaître sous plusieurs noms. Les questions retirées ne sont pas comptées.</p><p class="src">Source : ${sQ}</p></section>`);
  ancres();
}

/* ---------- lois votées, pas encore appliquées ---------- */
export async function application(o, p) {
  const id = p.get('l') || '', q = p.get('q') || '', tout = p.get('v') === 'toutes', encore = debut(o, 'Lois votées, pas encore appliquées'), L = await o.lire('application-lois.json'), src = await o.releve(['application_lois']); if (!encore()) return;
  const x = L.find(l => l[0] === id);
  if (x) {
    const M = x[9] ? await o.lire(`application/${x[0]}.json`).catch(() => []) : []; if (!encore()) return;
    return o.poser(`<h1 tabindex="-1">${titreLoi(x[2])}</h1><p class="etiq"><a href="#/application">Toutes les lois</a></p><p class="intro">${nb(x[4])} textes d’application publiés sur ${nb(x[3])} attendus.</p>${x[5] ? `<p>La moitié de ces textes est parue plus de ${nb(x[5])} jours après la loi.</p>` : ''}
      ${M.length ? `<h2>Ce qui manque encore</h2>${plier(M.map(([a, t, s]) => `<li class="act"><p>${esc(maj(t))}</p><p class="etiq">${esc(a)}${s ? `. ${esc(s)}` : ''}</p></li>`), 30)}` : '<p>Il ne manque plus rien.</p>'}<p class="actions"><a class="bouton creux" href="${LOI(x[0])}" rel="noopener">Lire la loi</a>${x[8] ? `<a class="bouton creux" href="https://www.assemblee-nationale.fr/dyn/dossiers/${encodeURIComponent(x[8])}" rel="noopener">Son parcours à l’Assemblée</a>` : ''}</p><p class="src">Source : ${src}</p>`);
  }
  const m = norm(q).split(' ').filter(Boolean), R = L.filter(l => (tout || l[9]) && m.every(w => norm(l[2]).includes(w))), nM = L.reduce((s, l) => s + l[9], 0), nL = L.filter(l => l[9]).length;
  o.poser(`<h1 tabindex="-1">Lois votées, pas encore appliquées</h1><p class="intro">Une loi a souvent besoin de décrets pour s’appliquer. Tant qu’ils ne sont pas publiés, une partie de la loi reste sur le papier.</p>
    <p><b>${nb(nM)} mesures</b> attendent encore leur texte, dans ${nb(nL)} lois votées depuis juin 2012.</p>
    <form class="filtres" data-filtres><label>Chercher une loi<input class="texte" name="q" value="${esc(q)}" autocomplete="off" enterkeyhint="search"></label><label>Afficher<select name="v"><option value="">Lois incomplètes</option><option value="toutes"${tout ? ' selected' : ''}>Toutes les lois</option></select></label></form>
    <p class="note" role="status">${o.plusieurs(R.length, 'loi', 'lois')}, de la plus récente à la plus ancienne.</p>
    ${plier(R.map(l => `<li class="act"><p><a href="#/application?l=${l[0]}">${titreLoi(l[2])}</a></p><svg class="jauge" viewBox="0 0 100 4" preserveAspectRatio="none" aria-hidden="true"><rect width="${(l[3] ? l[4] / l[3] * 100 : 100).toFixed(1)}" height="4"/></svg><p class="etiq">${nb(l[4])} ${l[4] > 1 ? 'textes publiés' : 'texte publié'} sur ${nb(l[3])}${l[9] ? `, <b>${nb(l[9])} en attente</b>` : ''}. Présidence ${/^[AEIOUÉ]/.test(l[6]) ? 'd’' : 'de '}${esc(l[6])}.</p></li>`), 25)}
    <p class="note">Une loi récente est forcément incomplète : le gouvernement se donne en général six mois. Certaines mesures sont abandonnées parce qu’une loi plus récente les remplace. Seules les lois qui prévoient des décrets sont comptées.</p><p class="src">Source : ${src}</p>`);
}

/* ---------- niches fiscales ---------- */
const ENV = { Favorable: 'Favorable à l’environnement', Défavorable: 'Défavorable à l’environnement', Mixte: 'Effets mélangés sur l’environnement' };
export async function niches(o, p) {
  const q = p.get('q') || '', e = p.get('e') || '', encore = debut(o, 'Niches fiscales'), D = await o.lire('niches.json'), src = await o.releve(['niches']); if (!encore()) return;
  const an = D.ans.at(-1), m = norm(q).split(' ').filter(Boolean), T = D.L.reduce((s, l) => s + (l[6] || 0), 0), R = D.L.filter(l => m.every(w => norm(l[1]).includes(w)) && (!e || l[7] === e)), chiffre = R.filter(l => l[6] != null), I = {}, sans = D.L.filter(l => l[6] == null).length;
  for (const l of D.L) I[l[2]] = (I[l[2]] || 0) + (l[6] || 0);
  const ligne = l => `<li class="act"><p class="gp"><span>${esc(l[1].replace(/'/g, '’'))}</span><b>${l[6] == null ? 'non chiffré' : l[6] ? euros(l[6]) : 'proche de 0'}</b></p>${l[6] ? `<svg class="jauge" viewBox="0 0 100 4" preserveAspectRatio="none" aria-hidden="true"><rect width="${(l[6] / D.L[0][6] * 100).toFixed(1)}" height="4"/></svg>` : ''}<p class="etiq">${esc(l[2])}.${ENV[l[7]] ? ` ${ENV[l[7]]}.` : ''}${l[4] && l[6] && Math.abs(l[6] - l[4]) / l[4] > .1 ? ` ${D.ans[0]} : ${euros(l[4])}.` : ''}</p></li>`;
  o.poser(`<h1 tabindex="-1">Niches fiscales</h1><p class="intro">Une niche fiscale est une règle qui permet de payer moins d’impôt. Elle peut aider à garder un enfant, à rénover un logement ou à faire de la recherche.</p>
    <p>L’État prévoit qu’elles lui coûteront <b>${euros(T)}</b> en ${an}. ${nb(sans)} niches sur ${nb(D.L.length)} ne sont pas chiffrées.</p>
    <details><summary><b>Par impôt</b></summary>${barres(Object.entries(I).filter(x => x[1]).sort((a, b) => b[1] - a[1]).map(([k, v]) => [k, v]), euros, 'Impôt')}</details>
    <form class="filtres" data-filtres><label>Chercher une niche<input class="texte" name="q" value="${esc(q)}" autocomplete="off" enterkeyhint="search"></label><label>Effet sur l’environnement<select name="e"><option value="">Tous</option>${Object.keys(ENV).map(k => `<option${k === e ? ' selected' : ''}>${k}</option>`).join('')}</select></label></form>
    <p class="note" role="status">${o.plusieurs(R.length, 'niche', 'niches')}, de la plus coûteuse à la moins coûteuse${chiffre.length && (q || e) ? `, pour ${euros(chiffre.reduce((s, l) => s + l[6], 0))}` : ''}.</p>${plier(R.map(ligne), 25)}
    <p class="note">Ce sont des prévisions officielles, pas des dépenses constatées. Le total est un ordre de grandeur : les niches se recoupent parfois. Supprimer une niche ne rapporterait pas forcément cette somme, parce que les gens changeraient de comportement. L’effet sur l’environnement est celui indiqué par le gouvernement.</p><p class="src">Source : ${src}</p>`);
}

/* ---------- la France jugée en Europe ---------- */
const DROITS = { 2: 'droit à la vie', 3: 'interdiction des traitements inhumains', 4: 'interdiction de l’esclavage', 5: 'droit à la liberté', 6: 'procès équitable', 7: 'pas de peine sans loi', 8: 'vie privée et familiale', 9: 'liberté de religion', 10: 'liberté d’expression', 11: 'liberté de réunion', 12: 'droit au mariage', 13: 'droit à un recours', 14: 'interdiction des discriminations', 34: 'droit de saisir la Cour', 'P1-1': 'droit de propriété', 'P1-3': 'élections libres', 'P4-2': 'liberté de circuler', 'P4-3': 'interdiction d’expulser un Français', 'P4-4': 'interdiction des expulsions collectives', 'P7-4': 'pas deux procès pour les mêmes faits' };
const droit = a => DROITS[a] || `article ${esc(a)}`, HUDOC = i => `https://hudoc.echr.coe.int/fre?i=${encodeURIComponent(i)}`;
export async function cedh(o, p) {
  const k = p.get('a') || '', encore = debut(o, 'La France jugée en Europe'), A = await o.lire('cedh.json'), src = await o.releve(['cedh']); if (!encore()) return;
  const V = A.filter(a => a[1].length), N = {}, D = {}; for (const a of V) for (const x of a[1]) N[x] = (N[x] || 0) + 1; for (const a of A) { const d = `${a[0].slice(0, 3)}0`; (D[d] ||= [0, 0])[0]++; if (a[1].length) D[d][1]++; }
  const T = Object.entries(N).sort((a, b) => b[1] - a[1]), R = A.filter(a => !k || a[1].includes(k) || a[2].includes(k));
  o.poser(`<h1 tabindex="-1">La France jugée en Europe</h1><p class="intro">Une personne qui a perdu tous ses procès en France peut saisir la Cour européenne des droits de l’homme, à Strasbourg. Elle vérifie que l’État respecte ses droits.</p>
    <p>La Cour a rendu <b>${nb(A.length)} arrêts</b> sur la France depuis ${A.at(-1)[0].slice(0, 4)}. Dans <b>${nb(V.length)}</b>, elle a relevé au moins une violation.</p>
    <h2>Les droits qui n’ont pas été respectés</h2>${barres(T.slice(0, 12).map(([a, n]) => [maj(droit(a)), n]), nb, 'Droit', 0, i => `#/cedh?a=${T[i][0]}`)}<p class="note">Un arrêt peut concerner plusieurs droits. Beaucoup d’arrêts sur le procès équitable reprochent à la France des procès trop longs, surtout avant 2010.</p>
    <h2>Par décennie</h2>${barres(Object.entries(D).sort().map(([d, [n, v]]) => [`Années ${d}`, v]), nb, 'Décennie')}<p class="note">Nombre d’arrêts avec au moins une violation.</p>
    <h2>${k ? maj(droit(k)) : 'Derniers arrêts'}</h2>${k ? '<p class="etiq"><a href="#/cedh">Tous les droits</a></p>' : ''}${plier(R.slice(0, 200).map(a => `<li class="act"><p class="gp"><a href="${HUDOC(a[4])}" rel="noopener">Arrêt du ${jour(a[0])}</a></p><p class="etiq">${a[1].length ? `<b>Violation</b> : ${a[1].map(droit).join(', ')}.` : '<b>Aucune violation.</b>'}${a[2].length ? ` ${a[1].length ? 'Pas de violation' : 'Examiné'} : ${a[2].map(droit).join(', ')}.` : ''}${a[3] === 1 || a[3] === 2 ? ' Arrêt jugé important par la Cour.' : ''}</p></li>`), 15)}
    <p class="note">Les noms des personnes ne sont pas repris. Le lien ouvre le texte officiel. Les affaires closes par un accord ou refusées par la Cour ne sont pas comptées.</p><p class="src">Source : ${src}</p>`);
}

/* ---------- portrait des élus ---------- */
const AGES = ['18 à 29 ans', '30 à 39 ans', '40 à 49 ans', '50 à 59 ans', '60 à 69 ans', '70 ans et plus'];
export async function portrait(o, p) {
  const c = Math.min(2, Math.max(0, +p.get('c') || 0)), encore = debut(o, 'Qui sont nos élus ?'), D = await o.lire('portrait.json'), src = await o.releve([['assemblee'], ['senat'], ['europe']][c]); if (!encore()) return;
  const x = D[c], G = x.groupes.filter(g => g[1] > 4), mot = ['députés', 'sénateurs', 'députés européens'][c];
  o.poser(`<h1 tabindex="-1">Qui sont nos élus ?</h1><p class="intro">Leur âge, leur métier et leur expérience.</p>
    <nav class="sommaire" aria-label="Choisir une assemblée"><ul>${D.map((y, i) => `<li><a href="#/portrait${i ? `?c=${i}` : ''}"${i === c ? ' aria-current="true"' : ''}>${esc(y.nom)}</a></li>`).join('')}</ul></nav>
    <h2>${esc(x.nom)}</h2><p>${nb(x.n)} ${mot} en fonction. ${x.femmes == null ? '' : `<b>${pc(x.femmes / x.n * 100)}</b> sont des femmes. `}L’âge moyen est de <b>${dec(x.age, 0)} ans</b>.</p>
    <h3>Âge</h3>${barres(x.tranches.map((n, i) => [AGES[i], n]), nb, 'Âge')}
    ${x.metiers.length > 1 ? `<h3>Métier déclaré</h3>${barres(x.metiers.filter(m => m[0] !== 'Autres'), nb, 'Métier')}<p class="note">Métiers regroupés par Nexus. C’est l’élu qui déclare le sien : beaucoup ne l’exercent plus.</p>` : ''}
    ${G.length > 1 ? `<h3>Groupe par groupe</h3><div class="cadre" tabindex="0" role="region" aria-label="Tableau"><table><thead><tr><th>Groupe</th><th class="num">Élus</th>${x.femmes == null ? '' : '<th class="num">Femmes</th>'}<th class="num">Âge moyen</th></tr></thead><tbody>${G.map(([g, n, f, a]) => `<tr><td>${esc(g)}</td><td class="num">${nb(n)}</td>${x.femmes == null ? '' : `<td class="num">${pc(f / n * 100)}</td>`}<td class="num">${a ? dec(a, 0) : ''}</td></tr>`).join('')}</tbody></table></div>` : ''}
    <h3>Expérience</h3><p>La moitié des ${mot} a passé moins de <b>${dec(x.mediane, 0)} ans</b> au Parlement. ${nb(x.nouveaux)} y siègent depuis moins de trois ans.</p>
    <details><summary><b>Les plus anciens</b></summary><ul class="liste">${x.anciens.map(([i, n, t, d]) => `<li class="act"><p class="gp"><a href="${va(i)}">${esc(n)}</a><b>${c === 0 && d === '2002' ? 'depuis 2002 ou avant' : `${dec(t, 0)} ans`}</b></p></li>`).join('')}</ul></details>
    <p class="note">Mandats de député, de sénateur et de député européen additionnés.${c === 2 ? '' : ' Pour l’Assemblée, les données officielles commencent en 2002 : les mandats plus anciens manquent.'} L’âge est calculé à partir de l’année de naissance.</p><p class="src">Source : ${src}</p>`);
}
