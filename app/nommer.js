// Nominations au Journal officiel, membres du Conseil constitutionnel, indemnités des élus, argent des syndicats et du patronat. Chargé à la demande.
import { esc, lien, nb, jour, euros, barres } from './outils.js';
import { norm } from './donnees.js';
const va = id => '#/fiche/' + encodeURIComponent(id), eu = v => `${nb(Math.round(v))}\u00a0€`, JO = c => 'https://www.legifrance.gouv.fr/jorf/id/' + encodeURIComponent(c);
const debut = (o, t) => { o.poser(`<h1 tabindex="-1">${t}</h1><p class="squelette">Chargement…</p>`); return o.actuel(); };
const source = s => `<a href="${lien(s.url)}" rel="noopener">${esc(s.editeur)}, ${esc(s.titre)}</a>`;

/* ---------- nominations ---------- */
export async function nominations(o, p) {
  const encore = debut(o, 'Qui est nommé, et où ?'), D = await o.lire('nominations.json'), src = await o.releve(['nominations']), v = p.get('v') === 'cabinets' ? 'cabinets' : 'decrets', q = p.get('q') || '', A = Object.keys(D[v]).sort().reverse(), a = A.includes(p.get('a')) || p.get('a') === 'tout' ? p.get('a') : A[0]; if (!encore()) return;
  const F = (await Promise.all((a === 'tout' ? A : [a]).map(x => o.lire(`nominations/${v === 'cabinets' ? 'cabinets-' : ''}${x}.json`).catch(() => [])))).flat(), m = norm(q).split(' ').filter(Boolean).map(w => w.replace(/^(ambassad|direct|administrat|inspect|rect|conseill|gouvern|controll?)(eur|rice|euse|er|ere)s?$/, '$1')); if (!encore()) return;
  const L = v === 'cabinets' ? F.flatMap(([d, c, cab, X]) => X.map(([s, n, f]) => [d, c, n, f, cab, s])) : F, R = L.filter(x => { const t = norm(x.slice(2, 5).join(' ')); return m.every(w => t.includes(w)); }).sort((x, y) => y[0].localeCompare(x[0]));
  const un = v === 'cabinets' ? ([d, c, n, f, cab, s]) => `<li class="act"><p><b>${esc(n)}</b></p><p>${s > 0 ? (f ? esc(f[0].toUpperCase() + f.slice(1)) : 'Membre du cabinet') : `Départ${f ? ` : ${esc(f)}` : ''}`}</p><p class="etiq">${esc(cab)}. <a href="${JO(c)}" rel="noopener">Journal officiel du ${jour(d)}</a></p></li>` : ([d, c, n, t]) => `<li class="act"><p><b>${esc(n)}</b> ${esc(t)}</p><p class="etiq"><a href="${JO(c)}" rel="noopener">Journal officiel du ${jour(d)}</a></p></li>`;
  o.poser(`<h1 tabindex="-1">Qui est nommé, et où ?</h1><p class="intro">Préfets, directeurs, ambassadeurs, présidents d’organismes publics et conseillers des ministres : les nominations publiées au Journal officiel depuis le ${jour(D.depuis)}.</p>
    <nav class="sommaire" aria-label="Type"><ul><li><a href="#/nominations"${v === 'decrets' ? ' aria-current="true"' : ''}>Nommés par décret</a></li><li><a href="#/nominations?v=cabinets"${v === 'cabinets' ? ' aria-current="true"' : ''}>Cabinets des ministres</a></li></ul></nav>
    <p>${v === 'cabinets' ? 'Un cabinet réunit les conseillers que le ministre choisit. Ils partent avec lui. Certains arrêtés ne disent pas le poste exact.' : 'Un décret est signé par le président de la République ou le Premier ministre. Les juges, les enseignants, les militaires et les postes réservés aux syndicats ne sont pas repris.'}</p>
    <form class="filtres" data-filtres><input type="hidden" name="v" value="${v}"><label>Nom, poste ou organisme<input class="texte" name="q" value="${esc(q)}" autocomplete="off" enterkeyhint="search"></label><label>Année<select name="a">${A.map(x => `<option${x === a ? ' selected' : ''}>${x}</option>`).join('')}<option value="tout"${a === 'tout' ? ' selected' : ''}>Toutes les années</option></select></label></form>
    <p class="note">Essaie : ${(v === 'cabinets' ? ['directeur du cabinet', 'presse', 'parlementaire', 'énergie', 'santé'] : ['préfet', 'ambassadeur', 'président du conseil d’administration', 'directeur général', 'Cour des comptes']).map(x => `<a href="#/nominations?${v === 'cabinets' ? 'v=cabinets&' : ''}q=${encodeURIComponent(x)}&a=${a}">${x}</a>`).join(', ')}.</p>
    <p class="note" role="status">${o.plusieurs(R.length, 'nomination ou départ', 'nominations ou départs')}</p><ul class="liste">${R.slice(0, 80).map(un).join('')}</ul>${R.length > 80 ? '<p class="note">Les 80 plus récentes sont affichées. Ajoute un mot pour préciser.</p>' : ''}
    <p class="avert">Être nommé n’a rien d’irrégulier. Deux personnes peuvent porter le même nom : Nexus ne relie pas cette liste aux fiches des élus.</p><p class="src">Source : ${src}</p>`);
}

