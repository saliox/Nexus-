// « Ma commune », suite : habitants, niveau de vie, prix des logements, écoles et services. Chargé avec la page de la commune.
import { esc, nb, jour, barres } from './outils.js';
const dec = (v, n = 1) => v.toLocaleString('fr-FR', { maximumFractionDigits: n }), pc = v => `${dec(v)}\u00a0%`, eu = v => `${nb(Math.round(v))}\u00a0€`, taux = v => v < .05 ? 'moins de 0,1' : dec(v);
const trio = (ici, dep, fr, fmt, d) => barres([['Ici', ici], ...(dep != null && d ? [['Département', dep]] : []), ...(fr != null ? [['France', fr]] : [])], fmt, 'Lieu');

// taux de pauvreté avant le changement de méthode de l'Insee : ces années se comparent entre elles, pas avec celles d'après
function avant(A, X, d, src) {
  const Q = X.pauvrete, D = Q?.deps[d]; if (!Q || !A) return '';
  const I = Q.ans.map((_, i) => i).filter(i => A[i] != null), [a, b] = [I[0], I.at(-1)], v = x => x == null ? '–' : pc(x);
  return `<h3>Pauvreté dans le temps</h3><p>De ${Q.ans[a]} à ${Q.ans[b]}, la part d’habitants pauvres est passée de <b>${pc(A[a])} à ${pc(A[b])}</b> ici, et de ${pc(Q.fr[a])} à ${pc(Q.fr[b])} en France métropolitaine.</p>
    <div class="cadre" tabindex="0" role="region" aria-label="Tableau"><table><thead><tr><th>Année</th><th class="num">Ici</th>${D ? '<th class="num">Département</th>' : ''}<th class="num">France</th></tr></thead><tbody>${I.map(i => `<tr><td>${Q.ans[i]}</td><td class="num">${v(A[i])}</td>${D ? `<td class="num">${v(D[i])}</td>` : ''}<td class="num">${v(Q.fr[i])}</td></tr>`).join('')}</tbody></table></div>
    <p class="note"><b>À ne pas comparer avec ${X.ans[1]}.</b> L’Insee a changé de méthode et déconseille ce rapprochement. Pour une commune, ces taux sont arrondis : un point d’écart peut venir de l’arrondi. Ils ne disent pas ce qui dépend du maire.</p><p class="src">Source : ${src}</p>`;
}

function habitants(P, N, T, X, d, src, A, srcA) {
  const L = P.map((v, i) => [X.ans[2][i], v]).filter(x => x[1]); if (L.length < 2) return '';
  const [a, b] = L.slice(-2), e = (b[1] - a[1]) / a[1] * 100, D = X.deps[d], F = X.france;
  return `<section id="vie"><h2 tabindex="-1">Habitants et niveau de vie</h2><p><b>${nb(b[1])} habitants</b> en ${b[0]}. ${Math.abs(e) < .5 ? `C’est presque autant qu’en ${a[0]}.` : `C’est ${pc(Math.abs(e))} ${e > 0 ? 'de plus' : 'de moins'} qu’en ${a[0]}.`}</p>${barres(L, nb)}
    ${N ? `<h3>Niveau de vie</h3><p>La moitié des habitants vit avec moins de <b>${eu(N / 12)} par mois</b>, après impôts et aides.</p>${trio(N / 12, D?.[1] && D[1] / 12, F?.[1] && F[1] / 12, eu, d)}` : '<p class="note">L’Insee ne publie pas le niveau de vie des plus petites communes.</p>'}
    ${T ? `<h3>Pauvreté</h3><p><b>${pc(T)}</b> des habitants vivent sous le seuil de pauvreté.</p>${trio(T, D?.[2], F?.[2], pc, d)}` : ''}${N ? `<p class="note">Chiffres de ${X.ans[1]}. Le niveau de vie tient compte du nombre de personnes dans le logement. Le seuil de pauvreté vaut 60 % du niveau de vie du milieu, dans tout le pays.</p>` : ''}<p class="src">Source : ${src}</p>${avant(A, X, d, srcA)}</section>`;
}

const DVF = '<a href="https://www.data.gouv.fr/datasets/64998de5926530ebcecc7b15/" rel="noopener">Direction générale des finances publiques, statistiques des ventes immobilières</a>', VENTES = 10; // en dessous, un prix médian ne veut rien dire
function logements(V, X, d, src) {
  const D = X.deps[d]?.[4] || [], F = X.france?.[4] || [], bloc = (t, i) => V[i] >= VENTES && V[i + 1] ? `<h3>${t}</h3><p><b>${eu(V[i + 1])} le m²</b>, d’après ${nb(V[i])} ventes.</p>${trio(V[i + 1], D[i + 1], F[i + 1], eu, d)}` : '';
  const c = bloc('Appartements', 0) + bloc('Maisons', 2); if (!c) return '';
  return `<section id="prix"><h2 tabindex="-1">Prix des logements vendus</h2>${c}<p class="note">Ventes des cinq dernières années, dans les données publiées le ${jour(X.ans[3])}. La moitié des logements s’est vendue moins cher que ce prix, l’autre moitié plus cher. L’état du bien n’est pas connu.</p><p class="src">Source : ${src}</p></section>`;
}

