// Vie publique : présidentielle, usage de la force, affirmations vérifiées. Chargé à la demande.
import { esc, lien, nb, jour, euros, ligne, barres } from './outils.js';
import { fiche, norm } from './donnees.js';
const $ = s => document.querySelector(s), va = id => '#/fiche/' + encodeURIComponent(id), pct = v => v.toLocaleString('fr-FR', { maximumFractionDigits: 2 }) + ' %', cadre = t => `<div class="cadre" tabindex="0" role="region" aria-label="Tableau">${t}</div>`;
const mois = d => d.length > 7 ? jour(d) : jour(d + '-01').replace(/^1er /, '');

/* ---------- présidentielle ---------- */
export async function presidentielle(o, p) {
  o.poser('<h1 tabindex="-1">Présidentielle 2027</h1><p class="squelette">Chargement…</p>');
  const encore = o.actuel(), D = await o.lire('presidentielle.json'), [src, srcS] = [await o.releve(['presidentielle']), await o.releve(['sondages'])]; if (!encore()) return;
  const T = D.candidats.filter(c => c[2] === 'declaree'), E = D.candidats.filter(c => c[2] !== 'declaree'), auj = new Date().toISOString().slice(0, 10), a = p.get('c1') || '', b = p.get('c2') || '', C = D.calendrier;
  const rang = c => `<li class="act"><p><a href="${va(c[0])}"><b>${esc(c[1])}</b></a></p><p class="etiq">${esc(c[3] || 'Parti non indiqué')}</p><p class="etiq">${D.recents ? `Testé dans ${nb(c[5])} des ${nb(D.recents)} sondages lus depuis un an. ` : ''}<a href="${lien(c[4])}" rel="noopener">Source de la candidature</a></p></li>`;
  const choix = (n, v, autre) => `<select name="${n}"><option value="">Choisir</option>${D.candidats.map(c => `<option value="${esc(c[0])}"${c[0] === v ? ' selected' : ''}${c[0] === autre ? ' disabled' : ''}>${esc(c[1])}</option>`).join('')}</select>`;
  o.poser(`<h1 tabindex="-1">Présidentielle 2027</h1><p class="intro">Qui se présente, avec les mêmes informations pour tous, dans l’ordre alphabétique. Aucune moyenne de sondages, aucune prévision.</p>
    <p class="avert">Aucune candidature n’est encore officielle. Le Conseil constitutionnel publie la liste après contrôle des 500 parrainages, ${C.liste ? `au plus tard vers le ${jour(C.liste)}` : 'en mars 2027'}.</p>${C.changement ? `<p>${esc(C.changement.t)} <a href="${lien(C.changement.url)}" rel="noopener">${esc(C.changement.editeur)}</a></p>` : ''}
    <h2>Calendrier</h2><ol class="chrono">${C.dates.map(d => `<li${d[0] < auj ? ' class="passe"' : ''}><b>${mois(d[0])}</b>${esc(d[1])}</li>`).join('')}</ol><p class="src">Source : <a href="${lien(C.source.url)}" rel="noopener">${esc(C.source.editeur)}, ${esc(C.source.titre)}</a></p>
    <h2>Comparer deux candidats</h2><form class="filtres" data-filtres><label>Premier${choix('c1', a, b)}</label><label>Second${choix('c2', b, a)}</label></form><div id="cmp" aria-live="polite">${a || b ? '<p class="squelette">Chargement…</p>' : ''}</div>
    <h2>Candidatures déclarées <span class="note">${T.length}</span></h2><ul class="liste">${T.map(rang).join('')}</ul>
    <h2>Candidatures évoquées, sans annonce <span class="note">${E.length}</span></h2><ul class="liste">${E.map(rang).join('')}</ul>
    ${D.autres.length ? `<h2>Testés dans un sondage, sans candidature connue</h2><p>${D.autres.map(x => `${x[0] ? `<a href="${va(x[0])}">${esc(x[1])}</a>` : esc(x[1])} (${nb(x[2])})`).join(', ')}.</p><p class="note">Entre parenthèses : nombre de sondages lus depuis un an où le nom est proposé. Un institut peut tester une personne qui n’a rien annoncé.</p>` : ''}
    <p class="src">Candidatures : ${src}, liste arrêtée au ${jour(D.maj)}. Sondages : ${srcS}. <a href="#/sondages">Voir les sondages et leurs questions</a></p>
    <h2 id="a2022">Résultats et comptes de 2022</h2>${cadre(`<table class="empile"><thead><tr><th>Candidat</th><th class="num">Premier tour</th><th class="num">Second tour</th>${D.colonnes.map(c => `<th class="num">${esc(c)}</th>`).join('')}</tr></thead><tbody>${D.resultats2022.map(r => `<tr><td data-l="Candidat"><a href="${va(r[0])}">${esc(r[1])}</a></td><td class="num" data-l="Premier tour">${pct(r[2][1])}</td><td class="num" data-l="Second tour">${r[3] ? pct(r[3][1]) : '–'}</td>${(r[4] || [null, null, null]).map((v, i) => `<td class="num" data-l="${esc(D.colonnes[i])}">${v === null ? '–' : euros(v)}</td>`).join('')}</tr>`).join('')}</tbody></table>`)}
    <p class="src">Résultats : ministère de l’Intérieur, sur data.gouv.fr. Comptes : <a href="${lien(D.source_comptes.url)}" rel="noopener">${esc(D.source_comptes.editeur)}, ${esc(D.source_comptes.titre)}</a>. Le remboursement est plafonné et dépend du seuil de 5 % des voix.</p>`);
  if (p.get('a') === '2022') $('#a2022')?.scrollIntoView();
  if (a || b) {
    const F = (await Promise.all([a, b].filter(Boolean).map(fiche))).filter(Boolean); if (!encore()) return;
    const n = (f, k, s = 0) => (f.r || []).filter(r => r[0] === k && r[1] === s).length, an = f => { const M = f.mandats || []; return M.length ? `${M.length}, depuis ${M.map(m => m[2]).filter(Boolean).sort()[0]?.slice(0, 4) || 'une date inconnue'}` : 'Aucun dans les registres suivis'; };
    const L = [['Parti ou mouvement', f => esc(f.cand?.[1] || '–')], ['Situation', f => f.cand ? (f.cand[0] === 'declaree' ? 'Candidature déclarée' : 'Candidature évoquée') : '–'], ['Mandats nationaux et européens', an], ['Fonctions au gouvernement', f => nb(n(f, 'gouvernement'))], ['Votes à l’Assemblée', f => f.votes ? `${nb(f.votes.reduce((s, v) => s + v[1], 0))}, dont ${nb(f.votes.reduce((s, v) => s + v[2], 0))} différents du groupe` : 'Aucun depuis 2012'], ['Déclarations d’intérêts publiées', f => f.di ? nb(f.di[0]) : 'Aucune trouvée'],
      ['Parrainages reçus de parlementaires', f => nb(n(f, 'parrainage', 1))], ['Résultat en 2022', f => f.pr22 ? pct(f.pr22[0][1]) + (f.pr22[1] ? `, puis ${pct(f.pr22[1][1])}` : '') : 'Non candidat'], ['Dépenses de campagne en 2022', f => f.pr22?.[2] ? euros(f.pr22[2][1]) : '–'], ['Sondages où le nom est testé, depuis 2016', f => nb(f.tst?.[0] || 0)], ['Dossiers sur Nexus', f => nb(n(f, 'dossier'))], ['Affirmations vérifiées', f => nb(f.verif?.length || 0)], ['Déclarations publiques sur ses engagements', f => f.dits ? f.dits.map(d => esc(d.sujet)).join(', ') : 'Aucune relevée']];
    $('#cmp').innerHTML = cadre(`<table class="compare"><thead><tr><th>Information</th>${F.map(f => `<th><a href="${va(f.id)}">${esc(f.n)}</a></th>`).join('')}</tr></thead><tbody>${L.map(([t, g]) => `<tr><th scope="row">${t}</th>${F.map(f => `<td>${g(f)}</td>`).join('')}</tr>`).join('')}</tbody></table>`) + '<p class="note">Une case vide veut dire « absent des sources suivies », jamais « caché ». Chaque chiffre est détaillé, avec sa source, sur la fiche de la personne.</p>';
  }
}

