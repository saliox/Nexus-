// « Ma commune », suite : carburants, hygiène, route, logements vides, terres bétonnées, fibre et Ehpad. Chargé avec la page de la commune.
import { esc, nb, jour, barres } from './outils.js';
const dec = (v, n = 1) => v.toLocaleString('fr-FR', { maximumFractionDigits: n }), pc = v => `${dec(v)}\u00a0%`, prix = v => `${v.toLocaleString('fr-FR', { minimumFractionDigits: 2, maximumFractionDigits: 3 })}\u00a0€`, s = (n, un, des) => `${nb(n)} ${n > 1 ? des : un}`;
const NOM = ['Gazole', 'Sans-plomb 95 E10', 'Sans-plomb 98', 'Superéthanol E85', 'GPL', 'Sans-plomb 95'], beau = t => (t === t.toUpperCase() ? t.toLowerCase().replace(/(^|[\s'’(-])(\p{L})/gu, (_, a, b) => a + b.toUpperCase()) : t).replace(/([\s'’-])(De|Du|Des|La|Le|Les|Et|Sur|En|Aux|Au|D|L)(?=[\s'’-])/g, (_, a, b) => a + b.toLowerCase()).replace(/\b([dlDL])['’]\s*/g, '$1’');

function carburants([n, L], X, d, src) {
  const M = X.M[d] || X.M.fr;
  return `<section id="carburants"><h2 tabindex="-1">Prix des carburants</h2><p>${n > 1 ? `${nb(n)} stations ont déclaré un prix récent. ${n > L.length ? `Voici les ${L.length} moins chères.` : 'La moins chère d’abord.'}` : 'Une seule station a déclaré un prix récent.'}</p>
    <ul class="liste">${L.map(([a, P, maj]) => `<li class="act"><p><b>${esc(beau(a))}</b></p><p>${P.map((v, i) => v ? `${NOM[i]} : <b>${prix(v)}</b>` : '').filter(Boolean).join('. ')}</p><p class="etiq">Prix du ${jour(maj)}</p></li>`).join('')}</ul>
    ${M?.[0] ? `<p>Moyenne ${X.M[d] ? 'du département' : 'en France'} : gazole ${prix(M[0])}${M[1] ? `, sans-plomb E10 ${prix(M[1])}` : ''}.</p>` : ''}<p class="note">Prix déclarés par les stations, relevés le ${jour(X.le)}. La source ne donne pas l’enseigne. Un prix de plus de dix jours n’est pas montré.</p><p class="src">Source : ${src}</p></section>`;
}

const FAM = { restaurants: 'Restaurants', cantines: 'Cantines et cuisines collectives', bouche: 'Boulangeries, boucheries et autres métiers de bouche', magasins: 'Magasins et supermarchés', autres: 'Autres' }, NIV = ['très satisfaisant', 'satisfaisant', 'à améliorer', 'à corriger d’urgence'];
function hygiene([F, K], X, src) {
  const T = [0, 1, 2, 3].map(i => Object.values(F).reduce((t, v) => t + v[i], 0)), n = T.reduce((a, b) => a + b, 0), N = [0, 1, 2, 3].map(i => Object.values(X.F).reduce((t, v) => t + v[i], 0)), nn = N.reduce((a, b) => a + b, 0), mal = T[2] + T[3];
  return `<section id="hygiene"><h2 tabindex="-1">Hygiène des restaurants et des magasins</h2><p>${s(n, 'contrôle sanitaire', 'contrôles sanitaires')} en un an. ${mal ? `<b>${nb(mal)}</b> ${mal > 1 ? 'demandent' : 'demande'} des corrections${T[3] ? `, dont ${nb(T[3])} en urgence` : ''}${n > 19 ? `, soit ${pc(mal / n * 100)} contre ${pc((N[2] + N[3]) / nn * 100)} en France` : ''}.` : '<b>Aucun problème relevé.</b>'}</p>
    <ul class="liste">${Object.keys(FAM).filter(k => F[k]).map(k => `<li class="act"><p class="gp"><span>${FAM[k]}</span><b>${nb(F[k].reduce((a, b) => a + b, 0))}</b></p><p class="etiq">${F[k].map((v, i) => v ? `${nb(v)} ${NIV[i]}${v > 1 && i < 2 ? 's' : ''}` : '').filter(Boolean).join(', ')}</p></li>`).join('')}</ul>
    ${K.length ? `<details><summary><b>Cantines et cuisines collectives à corriger</b></summary><ul class="liste">${K.map(([a, v, j]) => `<li class="act"><p>${esc(beau(a))}</p><p class="etiq">${v === 3 ? 'À corriger d’urgence' : 'À améliorer'}. Contrôle du ${jour(j)}</p></li>`).join('')}</ul></details>` : ''}
    <p class="note">Contrôles du ${jour(X.dates[0])} au ${jour(X.dates[1])}. Un lieu peut avoir été corrigé depuis. Nexus ne nomme pas les commerçants : <a href="https://www.alim-confiance.gouv.fr/" rel="noopener">cherche un restaurant sur le site officiel</a>.</p><p class="src">Source : ${src}</p></section>`;
}

function route(V, X, pop, src) {
  const z = V.at(-1), an = X.ans.at(-1), T = V.reduce((t, v) => t.map((x, i) => x + v[i]), [0, 0, 0]);
  if (!T[0]) return '';
  return `<section id="route"><h2 tabindex="-1">Accidents de la route</h2><p>En ${an} : ${z[0] ? `<b>${s(z[0], 'accident', 'accidents')}</b> avec au moins un blessé, ${z[1] ? `${s(z[1], 'mort', 'morts')}` : 'aucun mort'} et ${z[2] ? `${s(z[2], 'personne hospitalisée', 'personnes hospitalisées')}` : 'personne hospitalisé'}` : '<b>aucun accident</b> avec blessé'}.</p><p>Depuis ${X.ans[0]} : ${s(T[1], 'mort', 'morts')} et ${s(T[2], 'personne hospitalisée', 'personnes hospitalisées')}.</p>${T[0] > 9 ? barres(X.ans.map((a, i) => [a, V[i][0]]), nb, 'Année') : ''}
    <p class="note">Accidents survenus dans la commune, y compris ceux de gens de passage. Une route nationale ou une autoroute augmente ce nombre.</p><p class="src">Source : ${src}. <a href="#/route">La route en France</a></p></section>`;
}

function maisons(V, X, S, Y, F, Z, [sV, sS, sF]) {
  const part = V && V[0] / V[2] * 100, an = S && [S[0] / 10, S[1] / (Y.fin - 2021)], ha = v => v / 1e4, surf = v => ha(v) >= 1 ? `${dec(ha(v), ha(v) < 10 ? 1 : 0)} hectare${ha(v) >= 2 ? 's' : ''}` : `${nb(Math.round(v))} m²`;
  if (!V && !S && !F) return '';
  return `<section id="terrain"><h2 tabindex="-1">Logements vides, terres et fibre</h2>${V ? `<h3>Logements vides</h3><p><b>${nb(V[0])}</b> logements privés étaient vides en ${X.ans[1]}, soit ${pc(part)} du parc privé, contre ${pc(X.part)} dans l’ensemble des communes connues.${V[1] ? ` ${nb(V[1])} le sont depuis plus de deux ans.` : ''}</p>${barres([['Ici', part], ['Communes connues', X.part]], pc, 'Lieu')}<p class="note">Un logement peut être vide entre deux locataires, en travaux, ou à vendre.</p>` : ''}
    ${S ? `<h3>Terres construites</h3><p>${S[1] ? `Depuis 2021, <b>${surf(S[1])}</b> de champs, de forêts ou de terrains naturels ont été construits${S[2] + S[3] ? `, surtout pour ${S[2] >= S[3] ? 'des logements' : 'des entreprises'}` : ''}.` : 'Depuis 2021, aucune terre agricole ou naturelle n’a été construite.'} ${S[0] ? `De 2011 à 2021 : ${surf(S[0])}.` : ''}</p>${an[0] && S[1] ? `<p>Par an, c’est ${an[1] < an[0] * .95 ? 'moins' : an[1] > an[0] * 1.05 ? 'plus' : 'autant'} qu’avant 2021. La loi Climat d’août 2021 a fixé un objectif national : diviser ce rythme par deux en dix ans.</p>` : ''}` : ''}
    ${F ? `<h3>Fibre</h3><p><b>${pc(F[1] / F[0] * 100)}</b> des logements et locaux peuvent avoir la fibre, contre ${pc(Z.part)} en France au ${jour(Z.date)}.</p>` : ''}<p class="src">Source : ${[V && sV, S && sS, F && sF].filter(Boolean).join(' ; ')}</p></section>`;
}

function ehpad(L, X, src) {
  const un = ([n, p, d]) => `<li class="act"><p class="gp"><span><b>${esc(beau(n))}</b></span><b>${prix(p + (d || 0))}</b></p><p class="etiq">Par jour. Chambre seule : ${prix(p)}${d ? `, plus ${prix(d)} pour l’aide au quotidien` : ''}. Environ ${nb(Math.round((p + (d || 0)) * 30.4 / 10) * 10)} € par mois</p></li>`, P = L.slice(0, 5), R = L.slice(5);
  return `<section id="ehpad"><h2 tabindex="-1">Prix des maisons de retraite</h2><p>${L.length > 1 ? `${L.length} Ehpad dans la commune, du moins cher au plus cher.` : 'Un Ehpad dans la commune.'} En France, un Ehpad sur deux demande plus de ${prix(X.median)} par jour, sans compter l’aide au quotidien.</p><ul class="liste">${P.map(un).join('')}</ul>${R.length ? `<details><summary><b>Voir les ${R.length} autres</b></summary><ul class="liste">${R.map(un).join('')}</ul></details>` : ''}
    <p class="note">Prix avant les aides : allocation logement, aide sociale du département ou réduction d’impôt. Un Ehpad est une maison de retraite avec des soins. Fichier de ${X.mois.slice(4)}/${X.mois.slice(0, 4)}.</p><p class="src">Source : ${src}</p></section>`;
}

/** Rend les morceaux de page pour une commune. */
export async function autour(o, c, d, pop) {
  const rien = () => null, [X, L] = await Promise.all([o.lire('autour.json').catch(rien), o.lire(`communes/autour/${d}.json`).catch(rien)]), V = L?.[c]; if (!X || !V) return null;
  const [q, h, r, e, ...v] = await Promise.all(['carburants', 'hygiene', 'route', 'ehpad', 'vacants', 'sols', 'fibre'].map(k => o.releve([k])));
  return { carburants: V[0] && X.carburants ? carburants(V[0], X.carburants, d, q) : '', hygiene: V[1] && X.hygiene ? hygiene(V[1], X.hygiene, h) : '', route: V[2] && X.route ? route(V[2], X.route, pop, r) : '', terrain: maisons(X.vacants && V[3], X.vacants, X.sols && V[4], X.sols, X.fibre && V[5], X.fibre, v), ehpad: V[6] && X.ehpad ? ehpad(V[6], X.ehpad, e) : '' };
}
