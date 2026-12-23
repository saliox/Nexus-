// Ce que chaque élu a déclaré, demandé ou distribué : intérêts, réserve parlementaire, questions, présence, mandats locaux. Chargé à la demande.
import { esc, lien, nb, jour, euros, barres } from './outils.js';
import { norm, part } from './donnees.js';
const va = id => '#/fiche/' + encodeURIComponent(id), cadre = t => `<div class="cadre" tabindex="0" role="region" aria-label="Tableau">${t}</div>`, an = d => (d || '').slice(0, 4), maj = s => s ? s[0].toUpperCase() + s.slice(1) : '', pct = (a, b) => Math.round(a / b * 100);
const suite = (L, n, f, quoi) => `<ul class="liste">${L.slice(0, n).map(f).join('')}</ul>${L.length > n ? `<details><summary><b>${quoi} (${nb(L.length - n)})</b></summary><ul class="liste">${L.slice(n).map(f).join('')}</ul></details>` : ''}`;
const quand = (a, b) => a || b ? [a && (b ? an(a) : `depuis ${an(a)}`), b && (an(a) === an(b) ? '' : an(b))].filter(Boolean).join('–') : '';
const revenu = s => s?.[0]?.length ? (d => `${euros(d[1])} ${s[1] ? s[1].toLowerCase() : ''} en ${d[0]}`.replace('  ', ' '))(s[0].filter(x => x[1]).at(-1) || s[0].at(-1)) : '';
const poste = x => `<li class="act"><p><b>${esc(maj(x[0] || x[1]))}</b></p><p class="etiq">${[x[0] && x[1] ? esc(x[1]) : '', quand(x[2], x[3]), revenu(x[4])].filter(Boolean).map(maj).join('. ')}</p></li>`;