/* ---------- usage de la force ---------- */
const NATURE = { officiel: 'Chiffre officiel', media: 'Décompte d’un média', asso: 'Témoignages reçus par une association', etude: 'Étude ou commentaire', justice: 'Décision de justice' };
export async function force(o, p) {
  o.poser('<h1 tabindex="-1">Violences policières et usage de la force</h1><p class="squelette">Chargement…</p>');
  const encore = o.actuel(), D = await o.lire('usage-force.json'); if (!encore()) return;
  const ap = s => (s || []).map(n => ` <a class="ap" href="#s${n}" data-source="${n}" aria-label="Source ${n}">${n}</a>`).join(''), para = b => `<p>${esc(b.t)}${ap(b.s)}</p>`;
  const serie = s => `<section class="serie"><h3>${esc(s.titre)}</h3><p>${esc(s.dit)}${ap(s.s)}</p>${barres(s.donnees)}<p class="note">${esc(s.quoi)}${s.note ? ' ' + esc(s.note) : ''}</p></section>`;
  const constats = L => `<ul class="constats">${L.map(c => `<li><b>${nb(c.n)}</b><p>${esc(c.quoi)}.${ap(c.s)}</p><span class="nature n-${c.nature}">${NATURE[c.nature]}</span></li>`).join('')}</ul>`;
  const table = t => `<h3>${esc(t.titre)}</h3>${cadre(`<table><thead><tr>${t.colonnes.map((c, i) => `<th${i ? ' class="num"' : ''}>${esc(c)}</th>`).join('')}</tr></thead><tbody>${t.lignes.map(l => `<tr>${l.map((v, i) => `<td${i ? ' class="num"' : ''}>${v === null ? 'non publié' : i ? nb(v) : esc(v)}</td>`).join('')}</tr>`).join('')}</tbody></table>`)}<p class="note">${esc(t.note)}${ap(t.s)}</p>`;
  o.poser(`<article class="force"><h1 tabindex="-1">Violences policières et usage de la force</h1><p class="intro">Les chiffres officiels et les décomptes indépendants, côte à côte, avec ce que chacun compte et ce que la justice a décidé.</p>
    <div class="avert">${D.cadre.map(para).join('')}</div><p><a href="#/libertes?l=legitime-defense">La loi sur la légitime défense des policiers et des gendarmes, votée en 2026</a></p>
    <nav class="sommaire" aria-label="Sur cette page"><ul>${D.parties.map(x => `<li><a href="#/force?p=${x.cle}">${esc(x.titre)}</a></li>`).join('')}</ul></nav>
    ${D.parties.map(x => `<section id="f-${x.cle}"><h2 tabindex="-1">${esc(x.titre)}</h2>${(x.texte || []).map(para).join('')}${x.series ? `<div class="series">${x.series.map(serie).join('')}</div>` : ''}${x.tableau ? table(x.tableau) : ''}${x.constats ? constats(x.constats) : ''}${x.decisions ? `<ol class="chrono">${x.decisions.map(d => `<li><b>${jour(d.d)}</b><strong>${esc(d.nom)}</strong> : ${esc(d.issue.toLowerCase())}. ${esc(d.t)}${ap(d.s)}</li>`).join('')}</ol>` : ''}</section>`).join('')}
    <h2>Limites</h2><ul>${D.limites.map(l => `<li>${esc(l)}</li>`).join('')}</ul>
    <h2>Sources</h2><ol class="sources">${D.sources.map(s => `<li id="s${s.n}" value="${s.n}"><a href="${lien(s.url)}" rel="noopener">${esc(s.titre)}</a>. ${esc(s.editeur)}${s.date ? `, ${s.date.length > 4 ? mois(s.date) : s.date}` : ''}. ${NATURE[s.nature]}${s.lecture ? `, ${esc(s.lecture)}` : ''}. Consultée le ${jour(s.consulte_le)}.</li>`).join('')}</ol>
    <p class="src">Page vérifiée le ${jour(D.verifie_le)}. Rédaction assistée par une intelligence artificielle${D.relu ? ', relue par une personne' : ', pas encore relue par une personne'}.</p></article>`);
  const but = p.get('p') && document.getElementById('f-' + p.get('p')); if (but) requestAnimationFrame(() => { but.scrollIntoView(); $('h2', but); but.querySelector('h2').focus({ preventScroll: true }); });
}

