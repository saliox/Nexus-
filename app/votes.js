// Votes à l'Assemblée : liste des textes, puis un scrutin en détail, groupe par groupe et député par député.
import { esc, lien, nb, jour } from './outils.js';
import { norm } from './donnees.js';
const N = { p: 'Pour', c: 'Contre', a: 'Abstention', n: 'Non-votant', '.': 'Aucune position majoritaire' }, $ = s => document.querySelector(s);
const officiel = (leg, num) => `https://www.assemblee-nationale.fr/dyn/${leg}/scrutins/${num}`;
const part = (p, c, a) => { const t = p + c + a || 1; return `<div class="part" aria-hidden="true"><i class="p" style-w="${p / t * 100}"></i><i class="c" style-w="${c / t * 100}"></i><i class="a" style-w="${a / t * 100}"></i></div>`; };
const largeurs = () => { for (const i of document.querySelectorAll('[style-w]')) i.style.width = i.getAttribute('style-w') + '%'; }; // la politique de sécurité interdit les styles écrits dans le HTML

export async function liste(o, p) {
  o.poser('<h1 tabindex="-1">Votes des lois</h1><p class="squelette">Chargement…</p>');
  const encore = o.actuel(), L0 = await o.lire('votes/lois.json'), src = await o.releve(['votes']); if (!encore()) return;
  const leg = p.get('l') || '', q = p.get('q') || '', f = p.get('f') ?? '1', texte = p.get('t'), n = Math.max(1, +p.get('p') || 1), PAR = 30, legs = [...new Set(L0.map(l => l[0]))].sort((a, b) => b - a);
  if (texte) return unTexte(o, encore, L0[+texte], src);
  const m = norm(q).split(' ').filter(Boolean), L = L0.map((l, i) => [i, l]).filter(([, l]) => (!leg || l[0] === +leg) && (f !== '1' || l[4].length) && (!m.length || (x => m.every(w => x.includes(w)))(norm(l[1])))), url = x => '#/votes?' + new URLSearchParams({ l: leg, q, f, ...x });
  o.poser(`<h1 tabindex="-1">Votes des lois</h1><p class="intro">Quel groupe et quel député a voté pour, contre ou s’est abstenu. Tous les scrutins publics de l’Assemblée nationale depuis 2012.</p>
    <form class="filtres" data-filtres><label>Sujet ou nom du texte<input class="texte" name="q" value="${esc(q)}" autocomplete="off" placeholder="retraites, immigration, budget…"></label><label>Législature<select name="l"><option value="">Toutes</option>${legs.map(x => `<option value="${x}"${String(x) === leg ? ' selected' : ''}>${x}e</option>`).join('')}</select></label><label>Afficher<select name="f"><option value="1"${f === '1' ? ' selected' : ''}>Votes sur l’ensemble du texte</option><option value=""${f === '1' ? '' : ' selected'}>Tous les textes, amendements compris</option></select></label></form>
    <p class="note" role="status">${o.plusieurs(L.length, 'texte', 'textes')}${L.length > PAR ? `, page ${n} sur ${Math.ceil(L.length / PAR)}` : ''}</p>
    <ul class="liste">${L.slice((n - 1) * PAR, n * PAR).map(([i, l]) => { const v = l[4][l[4].length - 1]; return `<li class="act"><p><a href="${v ? `#/vote/${l[0]}-${v[0]}` : `#/votes?t=${i}`}"><b>${esc(l[1])}</b></a></p>${v ? `${part(v[3], v[4], v[5])}<p class="etiq">${v[2] ? 'Adopté' : 'Rejeté'} le ${jour(v[1])} : ${nb(v[3])} pour, ${nb(v[4])} contre, ${nb(v[5])} ${v[5] > 1 ? 'abstentions' : 'abstention'}.</p>` : `<p class="etiq">Dernier scrutin le ${jour(l[3])}</p>`}<p class="etiq"><a href="#/votes?t=${i}">${o.plusieurs(l[2], 'scrutin public', 'scrutins publics')} sur ce texte</a></p></li>`; }).join('')}</ul>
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
