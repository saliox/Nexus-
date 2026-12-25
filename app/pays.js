// La France et ses voisins, où va l'argent public, lobbying par sujet. Chargé à la demande.
import { esc, nb, euros, barres } from './outils.js';
import { norm } from './donnees.js';
const va = id => '#/fiche/' + encodeURIComponent(id), dec = (v, n = 1) => v.toLocaleString('fr-FR', { maximumFractionDigits: n }), pc = v => `${dec(v)}\u00a0%`, maj = s => s[0].toUpperCase() + s.slice(1), debut = (o, t) => { o.poser(`<h1 tabindex="-1">${t}</h1><p class="squelette">Chargement…</p>`); return o.actuel(); };

/* ---------- la France et ses voisins ---------- */
const PAYS = { AT: 'Autriche', BE: 'Belgique', BG: 'Bulgarie', CY: 'Chypre', CZ: 'Tchéquie', DE: 'Allemagne', DK: 'Danemark', EE: 'Estonie', EL: 'Grèce', ES: 'Espagne', FI: 'Finlande', FR: 'France', HR: 'Croatie', HU: 'Hongrie', IE: 'Irlande', IT: 'Italie', LT: 'Lituanie', LU: 'Luxembourg', LV: 'Lettonie', MT: 'Malte', NL: 'Pays-Bas', PL: 'Pologne', PT: 'Portugal', RO: 'Roumanie', SE: 'Suède', SI: 'Slovénie', SK: 'Slovaquie', EU27_2020: 'Moyenne UE' };
const cent = v => dec(v, 0), THEMES = [
  ['argent', 'Argent public', [
    ['dette', 'Dette publique', 'Ce que doivent l’État, la Sécurité sociale et les collectivités, comparé à la richesse produite en un an.', pc],
    ['deficit', 'Déficit public', 'Ce qui manque dans l’année pour payer les dépenses, comparé à la richesse produite.', v => v < 0 ? `${pc(-v)} d’excédent` : pc(v), v => -v],
    ['depense', 'Dépense publique', 'Tout ce que dépensent les administrations, comparé à la richesse produite. Les retraites et la santé en font partie.', pc],
    ['impots', 'Impôts et cotisations', 'Tout ce qui est prélevé, comparé à la richesse produite.', pc],
    ['defense', 'Dépense pour la défense', 'L’armée et l’aide militaire, comparées à la richesse produite.', pc]]],
  ['vie', 'Niveau de vie', [
    ['pauvrete', 'Pauvreté', 'Part des habitants qui vivent avec moins de 60 % du niveau de vie du milieu dans leur pays.', pc],
    ['gini', 'Inégalités de revenus', '0 : tout le monde a le même revenu. 100 : une seule personne a tout. Après impôts et aides.', v => dec(v)],
    ['richesse', 'Richesse produite par habitant', 'La moyenne européenne vaut 100. Les différences de prix entre pays sont prises en compte.', cent, (v, m) => v / m * 100],
    ['inflation', 'Hausse des prix', 'De combien les prix ont augmenté en un an.', v => v < 0 ? `baisse de ${pc(-v)}` : pc(v)],
    ['salaires', 'Écart de salaire entre femmes et hommes', 'De combien une heure de travail des femmes est moins payée en moyenne, tous métiers réunis. Hors administration.', v => v < 0 ? `${pc(-v)} de plus` : pc(v)]]],
  ['travail', 'Travail et retraites', [
    ['chomage', 'Chômage', 'Part des personnes au chômage parmi celles qui travaillent ou cherchent un emploi.', pc],
    ['emploi', 'Emploi', 'Part des 20 à 64 ans qui ont un emploi.', pc],
    ['travail', 'Durée de la vie au travail', 'Le nombre d’années qu’une personne de 15 ans passera au travail ou au chômage, si rien ne change.', v => `${dec(v)}\u00a0ans`],
    ['vieillesse', 'Dépense pour les retraites', 'Pensions et aide aux personnes âgées, comparées à la richesse produite.', pc]]],
  ['sante', 'Santé', [
    ['medecins', 'Médecins en activité', 'Pour 100 000 habitants, généralistes et spécialistes.', cent],
    ['lits', 'Lits d’hôpital', 'Pour 100 000 habitants. Un pays qui soigne plus souvent sans nuit à l’hôpital en a moins besoin.', cent],
    ['soins', 'Dépense publique de santé', 'Comparée à la richesse produite.', pc],
    ['vie', 'Espérance de vie', 'À la naissance.', v => `${dec(v)}\u00a0ans`]]],
  ['securite', 'Sécurité et justice', [
    ['homicides', 'Homicides', 'Pour 100 000 habitants, tels qu’enregistrés par la police.', v => dec(v)],
    ['policiers', 'Policiers', 'Pour 100 000 habitants. La gendarmerie est comptée, pas la police municipale.', cent],
    ['juges', 'Juges professionnels', 'Pour 100 000 habitants.', v => dec(v)],
    ['prison', 'Personnes en prison', 'Pour 100 000 habitants.', cent]]],
  ['immigration', 'Immigration', [
    ['nes', 'Habitants nés à l’étranger', 'Part de la population. Les personnes nées à l’étranger avec la nationalité du pays sont comptées aussi.', pc],
    ['sejour', 'Premiers titres de séjour', 'Titres de plus de trois mois donnés dans l’année à des personnes venues de hors d’Europe, pour 1 000 habitants. Les étudiants sont comptés.', v => dec(v)],
    ['asile', 'Demandes d’asile', 'Premières demandes déposées dans l’année, pour 1 000 habitants. Une demande n’est pas un accord.', v => dec(v)]]],
  ['ecole', 'École et jeunesse', [
    ['ecole', 'Dépense publique d’éducation', 'De la maternelle à l’université, comparée à la richesse produite.', pc],
    ['decrochage', 'Jeunes sortis tôt de l’école', 'Part des 18 à 24 ans sans diplôme du lycée et qui ne suivent plus de formation.', pc],
    ['jeunes', 'Chômage des jeunes', 'Part des 15 à 24 ans au chômage, parmi ceux qui travaillent ou cherchent un emploi.', pc],
    ['natalite', 'Enfants par femme', 'Le nombre moyen d’enfants qu’aurait une femme, si rien ne changeait.', v => dec(v, 2)]]],
  ['cadre', 'Logement, énergie, nature', [
    ['prixlog', 'Prix des logements depuis 2015', 'De combien le prix d’achat des logements a changé depuis 2015.', v => v < 0 ? `baisse de ${dec(-v, 0)}\u00a0%` : `${dec(v, 0)}\u00a0%`, v => v - 100],
    ['renouvelable', 'Énergie renouvelable', 'Part du soleil, du vent, de l’eau et du bois dans l’énergie consommée. Le nucléaire n’est pas compté.', pc],
    ['bio', 'Agriculture biologique', 'Part des terres agricoles cultivées en bio, ou en train de le devenir.', pc]]],
  ['politique', 'Politique', [['femmes', 'Femmes au Parlement', 'Part des sièges occupés par des femmes, Assemblée et Sénat réunis pour la France.', pc]]]];