/* ---------- blocs d'une fiche ---------- */
export const blocs = {
  async itv(o, f, z) {
    const d = (await o.lire(`interets/${part(f.id)}.json`))[f.id], enCours = d.dir.filter(x => !x[3]), passe = d.dir.filter(x => x[3]), S = [];
    if (d.pf.length) S.push(`<h3>Actions et parts de sociétés</h3>${suite(d.pf, 6, x => `<li class="act"><p class="gp"><span>${esc(x[0])}</span><b>${x[1] ? euros(x[1]) : 'Montant non précisé'}</b></p>${x[2] || x[3] ? `<p class="etiq">${[x[3] ? `${nb(x[3])} part${x[3] > 1 ? 's' : ''}` : '', x[2] && +x[2].replace(',', '.') ? `${x[2].replace('.', ',')} % du capital` : ''].filter(Boolean).join(', ')}</p>` : ''}</li>`, 'Voir les autres')}`);
    if (enCours.length) S.push(`<h3>Fonctions de direction, en cours à cette date</h3>${suite(enCours, 4, poste, 'Voir les autres')}`);
    if (d.pro.length || d.cons.length) S.push(`<h3>Travail avant et pendant le mandat</h3>${suite([...d.cons.map(x => [x[0], x[1] ? `Conseil : ${x[1]}` : 'Activité de conseil', ...x.slice(2)]), ...d.pro], 5, poste, 'Voir les autres')}`);
    if (d.ben.length) S.push(`<h3>Bénévolat déclaré</h3>${suite(d.ben, 4, x => `<li class="act"><p>${esc(x[0])}</p>${x[1] ? `<p class="etiq">${esc(x[1])}</p>` : ''}</li>`, 'Voir les autres')}`);
    if (passe.length) S.push(`<details><summary><b>Anciennes fonctions de direction (${passe.length})</b></summary><ul class="liste">${passe.map(poste).join('')}</ul></details>`);
    if (d.man.length) S.push(`<details><summary><b>Mandats et indemnités déclarés (${d.man.length})</b></summary><ul class="liste">${d.man.map(x => `<li class="act"><p><b>${esc(maj(x[0]))}</b></p><p class="etiq">${quand(x[2], x[3])}${x[4]?.[0]?.length ? `. ${x[4][0].map(y => `${y[0]} : ${euros(y[1])}`).join(', ')}${x[4][1] ? ` (${x[4][1].toLowerCase()})` : ''}` : ''}</p></li>`).join('')}</ul></details>`);
    z.innerHTML = `<p class="note">Déposé le ${jour(d.depot)}${d.type ? ` comme ${esc(d.type.toLowerCase())}` : ''}. Rempli par l’élu lui-même. Détenir des actions ou travailler est légal si c’est déclaré.</p>${S.join('') || '<p>Aucune société, aucune activité ni fonction déclarée dans les rubriques reprises ici.</p>'}<p class="note">Nexus ne reprend pas le conjoint, les collaborateurs, le patrimoine, les sociétés civiles, ni les engagements religieux ou syndicaux.</p>`;
  },
  async res(o, f, z) {
    const R = f.res, T = R.reduce((s, x) => s + x[1], 0);
    z.innerHTML = `<p>${euros(T)} attribués à sa demande entre ${R[0][0]} et ${R.at(-1)[0]}, en ${nb(R.reduce((s, x) => s + x[2], 0))} subventions.</p>${R.length > 1 ? barres(R.map(x => [x[0], x[1]]), euros) : ''}<p class="note">Chaque parlementaire choisissait des associations et des communes à aider avec l’argent de l’État. C’était légal. La loi a supprimé cette réserve en 2017.</p><p class="actions"><button class="bouton creux" type="button">Voir les bénéficiaires</button></p>`;
    z.querySelector('button').addEventListener('click', async e => {
      e.target.disabled = true; const L = (await o.lire(`reserve/${part(f.id)}.json`))[f.id], b = document.createElement('div'); let n = 20;
      b.innerHTML = '<div class="filtres"><label>Bénéficiaire ou objet<input class="texte" autocomplete="off" placeholder="école, football, commune…"></label></div><p class="note" role="status"></p><ul class="liste"></ul><button class="lien" type="button" hidden>Afficher la suite</button>'; e.target.parentNode.replaceWith(b);
      const [champ, st, ul, bt] = ['input', '[role=status]', 'ul', 'button'].map(s => b.querySelector(s)), voir = () => { const m = norm(champ.value).split(' ').filter(Boolean), V = L.filter(x => m.every(w => norm(`${x[1]} ${x[2]}`).includes(w))); st.textContent = `${o.plusieurs(V.length, 'subvention', 'subventions')}, ${euros(V.reduce((s, x) => s + x[3], 0))}`; ul.innerHTML = V.slice(0, n).map(x => `<li class="act"><p class="gp"><span>${esc(x[1])}</span><b>${euros(x[3])}</b></p><p class="etiq">${x[0]}${x[2] ? `. ${esc(x[2])}` : ''}</p></li>`).join(''); bt.hidden = V.length <= n; };
      champ.addEventListener('input', () => { n = 20; voir(); }); bt.addEventListener('click', () => { n += 60; voir(); }); voir(); champ.focus();
    });
  },
  async qst(o, f, z) {
    const [qe, qg, rep, th, dup] = f.qst, lireQ = async () => (await o.lire(`questions/${part(f.id)}.json`))[f.id], li = x => `<li class="act"><p><a href="${ADR(x[0])}" rel="noopener">${esc(maj(x[2]) || 'Question')}</a></p><p class="etiq">${[jour(x[1]), esc(x[4]), /QG/.test(x[0]) ? 'orale' : x[5] ? 'réponse publiée' : 'sans réponse publiée', x[6] ? `<b>Même texte déposé par ${x[6]} députés</b>` : ''].filter(Boolean).map(maj).join('. ')}</p></li>`;
    const L = await lireQ();
    z.innerHTML = `<p>${[qe ? `${o.plusieurs(qe, 'question écrite', 'questions écrites')}, ${pct(rep, qe)} % avec une réponse publiée` : '', qg ? o.plusieurs(qg, 'question orale au gouvernement', 'questions orales au gouvernement') : ''].filter(Boolean).join('. ')}. Depuis 2022.</p>${th.length ? `<p class="etiq">Sujets les plus fréquents : ${th.map(x => `${esc(x[0])} (${x[1]})`).join(', ')}</p>` : ''}${dup ? `<p class="etiq">${o.plusieurs(dup, 'question écrite a', 'questions écrites ont')} le même texte que celle d’un autre député. <a href="#/questions">Ce que cela veut dire</a></p>` : ''}${suite(L.slice(0, 60), 5, li, 'Voir les précédentes')}${L.length > 60 ? `<p class="note">Seules les 60 plus récentes sont listées ici.</p>` : ''}`;
  },
  async pre(o, f, z) {
    z.innerHTML = `${cadre(`<table><thead><tr><th>Législature</th><th class="num">Présent</th><th class="num">Excusé</th><th class="num">Absent</th></tr></thead><tbody>${f.pre.map(([l, p, e, a]) => `<tr><td>${l}e</td><td class="num">${nb(p)} (${pct(p, p + e + a)} %)</td><td class="num">${nb(e)}</td><td class="num">${nb(a)}</td></tr>`).join('')}</tbody></table>`)}<p class="note">Réunions de commission où l’Assemblée publie la présence. « Excusé » veut dire que l’absence a été signalée. Une autre réunion, un vote ou une mission peut tomber au même moment : ce chiffre ne mesure pas le travail d’un député.</p>`;
  }
};
const ADR = u => lien(`https://www.assemblee-nationale.fr/dyn/${u.match(/L(\d+)Q/)?.[1] || 17}/questions/${u}`);
export const TITRES = { itv: ['Intérêts déclarés', 'interets', '#/interets', 'Tous les élus'], res: ['Réserve parlementaire, 2013 à 2017', 'reserve', '#/reserve', 'Tous les élus'], qst: ['Questions au gouvernement', 'questions', '#/questions', 'Questions identiques'], pre: ['Présence en commission', 'agenda', '', ''] };