/* ---------- affirmations vérifiées ---------- */
export async function verifications(o, p) {
  o.poser('<h1 tabindex="-1">Affirmations vérifiées</h1><p class="squelette">Chargement…</p>');
  const encore = o.actuel(), D = await o.lire('verifications.json'), src = await o.releve(['verifications']); if (!encore()) return;
  const q = p.get('q') || '', v = p.get('v') || '', o1 = p.get('o') || 'nom', V = [...new Set(D.lignes.map(l => l[3]))].sort((a, b) => a.localeCompare(b, 'fr')), G = new Map();
  for (const l of D.lignes) if (l[0]) { if (!G.has(l[0])) G.set(l[0], []); G.get(l[0]).push(l); }
  const T = [...G].map(([i, L]) => [i, D.noms[i], L.length, L.filter(l => /^(plutôt )?(faux|fausse)|trompeu/i.test(l[3])).length]).sort((a, b) => (o1 === 'nombre' ? b[2] - a[2] : 0) || norm(a[1].split(' ').slice(1).join(' ')).localeCompare(norm(b[1].split(' ').slice(1).join(' '))));
  const L = D.lignes.filter(l => (!v || l[3] === v) && (!q || norm(l[1] + ' ' + l[2]).includes(norm(q))));
  o.poser(`<h1 tabindex="-1">Affirmations vérifiées</h1><p class="intro">Ce que des médias ont vérifié, qui l’a dit et leur verdict. Nexus ne juge pas : il renvoie à l’article.</p>
    <p class="avert">Être souvent vérifié ne veut pas dire mentir souvent : une personne très connue l’est plus que les autres. Seule la rubrique de franceinfo publie ses verdicts dans un format que le site peut lire.</p>
    ${T.length ? `<h2>Par personne ou parti</h2><form class="filtres" data-filtres><input type="hidden" name="q" value="${esc(q)}"><input type="hidden" name="v" value="${esc(v)}"><label>Trier par<select name="o"><option value="nom"${o1 === 'nom' ? ' selected' : ''}>Nom</option><option value="nombre"${o1 === 'nombre' ? ' selected' : ''}>Nombre de vérifications</option></select></label></form>${cadre(`<table><thead><tr><th>Auteur de l’affirmation</th><th class="num">Vérifiées</th><th class="num">Dont fausses</th></tr></thead><tbody>${T.map(t => `<tr><td><a href="${va(t[0])}">${esc(t[1])}</a></td><td class="num">${nb(t[2])}</td><td class="num">${nb(t[3])}</td></tr>`).join('')}</tbody></table>`)}<p class="note">« Fausses » réunit les verdicts « faux », « plutôt faux » et « trompeur ». La part n’est affichée en pourcentage qu’à partir de dix vérifications${T.some(t => t[2] > 9) ? ' : ' + T.filter(t => t[2] > 9).map(t => `${esc(t[1])}, ${Math.round(t[3] / t[2] * 100)} %`).join(' ; ') : '. Aucune personne n’atteint encore ce seuil'}.</p>` : ''}
    <h2>Toutes les vérifications</h2><form class="filtres" data-filtres><input type="hidden" name="o" value="${esc(o1)}"><label>Personne ou sujet<input class="texte" name="q" value="${esc(q)}" autocomplete="off"></label><label>Verdict<select name="v"><option value="">Tous</option>${V.map(x => `<option${x === v ? ' selected' : ''}>${esc(x)}</option>`).join('')}</select></label></form>
    <p class="note" role="status">${o.plusieurs(L.length, 'vérification', 'vérifications')}</p><ul class="liste">${L.slice(0, 200).map(l => `<li class="act"><p>« ${esc(l[2])} »</p><p class="etiq">${l[0] ? `<a href="${va(l[0])}">${esc(l[1])}</a>` : esc(l[1])}${l[7] ? `, ${jour(l[7])}` : ''}</p><p class="etiq"><b>${esc(l[3])}</b>, selon ${esc(l[4])}. <a href="${lien(l[6])}" rel="noopener">Lire la vérification du ${jour(l[5])}</a></p></li>`).join('')}</ul>
    <p class="src">Source : ${src}. Une affirmation est rattachée à une fiche seulement si le média nomme son auteur et si ce nom est unique dans le registre.</p>`);
}