const SUITE = { sante: [['#/sante', 'Médecins et maternités en France']], securite: [['#/prisons', 'Qui est en prison ?'], ['#/force', 'Usage de la force']], argent: [['#/depenses', 'Où va l’argent public ?'], ['#/economie', 'Dette, chômage, croissance']], vie: [['#/niches', 'Niches fiscales']], politique: [['#/portrait', 'Qui sont nos élus ?']], cadre: [['#/emissions', 'Émissions déclarées']] };
export async function voisins(o, p) {
  const encore = debut(o, 'La France et ses voisins'), X = await o.lire('voisins.json'), src = await o.releve(['voisins']); if (!encore()) return;
  const bloc = ([k, t, d, f, g = v => v]) => {
    const x = X[k]; if (!x) return ''; const m = x.V.EU27_2020?.[x.an], val = c => { const v = x.V[c]?.[x.an]; return v == null ? null : g(v, m); }, fr = val('FR'), ue = val('EU27_2020'); if (fr == null || k === 'richesse' && !m) return '';
    const tous = Object.keys(x.V).filter(c => c !== 'EU27_2020' && val(c) != null).sort((a, b) => val(b) - val(a)), ligne = c => [PAYS[c], val(c)], haut = Math.max(...tous.map(val)), ans = Object.entries(x.V.FR);
    return `<section class="act"><h3>${t}</h3><p class="etiq">${d} Année ${x.an}.</p>${barres(['FR', 'EU27_2020', 'DE', 'ES', 'IT'].filter(c => val(c) != null).map(ligne), f, 'Pays', haut)}<details><summary><b>Tous les pays de l’Union</b></summary>${barres(tous.map(ligne), f, 'Pays', haut)}</details>${k !== 'richesse' && ans.length > 3 ? `<details><summary><b>La France, année après année</b></summary>${barres(ans.map(([a, v]) => [a, g(v, m)]), f, 'Année')}</details>` : ''}</section>`;
  };
  const T = THEMES.find(t => t[0] === p.get('t')) || THEMES[0], n = THEMES.reduce((s, t) => s + t[2].filter(x => X[x[0]]).length, 0);
  o.poser(`<h1 tabindex="-1">La France et ses voisins</h1><p class="intro">${n} chiffres officiels, calculés de la même façon dans les pays de l’Union européenne. Choisis un sujet.</p>
    <nav class="sommaire" aria-label="Sujet"><ul>${THEMES.map(t => `<li><a href="#/voisins?t=${t[0]}"${t === T ? ' aria-current="true"' : ''}>${t[1]}</a></li>`).join('')}</ul></nav>
    <p class="avert">Un chiffre plus haut n’est ni bien ni mal en soi. Un pays qui prélève plus peut aussi payer davantage de soins, de retraites ou d’écoles.</p>
    <h2>${T[1]}</h2>${T[2].map(bloc).join('')}
    ${SUITE[T[0]] ? `<p class="actions">${SUITE[T[0]].map(([u, t]) => `<a class="bouton creux" href="${u}">${t}</a>`).join('')}</p>` : ''}
    <p class="note">${T[0] === 'securite' ? 'Les pays n’enregistrent pas tous les crimes de la même manière : un petit écart ne veut rien dire. ' : ''}Quand la moyenne européenne n’est pas publiée, elle n’apparaît pas.${T[0] === 'immigration' ? ' Les nombres pour 1 000 habitants sont calculés par Nexus, à partir de deux tableaux d’Eurostat.' : ''}</p><p class="src">Source : ${src}</p>`);
}