/* ---------- pages ---------- */
const debut = (o, t) => { o.poser(`<h1 tabindex="-1">${t}</h1><p class="squelette">Chargement…</p>`); return o.actuel(); };
const pages = (o, L, n, PAR, url) => `<nav class="actions" aria-label="Pages">${n > 1 ? `<a class="bouton creux" href="${url({ p: n - 1 })}">Page précédente</a>` : ''}${n * PAR < L.length ? `<a class="bouton creux" href="${url({ p: n + 1 })}">Page suivante</a>` : ''}</nav>`;
const compte = (o, L, n, PAR, un, des) => `<p class="note" role="status">${o.plusieurs(L.length, un, des)}${L.length > PAR ? `, page ${n} sur ${Math.ceil(L.length / PAR)}` : ''}</p>`;

export async function interets(o, p) {
  const encore = debut(o, 'Intérêts déclarés'), D = await o.lire('interets.json'), src = await o.releve(['interets']); if (!encore()) return;
  const q = p.get('q') || '', n = Math.max(1, +p.get('p') || 1), PAR = 40, m = norm(q).split(' ').filter(Boolean), L = D.elus.filter(x => m.every(w => norm(x[1]).includes(w))), url = x => '#/interets?' + new URLSearchParams({ q, ...x });
  o.poser(`<h1 tabindex="-1">Intérêts déclarés</h1><p class="intro">Les actions, les fonctions et le travail que les élus et les ministres déclarent à la Haute Autorité pour la transparence.</p>
    <p class="avert">Déclarer est obligatoire. Posséder des actions est légal et ne prouve pas que l’élu change ses votes. Une société absente de la liste a pu être achetée ou vendue depuis.</p>
    <h2>Grandes sociétés les plus citées</h2><p class="note">Sociétés reconnues une par une, sans rapprochement automatique. Touche une société pour voir les élus.</p>
    ${D.societes.map(([i, nom, c, E]) => `<details><summary><b>${esc(nom)}</b> <span class="note">${o.plusieurs(c, 'élu', 'élus')}</span></summary><ul class="liste">${E.map(x => `<li class="act"><p class="gp"><a href="${va(x[0])}">${esc(x[1])}</a><b>${x[2] ? euros(x[2]) : 'Montant non précisé'}</b></p><p class="etiq">Déclaration du ${jour(x[3])}</p></li>`).join('')}</ul><p><a href="${va(i)}">Fiche de ${esc(nom)}</a></p></details>`).join('')}
    <h2>Tous les élus</h2><form class="filtres" data-filtres><label>Nom<input class="texte" name="q" value="${esc(q)}" autocomplete="off"></label></form>${compte(o, L, n, PAR, 'personne', 'personnes')}
    <ul class="liste">${L.slice((n - 1) * PAR, n * PAR).map(x => `<li class="act"><p><a href="${va(x[0])}"><b>${esc(x[1])}</b></a></p><p class="etiq">${[x[3] ? o.plusieurs(x[3], 'société avec des parts', 'sociétés avec des parts') : 'Aucune part déclarée', x[4] ? o.plusieurs(x[4], 'fonction de direction en cours', 'fonctions de direction en cours') : '', `déclaration du ${jour(x[2])}`].filter(Boolean).join(', ')}</p></li>`).join('')}</ul>${pages(o, L, n, PAR, url)}
    <p class="src">Source : ${src}. La liste suit l’ordre alphabétique.</p>`);
}