/* ---------- décisions des autorités ---------- */
const AUT = { adlc: ['Autorité de la concurrence', 'concurrence'], amf: ['Autorité des marchés financiers', 'amf'], acpr: ['Banques et assurances', 'acpr'], cjip: ['Conventions judiciaires', 'cjip'], cnil: ['CNIL', 'cnil'] };
export async function autorites(o, p) {
  o.poser('<h1 tabindex="-1">Décisions des autorités</h1><p class="squelette">Chargement…</p>');
  const encore = o.actuel(), D = await o.lire('autorites.json'), a = AUT[p.get('a')] ? p.get('a') : 'adlc', q = p.get('q') || '', src = await o.releve([AUT[a][1]]); if (!encore()) return;
  const onglets = `<nav class="sommaire" aria-label="Autorité"><ul>${Object.entries(AUT).map(([k, v]) => `<li><a href="#/autorites?a=${k}"${k === a ? ' aria-current="true"' : ''}>${v[0]}</a></li>`).join('')}</ul></nav>`;
  const filtre = `<form class="filtres" data-filtres><input type="hidden" name="a" value="${a}"><label>${a === 'cnil' ? 'Activité ou manquement' : 'Entreprise ou sujet'}<input class="texte" name="q" value="${esc(q)}" autocomplete="off"></label></form>`;
  const TEXTE = { adlc: 'Ententes et abus sanctionnés par l’Autorité de la concurrence depuis 2009. Un recours a pu changer la sanction : ouvre la décision pour voir la suite connue.', amf: 'Décisions de la commission des sanctions depuis 2020. Seules les sociétés sont nommées. Les décisions qui ne visent que des particuliers ne sont pas reprises.', acpr: 'Sanctions contre des banques, des assureurs et des sociétés de paiement, décidées par l’Autorité de contrôle prudentiel et de résolution. Seuls les communiqués qui nomment un organisme sont repris.', cjip: 'Accords signés par des entreprises avec le parquet national financier. L’entreprise paie une amende et les poursuites s’arrêtent. Ce n’est pas une condamnation.', cnil: 'Sanctions pour non-respect des données personnelles. La CNIL décrit souvent l’organisme sans le nommer : Nexus ne cherche pas à l’identifier.' };
  let corps;
  if (a === 'cnil') {
    if (!D.cnil) corps = '<p>Source momentanément indisponible.</p>';
    else { const L = D.cnil.decisions.filter(d => !q || norm(d[1] + ' ' + d[2].join(' ')).includes(norm(q)));
      corps = `<h2>Amendes par année</h2>${barres(D.cnil.annees, euros)}<p class="note">Totaux publiés par la CNIL, avant recours éventuels.</p><h2>Décisions</h2>${filtre}<p class="note" role="status">${o.plusieurs(L.length, 'décision', 'décisions')}</p><ul class="liste">${L.slice(0, 120).map(d => `<li class="act"><p>${esc(d[1])}</p><p class="etiq"><b>${jour(d[0])}</b>. ${esc(d[3])}${d[6] ? '. Procédure simplifiée' : ''}</p><p class="etiq">${d[2].map(esc).join(' ; ')}</p>${d[5] ? `<p class="etiq"><a href="${lien(d[5])}" rel="noopener">Lire la délibération</a></p>` : ''}</li>`).join('')}</ul>${L.length > 120 ? '<p class="note">Les 120 plus récentes sont affichées. Ajoute un mot pour préciser.</p>' : ''}`; }
  } else {
    const L = D.decisions.filter(d => d[2] === a && (!q || norm(d[1] + ' ' + d[6].map(x => x[1]).join(' ')).includes(norm(q)))), total = L.reduce((n, d) => n + d[4], 0);
    corps = `${filtre}<p class="note" role="status">${o.plusieurs(L.length, 'décision', 'décisions')}${a === 'adlc' && total ? `, ${euros(total)} au total avant recours` : ''}</p><ul class="liste">${L.map(d => `<li class="act"><p><a href="${va(d[0])}">${esc(d[1].replace(/^Convention judiciaire : /, ''))}</a></p><p class="etiq">${d[3] ? `<b>${jour(d[3])}</b>. ` : ''}${d[4] ? euros(d[4]) : a === 'adlc' ? '' : 'Montant à lire dans le document'}${d[5] ? '. Recours signalé' : ''}</p><p class="etiq">${d[7].map(l => `<a href="${lien(l[1])}" rel="noopener">${esc(l[0])}</a>`).join(', ')}</p></li>`).join('')}</ul>`;
  }
  o.poser(`<h1 tabindex="-1">Décisions des autorités</h1><p class="intro">${TEXTE[a]}</p>${onglets}${corps}<p class="src">Source : ${src}. La répression des fraudes (DGCCRF) refuse la lecture automatique de son site : ses décisions ne sont pas encore reprises.</p>`);
}

