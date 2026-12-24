// Ce que les programmes de 2024 demandaient, et ce que les groupes ont voté depuis. Aucun verdict : deux faits côte à côte, chacun avec sa source.
import { esc, lien, nb, jour } from './outils.js';
const POS = { p: 'Pour', c: 'Contre', a: 'Abstention', x: 'Partagé', n: 'Personne n’a voté' }, va = id => '#/fiche/' + encodeURIComponent(id);
const majorite = (p, c, a) => !(p + c + a) ? 'n' : p > c && p > a ? 'p' : c > p && c > a ? 'c' : a > p && a > c ? 'a' : 'x';
const nom = g => `<a href="${va(g[0])}">${esc(g[1].replace(/^Groupe /, ''))}</a>`;
// les groupes rangés selon leur position la plus votée ; entre parenthèses, le nombre de voix, et les voix différentes s'il y en a
const camps = G => `<dl class="camps">${Object.entries(POS).map(([k, t]) => { const L = G.filter(g => majorite(...g.slice(2, 5)) === k); return L.length ? `<div><dt>${t}</dt><dd>${L.map(g => { const V = [[g[2], 'pour', 'p'], [g[3], 'contre', 'c'], [g[4], 'abst.', 'a']].filter(x => x[0]); return nom(g) + (V.length ? `\u00a0(${V.map(x => V.length === 1 && x[2] === k ? nb(x[0]) : `${nb(x[0])}\u00a0${x[1]}`).join(', ')})` : ''); }).join(', ')}</dd></div>` : ''; }).join('')}</dl>`;

export async function programmes(o, p) {
  o.poser('<h1 tabindex="-1">Programmes et votes</h1><p class="squelette">Chargement…</p>');
  const encore = o.actuel(), D = await o.lire('programmes.json'), src = await o.releve(['votes']), P = Object.fromEntries(D.programmes.map(x => [x.id, x])); if (!encore()) return;
  let pr = P[p.get('pr')] ? p.get('pr') : '', th = p.get('s') || '', e = p.get('e'), elu = null;
  if (e) {  // la même page, vue depuis un député : le programme de son alliance, puis son propre vote
    const { part } = await import('./donnees.js'), [V, E] = await Promise.all([o.lire(`votes/${part(e)}.json`).catch(() => ({})), o.lire('votes/elus-17.json')]), x = E.elus.find(y => y[0] === e), r = V[e]?.['17']; if (!encore()) return;
    if (x && r) { const g = x[2].at(-1)?.[1], G = g == null ? null : E.groupes[g]; elu = { id: e, nom: x[1], r, groupe: G?.[1] }; pr = D.programmes.find(y => G && y.groupes.includes(G[0]))?.id || ''; }
  }
  const L = D.sujets.filter(s => !th || s.id === th), Q = pr ? [P[pr]] : D.programmes;
  if (elu) o.titre(`${elu.nom}, programme et votes`);
  const suffrage = v => { const c = (elu.r[v.rang] || '.').toLowerCase(); return `<p class="moi">Vote de ${esc(elu.nom)} : <b>${{ p: 'pour', c: 'contre', a: 'abstention', n: 'non-votant' }[c] || 'n’a pas pris part'}</b></p>`; };
  o.poser(`<h1 tabindex="-1">${elu ? `${esc(elu.nom)}, programme et votes` : 'Programmes et votes'}</h1>
    <p class="intro">${elu ? `Ce que ${pr ? `le programme « ${esc(P[pr].nom)} »` : 'chaque programme'} demandait en 2024, et ce que cet élu a voté depuis.` : 'Ce que quatre programmes demandaient en 2024, et ce que les groupes ont voté depuis à l’Assemblée.'}</p>
    <p class="avert">Nexus ne dit pas qui a tenu parole : à toi de comparer. Un groupe peut voter contre un texte proche de son programme parce que le texte contient autre chose, ou parce qu’il vient d’un adversaire.${elu ? ' Un député n’est pas tenu de suivre le programme de son alliance.' : ''}</p>
    ${elu ? `<p><a href="${va(elu.id)}">Voir sa fiche</a>${elu.groupe ? `. Groupe : ${esc(elu.groupe)}` : ''}${pr ? '' : '. Son groupe n’a pas de programme commun dans cette page : les quatre sont affichés'}.</p>` : `<form class="filtres" data-filtres><label>Programme<select name="pr"><option value="">Les quatre</option>${D.programmes.map(x => `<option value="${x.id}"${x.id === pr ? ' selected' : ''}>${esc(x.nom)}</option>`).join('')}</select></label><label>Sujet<select name="s"><option value="">Tous</option>${D.sujets.map(s => `<option value="${s.id}"${s.id === th ? ' selected' : ''}>${esc(s.titre)}</option>`).join('')}</select></label></form>`}
    ${L.map(s => `<section class="promesse" id="p-${s.id}"><h2>${esc(s.titre)}</h2>
      ${Q.map(q => { const x = s.positions[q.id]; return `<div class="prog"><h3>${esc(q.nom)}</h3>${x ? `<p>${esc(x.dit)} <a class="page" href="${lien(q.url)}" rel="noopener">Programme, p.\u00a0${esc(x.page)}</a></p>` : '<p class="note">Son programme n’en parle pas.</p>'}</div>`; }).join('')}
      ${s.votes.map(v => { const mien = v.G.filter(g => pr ? P[pr].groupes.includes(g[0]) : 1), reste = pr ? v.G.filter(g => !P[pr].groupes.includes(g[0])) : []; return `<div class="scrutin"><p><b>Le vote du ${jour(v.date)}.</b> ${esc(v.texte)}</p><p class="etiq">${v.de ? `Proposé par ${esc(v.de)}. ` : ''}${v.ok ? 'Adopté' : 'Rejeté'} : ${nb(v.n[0])} pour, ${nb(v.n[1])} contre, ${nb(v.n[2])} abstention${v.n[2] > 1 ? 's' : ''}. <a href="#/vote/17-${v.num}">Vote de chaque député</a>. <a href="https://www.assemblee-nationale.fr/dyn/17/scrutins/${v.num}" rel="noopener">Scrutin officiel</a>${v.src ? `. <a href="${lien(v.src)}" rel="noopener">Sur ce texte</a>` : ''}</p>${elu ? suffrage(v) : ''}${camps(mien)}${reste.length ? `<details class="qui"><summary>Voir les autres groupes</summary>${camps(reste)}</details>` : ''}</div>`; }).join('')}</section>`).join('')}
    <h2>Les textes lus</h2><ul class="liste">${D.programmes.map(q => `<li class="act"><p><a href="${lien(q.url)}" rel="noopener"><b>${esc(q.nom)}</b></a></p><p class="etiq">« ${esc(q.titre)} », ${esc(q.date)}. ${esc(q.note)}${q.src ? ` <a href="${lien(q.src)}" rel="noopener">Source</a>` : ''}</p></li>`).join('')}</ul>
    <p class="note">Les douze sujets sont les mêmes pour tous. Nexus a gardé des votes sur un texte entier, dont le sujet apparaît dans au moins un programme. Les mesures sont résumées avec nos mots : ouvre le programme pour lire la phrase exacte. L’Union des droites pour la République et LIOT n’ont pas de programme commun lu ici, mais leurs votes sont affichés.</p>
    <p class="src">Source des votes : ${src}. Programmes lus le ${jour(D.lu_le)}. <a href="#/methode">Méthode</a></p>`);
}