/* ---------- où va l'argent public ---------- */
const POSTES = [ // titre, explication, codes officiels ; la somme des groupes redonne le total
  ['Retraites', 'Pensions, réversion, et aide aux personnes âgées.', ['GF1002', 'GF1003']], ['Santé', 'Hôpital, médecins, médicaments.', ['GF07']], ['Éducation', 'De la maternelle à l’université, cantines comprises.', ['GF09']],
  ['Maladie et handicap', 'Arrêts maladie, pensions d’invalidité, allocation pour adultes handicapés.', ['GF1001']], ['Entreprises, emploi et agriculture', 'Aides et baisses d’impôt remboursées, énergie, formation, recherche appliquée.', ['GF04', '-GF0405']], ['Transports', 'Routes, trains, métros et bus.', ['GF0405']],
  ['Famille et enfants', 'Allocations familiales, crèches, aide à l’enfance.', ['GF1004']], ['Intérêts de la dette', 'Ce que coûtent les emprunts, sans le remboursement.', ['GF0107']], ['Défense', 'L’armée, et l’aide militaire à d’autres pays.', ['GF02']], ['Chômage', 'Les allocations versées aux chômeurs.', ['GF1005']],
  ['Fonctionnement des administrations', 'Gouvernement, Parlement, mairies, impôts, informatique, contribution à l’Union européenne et aide aux pays pauvres.', ['GF01', '-GF0107', '-GF0104']], ['Culture, sport et loisirs', 'Musées, stades, bibliothèques, audiovisuel public.', ['GF08']], ['Logement et rues', 'Aides au logement, aménagement, eau, éclairage.', ['GF06', 'GF1006']], ['Pauvreté', 'RSA, prime d’activité, hébergement d’urgence.', ['GF1007']],
  ['Environnement', 'Déchets, eaux usées, protection de la nature.', ['GF05']], ['Police et gendarmerie', 'Hors pompiers.', ['GF0301']], ['Recherche fondamentale', 'Les laboratoires publics.', ['GF0104']], ['Tribunaux', 'La justice, sans les prisons.', ['GF0303']], ['Pompiers et secours', '', ['GF0302']], ['Prisons', '', ['GF0304']]];