export async function reserve(o, p) {
  const encore = debut(o, 'Réserve parlementaire'), D = await o.lire('reserve.json'), src = await o.releve(['reserve']); if (!encore()) return;
  const q = p.get('q') || '', n = Math.max(1, +p.get('p') || 1), PAR = 40, m = norm(q).split(' ').filter(Boolean), L = D.elus.filter(x => m.every(w => norm(x[1]).includes(w))), url = x => '#/reserve?' + new URLSearchParams({ q, ...x }), A = [...D.annees.reduce((M, [k, v]) => M.set(k.slice(0, 4), (M.get(k.slice(0, 4)) || 0) + v), new Map())];
  o.poser(`<h1 tabindex="-1">Réserve parlementaire</h1><p class="intro">Jusqu’en 2017, chaque député et chaque sénateur pouvait faire attribuer de l’argent de l’État à des associations et à des communes de son choix.</p>
    <p class="avert">C’était légal. Une <a href="https://www.vie-publique.fr/loi/20774-moralisation-de-la-vie-publique-loi-retablissant-la-confiance-dans-lac" rel="noopener">loi du 15 septembre 2017</a> a supprimé ce système.</p>
    <h2>Par année</h2>${barres(A, euros)}${cadre(`<table><thead><tr><th>Année</th><th>Assemblée</th><th class="num">Subventions</th><th class="num">Montant</th></tr></thead><tbody>${D.annees.map(([k, v, c]) => `<tr><td>${k.slice(0, 4)}</td><td>${k.endsWith('an') ? 'Assemblée nationale' : 'Sénat'}</td><td class="num">${nb(c)}</td><td class="num">${euros(v)}</td></tr>`).join('')}</tbody></table>`)}<p class="note">Quand une ligne manque, le fichier de cette année n’a pas été publié ou pas pu être lu.</p>
    <h2>Par élu</h2><form class="filtres" data-filtres><label>Nom<input class="texte" name="q" value="${esc(q)}" autocomplete="off"></label></form>${compte(o, L, n, PAR, 'élu', 'élus')}
    <ul class="liste">${L.slice((n - 1) * PAR, n * PAR).map(x => `<li class="act"><p class="gp"><a href="${va(x[0])}"><b>${esc(x[1])}</b></a><b>${euros(x[2].reduce((s, y) => s + y[1], 0))}</b></p><p class="etiq">${x[2].map(y => `${y[0]} : ${euros(y[1])}`).join(', ')}</p></li>`).join('')}</ul>${pages(o, L, n, PAR, url)}
    <p class="src">Source : ${src}. Ordre alphabétique. Les bénéficiaires sont dans la fiche de chaque élu.</p>`);
}

export async function questions(o, p) {
  const encore = debut(o, 'Questions identiques'), D = await o.lire('questions-identiques.json'), src = await o.releve(['questions']); if (!encore()) return;
  const t = p.get('t2') || '', q = p.get('q') || '', n = Math.max(1, +p.get('p') || 1), PAR = 20, T = [...new Set(D.map(x => x[1]).filter(Boolean))].sort((a, b) => a.localeCompare(b, 'fr')), m = norm(q).split(' ').filter(Boolean), L = D.filter(x => (!t || x[1] === t) && m.every(w => norm(x[0] + ' ' + x[1]).includes(w))), url = x => '#/questions?' + new URLSearchParams({ t2: t, q, ...x });
  o.poser(`<h1 tabindex="-1">Questions identiques</h1><p class="intro">Le même texte, mot pour mot, déposé au gouvernement par au moins quatre députés.</p>
    <p class="avert">Déposer le même texte qu’un collègue est autorisé. Un texte identique montre une rédaction commune : groupe politique, collègue ou organisation extérieure. L’Assemblée ne publie pas l’origine du texte.</p>
    <form class="filtres" data-filtres><label>Thème<select name="t2"><option value="">Tous</option>${T.map(x => `<option${x === t ? ' selected' : ''}>${esc(x)}</option>`).join('')}</select></label><label>Mot<input class="texte" name="q" value="${esc(q)}" autocomplete="off"></label></form>${compte(o, L, n, PAR, 'texte', 'textes')}
    <ul class="liste">${L.slice((n - 1) * PAR, n * PAR).map(x => `<li class="act"><p><b>${esc(maj(x[0]) || 'Sans titre')}</b></p><p class="etiq"><b>${x[2]} députés</b>. ${esc(maj(x[1]))}. ${x[3] === x[4] ? jour(x[3]) : `Du ${jour(x[3])} au ${jour(x[4])}`}. ${x[6].map(([g, c]) => `${esc(g)} (${c})`).join(', ')}</p><details><summary><b>Voir les députés et leurs questions</b></summary><p>${x[5].map(y => `<a href="${va(y[0])}">${esc(y[1])}</a> (<a href="${ADR(y[2])}" rel="noopener">question</a>)`).join(', ')}</p></details></li>`).join('')}</ul>${pages(o, L, n, PAR, url)}
    <p class="src">Source : ${src}. Comparaison faite par Nexus sur le début du texte, sans la formule d’appel.</p>`);
}