const TYPES = [['Écoles', 'école', 'écoles'], ['Collèges', 'collège', 'collèges'], ['Lycées', 'lycée', 'lycées']];
const ecart = v => v == null ? '' : Math.abs(v) < 1 ? ', comme attendu' : `, ${dec(Math.abs(v), 0)} ${Math.abs(v) < 2 ? 'point' : 'points'} ${v > 0 ? 'de plus' : 'de moins'} qu’attendu`;
const ecole = moy => ([t, n, pr, ep, el, av, cl, ips, r, p]) => `<li class="act"><p><b>${esc(n)}</b></p><p class="etiq">${[pr ? 'Privé sous contrat' : 'Public', ep ? `éducation prioritaire${ep === 2 ? ' renforcée' : ''}` : ''].filter(Boolean).join(', ')}.${el ? ` ${nb(el)} élèves${cl ? ` dans ${nb(cl)} ${cl > 1 ? 'classes' : 'classe'}` : ''}${av && Math.abs(el - av) > 4 ? `, contre ${nb(av)} cinq ans plus tôt` : ''}.` : ''}${r?.[0] != null ? ` Réussite au ${t === 1 ? 'brevet' : 'bac'} : <b>${pc(r[0])}</b>${ecart(r[1])}.` : ''}${p?.[0] != null ? ` Réussite au bac professionnel : <b>${pc(p[0])}</b>${ecart(p[1])}.` : ''}${ips ? ` Indice social : ${dec(ips)}, moyenne ${dec(moy[t])}.` : ''}</p></li>`;
function ecoles(L, X, src) {
  if (!L.length || !X.ecoles) return '';
  const E = X.ecoles, G = TYPES.map((t, i) => [t, L.filter(x => x[0] === i)]).filter(x => x[1].length), l = ecole(E.ips);
  return `<section id="ecoles"><h2 tabindex="-1">Écoles, collèges et lycées</h2><p>${G.map(([t, T]) => `${nb(T.length)} ${T.length > 1 ? t[2] : t[1]}`).join(', ').replace(/, ([^,]+)$/, ' et $1')}.</p>
    ${G.map(([t, T]) => T.length > 4 || G.length > 1 ? `<details${T.length < 4 && G[0][1] === T ? ' open' : ''}><summary><b>${t[0]}</b> <span>${nb(T.length)}</span></summary><ul class="liste">${T.map(l).join('')}</ul></details>` : `<ul class="liste">${T.map(l).join('')}</ul>`).join('')}
    <p class="note"><b>« Attendu »</b> : la réussite que le ministère estime probable, vu l’âge, le niveau et le milieu des élèves. <b>Indice social</b> : il résume le métier et le diplôme des parents. Il ne dit rien de la qualité de l’école.</p><p class="note">Élèves : rentrée ${E.ans[0]}. Brevet : ${E.ans[3]}. Bac : ${E.ans[4]}.</p><p class="src">Source : ${src}</p></section>`;
}

function services(S, X, pop, src) {
  const N = X.services, F = X.france, oui = S.map((v, i) => [N[i], v, F ? F[3][i] / F[0].at(-1) * 1e4 : null]).filter(x => x[1]), non = N.filter((_, i) => !S[i]), bas = t => /^La Poste/.test(t) ? t : t[0].toLowerCase() + t.slice(1);
  if (!oui.length) return `<section id="services"><h2 tabindex="-1">Services sur place</h2><p>Aucun des ${N.length} services suivis par Nexus n’est installé dans la commune, d’après l’Insee en ${X.ans[0]}.</p><p class="note">Services suivis : ${N.map(bas).map(esc).join(', ')}.</p><p class="src">Source : ${src}</p></section>`;
  return `<section id="services"><h2 tabindex="-1">Services sur place</h2><p>Ce que l’Insee a compté dans la commune en ${X.ans[0]}.</p><ul class="liste deux-col">${oui.map(([n, v, f]) => `<li class="act"><p class="gp"><span>${esc(n)}</span><b>${nb(v)}</b></p>${pop > 4999 && f ? `<p class="etiq">${taux(v / pop * 1e4)} pour 10\u00a0000 habitants, contre ${taux(f)} en France</p>` : ''}</li>`).join('')}</ul>
    ${non.length ? `<p><b>Pas sur place :</b> ${non.map(bas).map(esc).join(', ')}.</p>` : ''}<p class="note">Un service peut exister dans la commune voisine. Un cabinet compte même s’il ne prend plus de nouveaux patients.</p><p class="src">Source : ${src}</p></section>`;
}

/** Rend les morceaux de page et les entrées du sommaire pour une commune. */
export async function vivre(o, c, d) {
  const rien = () => null, [X, L] = await Promise.all([o.lire('communes-vie.json').catch(rien), o.lire(`communes/vie/${d}.json`).catch(rien)]), v = L?.[c]; if (!X || !v) return null;
  const [sV, sE, sA] = await Promise.all([o.releve(['vie_locale']), o.releve(['ecoles']), o.releve(['pauvrete'])]), [P, N, T, S, V, E, A] = v, dd = d === '75' ? '' : d, pop = P?.at(-1);
  return { vie: P ? habitants(P, N, T, X, dd, sV, A, sA) : '', prix: V?.length ? logements(V, X, dd, DVF) : '', ecoles: ecoles(E || [], X, sE), services: S ? services(S, X, pop, sV) : '' };
}