export const repartir = L => {
  const V = Object.fromEntries(L.map(([c, , v]) => [c, v])), T = V.TOTAL, R = POSTES.map(([t, d, C]) => [t, d, C.reduce((s, c) => s + (c[0] === '-' ? -(V[c.slice(1)] || 0) : V[c] || 0), 0)]);
  const reste = T - R.reduce((s, x) => s + x[2], 0); return [T, [...R.sort((a, b) => b[2] - a[2]), ['Autres dépenses', 'Ce qui n’entre dans aucune ligne au-dessus.', reste]]];
};
export async function depenses(o) {
  const encore = debut(o, 'Où va l’argent public ?'), D = await o.lire('depenses.json'), src = await o.releve(['voisins']); if (!encore()) return;
  const [T, R] = repartir(D.L), mille = v => v / T * 1000, e = v => `${dec(v, v < 10 ? 1 : 0)}\u00a0€`, F = D.L.filter(x => x[0].length === 4), sous = c => D.L.filter(x => x[0].length === 6 && x[0].startsWith(c) && x[2] > 50).sort((a, b) => b[2] - a[2]);
  o.poser(`<h1 tabindex="-1">Où va l’argent public ?</h1><p class="intro">En ${D.an}, l’État, la Sécurité sociale et les collectivités ont dépensé ${euros(T * 1e6)}. Voici à quoi servent 1\u00a0000\u00a0€ de cette somme.</p>
    <ul class="liste">${R.map(([t, d, v]) => `<li class="act"><p class="gp"><b>${t}</b><b>${e(mille(v))}</b></p><svg class="jauge" viewBox="0 0 100 4" preserveAspectRatio="none" aria-hidden="true"><rect width="${(v / R[0][2] * 100).toFixed(1)}" height="4"/></svg><p class="etiq">${d ? `${d} ` : ''}${euros(v * 1e6)} au total.</p></li>`).join('')}</ul>
    <p class="note">Une partie est payée par l’emprunt : ce ne sont pas 1\u00a0000\u00a0€ d’impôts. Les intitulés simples sont de Nexus, les montants sont ceux de la source.</p>
    <h2>Le détail officiel</h2>${F.map(([c, t, v]) => `<details><summary><b>${esc(t)}</b> <span>${euros(v * 1e6)}</span></summary><ul class="liste">${sous(c).map(x => `<li class="act"><p class="gp"><span>${esc(x[1].replace(/ n\.c\.a\.$/, ', autres dépenses').replace(/^R & D/, 'Recherche'))}</span><b>${euros(x[2] * 1e6)}</b></p></li>`).join('')}</ul></details>`).join('')}
    <p class="actions"><a class="bouton creux" href="#/voisins">Comparer avec les autres pays</a><a class="bouton creux" href="#/commune">Voir ma commune</a></p><p class="src">Source : ${src}</p>`);
}