export async function locaux(o, p) {
  const encore = debut(o, 'Élus locaux'), T = await o.lire('locaux.json'), src = await o.releve(['elus_locaux']); if (!encore()) return;
  const d = p.get('d') || '', q = p.get('q') || '', n = Math.max(1, +p.get('p') || 1), PAR = 60, D = d ? await o.lire(`locaux/${d.toLowerCase()}.json`) : null, nomD = [...T.deps, ...T.regs].find(x => x[0] === d)?.[1] || ''; if (!encore()) return;
  const m = norm(q).split(' ').filter(Boolean), url = x => '#/locaux?' + new URLSearchParams({ d, q, ...x }), filtre = L => (L || []).filter(x => m.every(w => norm(`${x[0]} ${x[1]}`).includes(w)));
  const li = (x, t) => `<li class="act"><p class="gp"><span>${x[4] ? `<a href="${va(x[4])}"><b>${esc(x[1])}</b></a>` : `<b>${esc(x[1])}</b>`}</span><span>${esc(x[0])}</span></p><p class="etiq">${[esc(x[2] || t), x[3] ? `depuis le ${jour(x[3])}` : ''].filter(Boolean).join(', ')}</p>${x[5] ? `<details><summary><b>Intérêts déclarés le ${jour(x[5][0])}</b></summary>${x[5][1].length || x[5][2].length ? `<p class="etiq">${x[5][1].length ? `Parts de sociétés : ${x[5][1].map(y => `${esc(y[0])}${y[1] ? ` (${euros(y[1])})` : ''}`).join(', ')}. ` : ''}${x[5][2].length ? `Fonctions de direction : ${x[5][2].map(y => esc(y[0] || y[1])).join(', ')}.` : ''}</p>` : '<p class="etiq">Aucune part de société ni fonction de direction en cours déclarée.</p>'}</details>` : ''}</li>`;
  const M = D ? filtre(D.maires) : [], bloc = (L, titre, t) => (V => V.length ? `<h2>${titre} <span class="note">${nb(V.length)}</span></h2><ul class="liste">${V.slice(0, 12).map(x => li(x, t)).join('')}</ul>${V.length > 12 ? `<details><summary><b>Voir les ${nb(V.length - 12)} autres</b></summary><ul class="liste">${V.slice(12).map(x => li(x, t)).join('')}</ul></details>` : ''}` : '')(filtre(L));
  o.poser(`<h1 tabindex="-1">Élus locaux</h1><p class="intro">Les maires, les présidents d’intercommunalité, les conseillers départementaux et régionaux.</p>
    <form class="filtres" data-filtres><label>Département ou région<select name="d"><option value="">Choisir</option><optgroup label="Départements">${T.deps.map(x => `<option value="${esc(x[0])}"${x[0] === d ? ' selected' : ''}>${esc(x[1])} (${esc(x[0])})</option>`).join('')}</optgroup><optgroup label="Conseils régionaux">${T.regs.map(x => `<option value="${esc(x[0])}"${x[0] === d ? ' selected' : ''}>${esc(x[1])}</option>`).join('')}</optgroup></select></label>${d ? `<label>Commune ou nom<input class="texte" name="q" value="${esc(q)}" autocomplete="off"></label>` : ''}</form>
    ${!D ? `<p>${nb(T.n.maires || 0)} maires, ${nb(T.n.dep || 0)} conseillers départementaux, ${nb(T.n.reg || 0)} conseillers régionaux et ${nb(T.n.epci || 0)} responsables d’intercommunalité. Choisis un territoire pour les voir.</p>` : `${bloc(D.reg, `Conseil régional, ${esc(nomD)}`, 'Conseiller régional')}${bloc(D.dep, 'Conseil départemental', 'Conseiller départemental')}${bloc(D.epci, 'Intercommunalités', 'Président')}${D.maires ? `<h2>Maires <span class="note">${nb(M.length)}</span></h2><ul class="liste">${M.slice((n - 1) * PAR, n * PAR).map(x => li(x, 'Maire')).join('')}</ul>${pages(o, M, n, PAR, url)}` : ''}`}
    <p class="src">Source : ${src}. Le registre est mis à jour environ tous les trois mois : un changement récent peut manquer. La date de naissance et la profession ne sont pas reprises.</p>`);
}
