// « Ma commune », suite : médecins, taxe foncière, police municipale, guichets publics et votes depuis 2002. Chargé avec la page de la commune.
import { esc, nb, barres } from './outils.js';
const dec = (v, n = 1) => v.toLocaleString('fr-FR', { maximumFractionDigits: n }), pc = v => `${dec(v)}\u00a0%`, taux = v => `${dec(v, 2)}\u00a0%`, part = (a, b) => b ? a / b * 100 : 0;

function medecins(M, X, src) {
  const [a, b] = M.slice(-2), v = b?.[0]; if (v == null) return '';
  const e = a?.[0] != null ? v - a[0] : 0;
  return `<section id="medecins"><h2 tabindex="-1">Accès à un médecin généraliste</h2><p>Chaque habitant peut espérer <b>${dec(v)} consultations par an</b> chez un généraliste proche, contre ${dec(X.moy.at(-1))} en moyenne en France.${v < 2.5 ? ' En dessous de 2,5, le ministère de la Santé parle de manque de médecins.' : ''}</p>${barres([['Ici', v], ['France', X.moy.at(-1)]], v => dec(v), 'Lieu')}
    <p>${Math.abs(e) < .05 ? `C’est comme en ${X.ans[0]}.` : `C’était ${dec(a[0])} en ${X.ans[0]}.`}${b[1] != null && v - b[1] >= .1 ? ` Sans les médecins de plus de 65 ans, il resterait ${dec(b[1])}.` : ''}</p>
    <p class="note">Chiffres de ${X.ans.at(-1)}. Le calcul compte aussi les médecins des communes voisines, leur activité, et l’âge des habitants, qui consultent plus en vieillissant.</p><p class="src">Source : ${src}. <a href="#/sante">Médecins et maternités en France</a></p></section>`;
}

function impots([L, D], X, d, src) {
  const an = X.ans.at(-1), [com, inter, ord, sec, sur] = D, t = L.at(-1), prem = L.findIndex(v => v != null), dt = d && X.M[an]?.[d], fr = X.M[an]?.fr, e = t - L[prem];
  return `<section id="impots"><h2 tabindex="-1">Taxe foncière</h2><p>Le taux total est de <b>${taux(t)}</b> en ${an}.${com ? ` La commune en décide ${taux(com)}${inter ? ` et l’intercommunalité ${taux(inter)}` : ''}.` : ''}</p>${barres([['Ici', t], ...(dt ? [['Département', dt]] : []), ...(fr ? [['France', fr]] : [])], taux, 'Lieu')}
    <p>${prem < L.length - 1 ? Math.abs(e) < .05 ? `Le taux n’a pas changé depuis ${X.ans[prem]}.` : `Il était de ${taux(L[prem])} en ${X.ans[prem]}.` : ''}${ord ? ` La taxe d’ordures ménagères s’ajoute : ${taux(ord)}.` : ''}</p>
    ${sec ? `<p>Résidences secondaires : la commune fixe la taxe d’habitation à ${taux(sec)}${sur ? `, avec une surtaxe de ${dec(sur, 0)}\u00a0%` : ''}.</p>` : ''}
    <p class="note">Le taux s’applique à la moitié du loyer théorique du logement, fixé par les impôts. Deux communes au même taux peuvent donc donner des sommes très différentes. La « moyenne » compte chaque commune selon sa population.</p><p class="src">Source : ${src}</p></section>`;
}

function police(P, G, X, pop, src) {
  if (!P && !G.length) return '';
  const [a, v, g] = P || [], mots = P ? [[a, 'policier municipal', 'policiers municipaux'], [v, 'agent de surveillance de la voie publique', 'agents de surveillance de la voie publique'], [g, 'garde champêtre', 'gardes champêtres']].filter(x => x[0]) : [];
  return `<section id="public"><h2 tabindex="-1">Police municipale et guichets publics</h2>${P ? `<p>En ${X.an}, la commune employait <b>${mots.map(([n, s, p]) => `${nb(n)} ${n > 1 ? p : s}`).join(', ').replace(/, ([^,]+)$/, ' et $1')}</b>.${a && pop > 4999 ? ` Cela fait ${dec(a / pop * 1e4)} policiers municipaux pour 10 000 habitants.` : ''}</p>` : `<p>Aucune police municipale trouvée dans l’enquête officielle de ${X.an}.</p>`}
    ${G.length ? `<h3>France services</h3><p>Un agent y aide pour les impôts, la retraite, la santé ou les papiers.</p><ul class="liste">${G.map(([n, r, i]) => `<li class="act"><p><b>${esc(n)}</b></p><p class="etiq">${esc(r)}${i ? '. Guichet itinérant' : ''}</p></li>`).join('')}</ul>` : ''}
    <p class="note">La police nationale et la gendarmerie ne sont pas comptées ici : elles dépendent de l’État.</p><p class="src">Source : ${src}</p></section>`;
}

const DATES = { '2002_pres_t1': 'Présidentielle, 21 avril 2002', '2002_pres_t2': 'Présidentielle, 5 mai 2002', '2007_pres_t1': 'Présidentielle, 22 avril 2007', '2007_pres_t2': 'Présidentielle, 6 mai 2007', '2012_pres_t1': 'Présidentielle, 22 avril 2012', '2012_pres_t2': 'Présidentielle, 6 mai 2012', '2017_pres_t1': 'Présidentielle, 23 avril 2017', '2017_pres_t2': 'Présidentielle, 7 mai 2017', '2019_euro_t1': 'Européennes, 26 mai 2019', '2024_euro_t1': 'Européennes, 9 juin 2024' };
function passe(V, X, src) {
  const L = X.map(([s, N], i) => V[i] && DATES[s] ? [s, N, V[i]] : null).filter(Boolean).reverse(); if (!L.length) return '';
  return `<section id="passe"><h2 tabindex="-1">Les votes depuis 2002</h2><p>Qui est arrivé en tête dans la commune, scrutin après scrutin.</p>${L.map(([s, N, [tot, ...R]]) => `<details><summary><b>${s.includes('pres') ? `Présidentielle ${s.slice(0, 4)}, ${s.endsWith('t2') ? '2<sup>d</sup> tour' : '1<sup>er</sup> tour'}` : `Européennes ${s.slice(0, 4)}`}</b> <span class="note">${esc(N[R[0][0]])}, ${pc(part(R[0][1], tot))}</span></summary>${barres(R.map(([i, v]) => [N[i], part(v, tot)]), pc, 'Candidat', 100)}<p class="note">${DATES[s]}.</p></details>`).join('')}
    <p class="note">Les trois premiers, en part des votes exprimés. Une commune née d’une fusion n’a pas de résultat avant sa création.</p><p class="src">Source : ${src}</p></section>`;
}

/** Rend les morceaux de page pour une commune. */
export async function proche(o, c, d, pop) {
  const rien = () => null, [X, L, V] = await Promise.all([o.lire('communes-proche.json').catch(rien), o.lire(`communes/proche/${d}.json`).catch(rien), o.lire(`communes/passe/${d}.json`).catch(rien)]); if (!X) return null;
  const [sM, sI, sP, sV] = await Promise.all(['medecins', 'impots_locaux', 'proximite', 'votes_passes'].map(k => o.releve([k]))), [M, I, P, G] = L?.[c] || [], v = V?.[c];
  return { medecins: M && X.medecins.ans ? medecins(M, X.medecins, sM) : '', impots: I ? impots(I, X.impots, d === '75' ? '' : d, sI) : '', police: X.police.an && L ? police(P, G || [], X.police, pop, sP) : '', passe: v ? passe(v, X.scrutins, sV) : '' };
}