/* ---------- lobbying par sujet ---------- */
const VOTE = { retraites: 'retraites', logement: 'logement', sante: 'médicaments', hopital: 'hôpital', tabac: 'tabac', alcool: 'alcool', pesticides: 'pesticides', pfas: 'perfluoroalkylées', agriculture: 'agricole', nucleaire: 'nucléaire', immigration: 'immigration', findevie: 'fin de vie', chomage: 'chômage', surveillance: 'vidéoprotection', plastique: 'plastique', presse: 'audiovisuel', animaux: 'animale' };
export async function sujets(o, p) {
  const k = p.get('s') || '', encore = debut(o, 'Qui fait du lobbying sur quoi ?'), D = await o.lire('lobbying-sujets.json'), src = await o.releve(['lobbying']), S = D.sujets.find(x => x[0] === k) || D.domaines.find(x => x[0] === k); if (!encore()) return;
  const ligne = ([i, t, n, m]) => `<li class="act"><p class="gp"><a href="#/sujets?s=${i}"><b>${esc(maj(t))}</b></a></p><p class="etiq">${nb(n)} actions, ${o.plusieurs(m, 'organisation', 'organisations')}</p></li>`;
  if (!S) return o.poser(`<h1 tabindex="-1">Qui fait du lobbying sur quoi ?</h1><p class="intro">Choisis un sujet : tu verras quelles organisations ont essayé d’influencer les décisions, et qui elles ont contacté.</p>
    <p>${nb(D.n)} actions ont été déclarées depuis 2017. Le lobbying est légal : la loi demande seulement de le déclarer.</p><h2>Par sujet</h2><ul class="liste deux-col">${[...D.sujets].sort((a, b) => a[1].localeCompare(b[1], 'fr')).map(ligne).join('')}</ul>
    <details><summary><b>Par domaine officiel</b> <span>${D.domaines.length} domaines</span></summary><ul class="liste deux-col">${D.domaines.map(ligne).join('')}</ul></details>
    <p class="note">Les sujets sont formés par Nexus à partir de mots trouvés dans les déclarations. Une action peut entrer dans plusieurs sujets. Les domaines, eux, sont cochés par les organisations.</p><p class="src">Source : ${src}</p>`);
  const X = await o.lire(`lobbying/${k}.json`), an = new Date().getFullYear(), n = Math.max(1, +p.get('p') || 1); if (!encore()) return;
  const A = X.ans.filter(x => +x[0] < an);
  o.poser(`<h1 tabindex="-1">Lobbying : ${esc(maj(X.t))}</h1><p class="etiq"><a href="#/sujets">Tous les sujets</a></p><p class="intro">${nb(S[2])} actions déclarées par ${o.plusieurs(X.nb, 'organisation', 'organisations')} depuis ${X.ans[0][0]}.</p>
    <h2>Qui a été contacté</h2>${barres(X.cibles, v => pc(v / S[2] * 100), 'Cible', S[2])}<p class="note">Part des actions qui visaient chaque groupe. Une action peut en viser plusieurs. Les noms des personnes contactées ne sont pas déclarés.</p>
    <h2>Les organisations les plus actives</h2><ul class="liste">${X.orgs.slice(0, 20).map(([i, t, v]) => `<li class="act"><p class="gp"><a href="${va(i)}">${esc(t)}</a><b>${o.plusieurs(v, 'action', 'actions')}</b></p></li>`).join('')}</ul>${X.orgs.length > 20 ? `<details><summary><b>Voir les suivantes</b></summary><ul class="liste">${X.orgs.slice(20).map(([i, t, v]) => `<li class="act"><p class="gp"><a href="${va(i)}">${esc(t)}</a><b>${nb(v)}</b></p></li>`).join('')}</ul></details>` : ''}
    <h2>Ce qu’elles demandaient récemment</h2><ul class="liste">${X.der.slice(0, 40).map(([a, t, i, m]) => `<li class="act"><p>${esc(maj(t.length > 25 && t === t.toUpperCase() ? t.toLowerCase() : t))}</p><p class="etiq"><a href="${va(i)}">${esc(m)}</a>, ${+a > an ? `période finissant en ${esc(a)}` : esc(a)}</p></li>`).join('')}</ul>
    ${A.length > 1 ? `<h2>Actions par année</h2>${barres(A, nb, 'Année')}<p class="note">L’année en cours manque : les organisations déclarent une fois par an, après coup.</p>` : ''}
    ${VOTE[k] ? `<p class="actions"><a class="bouton creux" href="#/votes?q=${encodeURIComponent(VOTE[k])}">Voir les votes sur ce sujet</a></p><p class="note">Une action de lobbying et un vote sur le même sujet ne prouvent pas que l’une a causé l’autre.</p>` : ''}
    <p class="src">${X.mots ? 'Sujet formé par Nexus à partir des mots écrits dans les déclarations. ' : ''}Source : ${src}</p>`);
}