/* ---------- Conseil constitutionnel ---------- */
export async function sages(o) {
  const encore = debut(o, 'Le Conseil constitutionnel'), L = await o.lire('sages.json'), src = await o.releve(['sages']); if (!encore()) return;
  const auj = new Date().toISOString().slice(0, 10), la = L.filter(x => x[4] && x[4] !== 'Membre de droit' && (!x[2] || x[2] > auj)), G = ['Président de la République', 'Président de l’Assemblée nationale', 'Président du Sénat', 'Membre de droit'];
  const un = x => `<li class="act"><p>${x[7] ? `<a href="${va(x[7])}"><b>${esc(x[0])}</b></a>` : `<b>${esc(x[0])}</b>`}${x[5] ? `, ${esc(x[5][0].toLowerCase() + x[5].slice(1))}` : ''}</p><p class="etiq">${x[1] ? `${x[2] && x[2] <= auj ? `Du ${jour(x[1])} au ${jour(x[2])}` : `Depuis le ${jour(x[1])}`}. ` : x[2] ? `Jusqu’au ${jour(x[2])}. ` : ''}${x[4] === 'Membre de droit' ? 'Ancien président de la République, membre de droit.' : x[4] ? `Choisi par le ${esc(x[4][0].toLowerCase() + x[4].slice(1))}.` : ''} <a href="${lien(x[6])}" rel="noopener">Biographie officielle</a></p></li>`;
  o.poser(`<h1 tabindex="-1">Le Conseil constitutionnel</h1><p class="intro">Il peut annuler une loi et il contrôle l’élection présidentielle. Voici qui a choisi chacun de ses membres depuis 1959.</p>
    <p>Neuf membres sont nommés pour neuf ans : trois par le président de la République, trois par le président de l’Assemblée nationale et trois par le président du Sénat. Les anciens présidents de la République y ont aussi une place.</p>
    <h2>En fonction aujourd’hui</h2><ul class="liste">${la.map(un).join('')}</ul>
    <h2>Depuis 1959</h2>${G.map(g => { const M = L.filter(x => x[4] === g && !la.includes(x)); return M.length ? `<details><summary><b>${g === 'Membre de droit' ? 'Anciens présidents de la République' : `Choisis par le ${g[0].toLowerCase()}${g.slice(1)}`}</b> <span>${nb(M.length)}</span></summary><ul class="liste">${M.map(un).join('')}</ul></details>` : ''; }).join('')}
    <p class="actions"><a class="bouton creux" href="#/constitution">Lois censurées, élus inéligibles</a><a class="bouton creux" href="#/presidentielle">Présidentielle 2027</a></p><p class="src">Source : ${src}</p>`);
}