/* ---------- ce que le site couvre ---------- */
export async function indicateurs(o) {
  const D = await o.lire('indicateurs.json').catch(() => null); if (!D) return '';
  const T = (titre, a, b, L) => `<h3>${titre}</h3>${cadre(`<table><thead><tr><th>${a}</th><th class="num">${b}</th></tr></thead><tbody>${L.map(l => `<tr><td>${esc(l[0])}</td><td class="num">${typeof l[1] === 'number' ? nb(l[1]) : esc(l[1])}</td></tr>`).join('')}</tbody></table>`)}`;
  const absents = ['Gouvernements d’Emmanuel Macron', 'Horizons', 'La France insoumise', 'Les Écologistes', 'MoDem et UDF', 'Parti communiste', 'Parti socialiste', 'Rassemblement national', 'Reconquête', 'UMP et Les Républicains', 'Debout la France', 'Lutte ouvrière', 'Nouveau Parti anticapitaliste', 'UDI'].filter(x => !D.formations.some(f => f[0] === x));
  const vieux = D.verifies.filter(v => (Date.now() - new Date(v[1])) / 864e5 > (/cours|appel|contest|annonc/.test(v[2]) ? 30 : 183)), dm = D.durees.map(d => d[0]).sort((a, b) => a - b), med = dm.length ? dm[dm.length >> 1] : 0;
  return `<h2>Ce que Nexus couvre, et ce qu’il couvre mal</h2><p>Un parti ou un média plus présent peut simplement être plus ancien, plus grand ou plus documenté. Ces chiffres servent à repérer nos propres déséquilibres.</p>
    ${T('Contrôle des dossiers', 'Mesure', 'Nombre', [['Dossiers publiés', D.dossiers], ['Affirmations, toutes avec une source', D.affirmations], ['Sources citées', D.sources], ['Dont sources officielles ou judiciaires', D.primaires], ['Dossiers relus par une personne', D.relus], ['Dossiers à revérifier', vieux.length], ['Corrections publiées', D.corrections]])}
    ${vieux.length ? `<p class="note">À revérifier : ${vieux.map(v => `<a href="${va(v[3])}">${esc(v[0])}</a>`).join(', ')}.</p>` : ''}
    ${T('Dossiers par formation politique concernée', 'Formation', 'Dossiers', D.formations)}<p class="note">Un dossier compte aussi quand il se termine par une relaxe ou sans mise en examen. ${absents.length ? `Sans dossier à ce jour : ${absents.join(', ')}. C’est une lacune de Nexus, pas une information sur ces partis.` : ''}</p>
    ${T('Dossiers par domaine', 'Domaine', 'Dossiers', D.domaines)}${T('Étapes de procédure, par acteur', 'Étape', 'Acteurs', D.etapes)}${T('Médias et analyses cités', 'Éditeur', 'Citations', D.medias)}
    <h3>Temps de la justice</h3><p>Dans les ${nb(D.durees.length)} dossiers qui ont au moins deux dates, il s’écoule ${med.toLocaleString('fr-FR')} ans, en valeur médiane, entre la première date connue et la dernière décision. Cet échantillon est petit et n’est pas représentatif de la justice en général.</p>
    <h3>Entre public et privé</h3><p>${nb(D.dirigeants[0])} élus en fonction sur ${nb(D.dirigeants[1])} ont au moins une fonction de direction au registre des entreprises, sociétés publiques locales comprises. C’est légal et ne dit rien d’un conflit d’intérêts.</p>
    <p class="note">${nb(D.campagnes[0])} comptes de campagne sont rattachés à ${nb(D.campagnes[1])} personnes.</p>`;
}