/* ---------- indemnités ---------- */
export async function salaires(o) {
  const encore = debut(o, 'Combien gagnent-ils ?'), D = await o.lire('remunerations.json'); if (!encore()) return;
  const S = i => `<a href="${lien(D.sources[i].url)}" rel="noopener">${esc(D.sources[i].editeur)}</a>`, bloc = ([n, v, t, s]) => `<li class="act"><p class="gp"><b>${esc(n)}</b><b>${eu(v)}</b></p><p class="etiq">${esc(t)} Source : ${S(s)}</p></li>`;
  o.poser(`<h1 tabindex="-1">Combien gagnent-ils ?</h1><p class="intro">Ce que touchent le président, les ministres, les députés et les maires, chaque mois et avant impôt.</p>
    <h2>Président, ministres, députés</h2><ul class="liste">${D.postes.map(bloc).join('')}</ul>
    <h2>Les moyens d’un député</h2><p>Cet argent s’ajoute, mais il ne lui appartient pas.</p><ul class="liste">${D.moyens.map(bloc).join('')}</ul>
    <h2>Maires et adjoints</h2><p>Le montant maximal dépend du nombre d’habitants. Le conseil municipal peut voter moins, ou un peu plus dans certaines villes.</p><h3>Maire</h3>${barres(D.maires.map(x => [x[0], x[1]]), eu, 'Commune')}<details><summary><b>Un adjoint au maire</b></summary>${barres(D.maires.map(x => [x[0], x[2]]), eu, 'Commune')}<p class="note">Au-dessus de 200 000 habitants, le maximum d’un adjoint est de 2 980 €.</p></details><p class="note">Montants bruts après la loi du 22 décembre 2025. Source : ${S(2)}</p>
    <h2>Autour de ces montants</h2><ul class="liste">${D.autour.map(([n, t, s]) => `<li class="act"><p><b>${esc(n)}</b></p><p>${esc(t)}</p><p class="etiq">Source : ${S(s)}</p></li>`).join('')}</ul>
    <p class="actions"><a class="bouton creux" href="#/interets">Intérêts déclarés des élus</a><a class="bouton creux" href="#/ministres">Patrimoine des ministres</a></p>
    <p class="src">Sources, consultées le ${jour(D.consulte_le)} : ${D.sources.map(source).join(' ; ')}.</p>`);
}

/* ---------- syndicats et patronat ---------- */
export async function syndicats(o) {
  const encore = debut(o, 'L’argent des syndicats et du patronat'), D = await o.lire('syndicats.json'); if (!encore()) return;
  const T = (c, t) => `<h2>${t}</h2>${barres(D.L.filter(x => x[1] === c).map(x => [x[0], x[6]]), euros, 'Organisation')}`, s = D.L.reduce((n, x) => n + x[6], 0);
  o.poser(`<h1 tabindex="-1">L’argent des syndicats et du patronat</h1><p class="intro">Un fonds commun finance les syndicats de salariés et les organisations de patrons. Il a réparti ${euros(D.total)} pour ${D.an}.</p>
    <p>L’argent vient d’une cotisation payée par les entreprises, de 0,016 % des salaires, et d’une subvention de l’État.</p>${T('s', 'Syndicats de salariés')}${T('p', 'Organisations de patrons')}
    <p class="note">Le reste, ${euros(D.total - s)}, va à des organisations présentes dans un seul métier ou une seule branche.</p>
    <h2>À quoi sert cet argent</h2><ul class="liste">${D.L.map(x => `<li class="act"><p class="gp"><b>${esc(x[0])}</b><b>${euros(x[6])}</b></p><p class="etiq">${D.colonnes.map((c, i) => x[2 + i] ? `${esc(c)} : ${euros(x[2 + i])}` : '').filter(Boolean).join('. ')}</p></li>`).join('')}</ul>
    <p class="note">Ce fonds n’est pas leur seule ressource : les adhérents paient aussi une cotisation. La part de chaque syndicat dépend surtout de ses résultats aux élections dans les entreprises.</p><p class="src">Source : ${source(D.source)}, lu le ${jour(D.consulte_le)}.</p>`);
}
