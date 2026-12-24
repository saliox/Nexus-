// Exploration à partir d'un acteur, extension à la demande, chemins de trois relations au plus.
import { lire, fiche, index, chercher } from './donnees.js';
import { esc, nb, periode, TYPES, NOMS, forme, formeG, ligne, REL } from './outils.js';
const $ = (s, p = document) => p.querySelector(s), $$ = (s, p = document) => [...p.querySelectorAll(s)];
const PRIORITE = ['dossier', 'influence', 'voyage', 'propriete', 'detient', 'gouvernement', 'sanction', 'convention', 'rattachement', 'client', 'membre', 'parrainage', 'groupe', 'enquete', 'organisme', 'etudes', 'commission', 'amitie', 'commande', 'realise'];

export async function vue(page, p, o) {
  const de = p.get('de'), vers = p.get('vers');
  if (de && vers) return chemin(page, de, vers, o);
  if (de) return voisinage(page, de, o);
  page.innerHTML = `<h1 tabindex="-1">Chemins entre deux acteurs</h1><p class="intro">Choisis une personne ou une organisation pour voir ses liens. Ou choisis-en deux, pour voir ce qui les relie.</p>
    <h2>Explorer autour d’un acteur</h2>${choix('de', 'Acteur de départ')}
    <h2>Relier deux acteurs</h2><p class="note">Trois relations au plus. Les groupes politiques, les gouvernements et les commissions ne comptent pas : ils relient presque tout le monde.</p>
    <div class="colonnes">${choix('a', 'Premier acteur')}${choix('b', 'Second acteur')}</div><p class="actions"><button class="bouton" type="button" id="relier" disabled>Chercher un chemin</button></p>`;
  const C = {};
  brancherChoix(page, 'de', l => { location.hash = '#/reseau?de=' + encodeURIComponent(l[0]); }, o);
  for (const k of ['a', 'b']) brancherChoix(page, k, l => { C[k] = l[0]; $('#relier').disabled = !(C.a && C.b && C.a !== C.b); }, o, true);
  $('#relier').onclick = () => { location.hash = `#/reseau?de=${encodeURIComponent(C.a)}&vers=${encodeURIComponent(C.b)}`; };
}
const choix = (id, t) => `<div><label class="note" for="c-${id}">${t}</label><input class="texte" type="search" id="c-${id}" autocomplete="off" spellcheck="false" placeholder="Nom"><div id="r-${id}" aria-live="polite"></div></div>`;
function brancherChoix(page, id, fait, o, garder) {
  const i = $('#c-' + id, page), z = $('#r-' + id, page); let m, L = [];
  i.addEventListener('focus', () => index().catch(() => { }), { once: true });
  i.addEventListener('input', () => { clearTimeout(m); m = setTimeout(async () => { const q = i.value.trim(); if (q.length < 2) { z.innerHTML = ''; return; } L = (await chercher(q, undefined, 6)).lignes; if (!o.actuel()) return;
    z.innerHTML = L.length ? `<ul class="liste">${L.map((l, k) => `<li><button type="button" class="ligne lien" data-k="${k}">${forme(NOMS[l[1]])}<span><b>${esc(l[2])}</b><span class="s">${esc(l[3])}</span></span><span></span></button></li>`).join('')}</ul>` : '<p class="note">Aucun résultat.</p>'; }, 140); });
  z.addEventListener('click', e => { const b = e.target.closest('[data-k]'); if (!b) return; const l = L[b.dataset.k]; if (garder) { i.value = l[2]; z.innerHTML = `<p class="note">Choisi : ${esc(l[2])}, ${esc(l[3])}</p>`; } fait(l); });
}

const court = s => s.length > 26 ? s.slice(0, 24).trimEnd() + '…' : s;
function phrase(a, r, b) { const [x, y] = r[1] ? [b, a] : [a, b]; const q = periode(r[5], r[6]); return REL[r[0]][2](x, y, r[7]) + (q && r[0] !== 'client' ? ', ' + q : ''); }

async function voisinage(page, id, o) {
  page.innerHTML = '<p class="squelette">Chargement du réseau…</p>';
  const f = await fiche(id); if (!o.actuel()) return;
  if (!f) { page.innerHTML = '<h1 tabindex="-1">Acteur introuvable</h1><p><a href="#/reseau">Choisir un autre acteur</a></p>'; return; }
  o.titre('Réseau : ' + f.n);
  const petit = innerWidth < 700, MAX = petit ? 60 : 150, PAS = petit ? 14 : 34;
  const N = new Map(), A = new Map(), coupes = new Map(); // noeuds, arêtes, relations non affichées
  const G = new Set((f.r || []).map(r => r[0])); const ANS = [...new Set((f.r || []).flatMap(r => [r[5], r[6]]).filter(Boolean).map(d => +d.slice(0, 4)))].filter(a => a > 1945 && a <= new Date().getFullYear()).sort((a, b) => b - a), dans = (r, a) => (!r[5] || +r[5].slice(0, 4) <= a) && (!r[6] || +r[6].slice(0, 4) >= a), periodeOk = r => !(an1 || an2) || (an1 && dans(r, an1)) || (an2 && dans(r, an2));
  let actifs = new Set(G), choisi = null, forme_ = 'schema', an1 = 0, an2 = 0;
  const ajouter = (x, src) => {
    if (!N.has(x.id)) N.set(x.id, { id: x.id, n: x.n, t: x.t, s: x.s, x: src ? src.x + Math.random() * 60 - 30 : 0, y: src ? src.y + Math.random() * 60 - 30 : 0, fixe: !src });
    return N.get(x.id);
  };
  const etendre = (x, combien) => {
    const c = N.get(x.id), vus = new Map();
    for (const r of x.r || []) if ((actifs.has(r[0]) || x !== f) && periodeOk(r)) { if (!vus.has(r[2])) vus.set(r[2], []); vus.get(r[2]).push(r); }
    const L = [...vus.values()].sort((a, b) => PRIORITE.indexOf(a[0][0]) - PRIORITE.indexOf(b[0][0]) || (a[0][6] ? 1 : 0) - (b[0][6] ? 1 : 0) || (b[0][5] || '').localeCompare(a[0][5] || ''));
    // un peu de chaque type avant de remplir
    const T = {}; for (const g of L) (T[g[0][0] + g[0][1]] ||= []).push(g);
    const file = []; for (let k = 0; file.length < L.length; k++) for (const g of Object.values(T)) if (g[k]) file.push(g[k]);
    let n = 0, reste = 0;
    for (const g of file) {
      const r = g[0], neuf = !N.has(r[2]);
      if (neuf && (n >= combien || N.size >= MAX)) { reste++; continue; }
      if (neuf) { ajouter({ id: r[2], n: r[3], t: NOMS[r[4]] }, c); n++; }
      const k = [x.id, r[2]].sort().join('|'); if (!A.has(k)) A.set(k, { a: x.id, b: r[2], L: [] });
      for (const q of g) { const ph = phrase(x.n, q, q[3]); if (!A.get(k).L.some(z => z.ph === ph)) A.get(k).L.push({ ph, t: q[0], deb: q[5], fin: q[6], e: an1 && an2 ? (dans(q, an1) ? (dans(q, an2) ? 'deux' : 'un') : 'neuf') : '' }); }
    }
    coupes.set(x.id, reste); return n;
  };
  const refaire = () => { N.clear(); A.clear(); coupes.clear(); ajouter(f); etendre(f, PAS); };
  refaire();
  page.innerHTML = `<h1 tabindex="-1">Autour de ${esc(f.n)}</h1><p class="note">${esc(f.s)}. <a href="#/fiche/${encodeURIComponent(id)}">Ouvrir la fiche</a></p>
    <form class="filtres" id="fr"><label>Relations affichées<select name="g"><option value="">Toutes</option>${PRIORITE.filter(g => G.has(g)).map(g => `<option value="${g}">${REL[g][(f.r.find(r => r[0] === g) || [])[1] || 0]}</option>`).join('')}</select></label>${ANS.length > 1 ? `<label>Année<select name="a1"><option value="">Toutes</option>${ANS.map(a => `<option>${a}</option>`).join('')}</select></label><label>Comparer avec<select name="a2" disabled><option value="">Aucune</option>${ANS.map(a => `<option>${a}</option>`).join('')}</select></label>` : ''}</form><p class="note" id="legende" role="status"></p>
    <div class="seg" role="group" aria-label="Affichage"><button type="button" aria-pressed="true" data-vue="schema">Schéma</button><button type="button" aria-pressed="false" data-vue="tableau">Tableau</button></div>
    <div id="zone"></div><div class="panneau" id="info" aria-live="polite"></div>
    <p class="avert">Un lien montre un fait documenté. Il ne prouve ni complicité ni faute.</p>
    <div class="actions"><button class="bouton creux" type="button" id="csv">Exporter en CSV</button><button class="bouton creux" type="button" id="img">Exporter en image</button><a class="bouton creux" href="#/reseau">Autre recherche</a></div>`;
  const zone = $('#zone'), info = $('#info'); let V = { x: 0, y: 0, k: 1 }, redim;

  function placer() {
    const L = [...N.values()], E = [...A.values()].map(e => [N.get(e.a), N.get(e.b)]);
    const larg = d => Math.max(34, court(d.n).length * 3.9 + 8); // demi-largeur de l'étiquette
    L.forEach((d, i) => { if (!d.place && !d.fixe) { const a = i * 2.39996, r = 90 + 26 * Math.sqrt(i); d.x += Math.cos(a) * r * (petit ? 1 : 1.9); d.y += Math.sin(a) * r; d.place = 1; } });
    for (let it = 0, al = 1; it < 260; it++, al *= .985) {
      for (let i = 0; i < L.length; i++) for (let j = i + 1; j < L.length; j++) {
        const a = L[i], b = L[j]; let dx = b.x - a.x, dy = b.y - a.y, d2 = dx * dx + dy * dy || 1, d = Math.sqrt(d2);
        let F = 5200 / d2 * al, fx = dx / d * F * (petit ? 1 : 1.7), fy = dy / d * F;
        const ox = larg(a) + larg(b) - Math.abs(dx), oy = 58 - Math.abs(dy); // étiquettes lisibles : jamais superposées
        if (ox > 0 && oy > 0) { if (ox < oy * 1.6) fx += Math.sign(dx || 1) * ox * .32; else fy += Math.sign(dy || 1) * oy * .32; }
        if (!a.fixe) { a.x -= fx; a.y -= fy; } if (!b.fixe) { b.x += fx; b.y += fy; }
      }
      for (const [a, b] of E) { const dx = b.x - a.x, dy = b.y - a.y, d = Math.hypot(dx, dy) || 1, F = (d - (petit ? 130 : 170)) * (petit ? .055 : .03) * al; if (!a.fixe) { a.x += dx / d * F; a.y += dy / d * F; } if (!b.fixe) { b.x -= dx / d * F; b.y -= dy / d * F; } }
      for (const d of L) if (!d.fixe) { d.x -= d.x * .006 * al * (petit ? 2.2 : .5); d.y -= d.y * .006 * al * (petit ? 1 : 3.2); }
    }
  }
  function cadrer() {
    const L = [...N.values()], b = zone.querySelector('svg').getBoundingClientRect();
    const x0 = Math.min(...L.map(d => d.x)) - 80, x1 = Math.max(...L.map(d => d.x)) + 80, y0 = Math.min(...L.map(d => d.y)) - 40, y1 = Math.max(...L.map(d => d.y)) + 60;
    V.k = Math.max(petit ? .62 : .5, Math.min(1.25, b.width / (x1 - x0), b.height / (y1 - y0))); V.x = b.width / 2 - (x0 + x1) / 2 * V.k; V.y = b.height / 2 - (y0 + y1) / 2 * V.k;
    if ((x1 - x0) * V.k > b.width) { V.x = b.width / 2; V.y = b.height / 2; }
    bouger();
  }
  const bouger = () => $('#monde')?.setAttribute('transform', `translate(${V.x} ${V.y}) scale(${V.k})`);
  function schema() {
    placer();
    zone.innerHTML = `<div class="toile"><svg class="g" role="group" aria-label="Schéma des relations, ${N.size} acteurs. Le tableau donne les mêmes informations."><g id="monde">
      ${[...A].map(([k, e]) => { const a = N.get(e.a), b = N.get(e.b); const s = new Set(e.L.map(r => r.e)), c = s.has('deux') || (s.has('un') && s.has('neuf')) ? '' : s.has('un') ? ' un' : s.has('neuf') ? ' neuf' : ''; return `<line class="arete${c}" data-arete="${esc(k)}" x1="${a.x.toFixed(1)}" y1="${a.y.toFixed(1)}" x2="${b.x.toFixed(1)}" y2="${b.y.toFixed(1)}"/>`; }).join('')}
      ${[...N.values()].map(d => `<g class="noeud" tabindex="0" role="button" data-n="${esc(d.id)}" aria-label="${esc(d.n)}, ${TYPES[d.t][1]}"><circle class="cercle" cx="${d.x.toFixed(1)}" cy="${d.y.toFixed(1)}" r="${d.fixe ? 27 : 21}"/><circle cx="${d.x.toFixed(1)}" cy="${d.y.toFixed(1)}" r="26" fill="transparent"/>${formeG(d.t, d.x, d.y, d.fixe ? 1.7 : 1.15)}<text x="${d.x.toFixed(1)}" y="${(d.y + (d.fixe ? 38 : 30)).toFixed(1)}">${esc(court(d.n))}</text></g>`).join('')}</g></svg>
      <div class="zoom"><button type="button" data-z="1.3" aria-label="Agrandir">+</button><button type="button" data-z="0.77" aria-label="Réduire">−</button><button type="button" data-z="0" aria-label="Recentrer">◎</button></div>${petit ? '<p class="aide">Deux doigts pour déplacer</p>' : ''}</div>`;
    cadrer(); gestes(zone.querySelector('svg'));
  }
  function tableau() {
    const L = [...A.values()].flatMap(e => e.L);
    zone.innerHTML = `<div class="cadre"><table><caption>${nb(L.length)} relations affichées, identiques au schéma</caption><thead><tr><th>Relation</th></tr></thead><tbody>${[...A.values()].map(e => { const b = N.get(e.b === id ? e.a : e.b); return e.L.map(r => `<tr><td>${r.e === 'un' ? `<b>Seulement en ${an1}.</b> ` : r.e === 'neuf' ? `<b>Seulement en ${an2}.</b> ` : r.e === 'deux' ? '<b>Les deux années.</b> ' : ''}${esc(r.ph)}. <a href="#/fiche/${encodeURIComponent(b.id)}">Fiche ${esc(b.n)}</a></td></tr>`).join(''); }).join('')}</tbody></table></div>`;
  }
  const rendre = () => { forme_ === 'schema' ? schema() : tableau(); montrer(choisi && N.has(choisi) ? choisi : id); };
  function montrer(n) {
    choisi = n; const d = N.get(n), R = [...A.values()].filter(e => e.a === n || e.b === n), L = R.flatMap(e => e.L), reste = coupes.get(n);
    $$('.noeud', zone).forEach(g => g.classList.toggle('choisi', g.dataset.n === n));
    $$('.arete', zone).forEach(l => l.classList.toggle('vif', n !== id && l.dataset.arete.split('|').includes(n)));
    const plein = N.size >= MAX;
    info.innerHTML = `<h2>${esc(d.n)}</h2>${n === id ? `<p>${nb(L.length)} relations affichées${reste ? `, ${nb(reste)} autres acteurs non affichés` : ''}. Touche un acteur pour lire la relation.</p>` : `<ul>${L.slice(0, 8).map(r => `<li>${esc(r.ph)}</li>`).join('')}</ul>`}
      <div class="actions">${n !== id ? `<a class="bouton" href="#/fiche/${encodeURIComponent(n)}">Ouvrir la fiche</a>` : ''}${(!coupes.has(n) || reste) && !plein ? `<button class="bouton creux" type="button" id="plus">${n === id ? `Afficher ${Math.min(PAS, reste)} de plus` : 'Étendre à partir d’ici'}</button>` : ''}${n !== id ? `<a class="bouton creux" href="#/reseau?de=${encodeURIComponent(n)}">Recentrer</a>` : ''}</div>${plein ? `<p class="note">Limite de ${MAX} acteurs atteinte pour rester lisible.</p>` : ''}`;
    const b = $('#plus'); if (b) b.onclick = async () => { b.disabled = true; const x = n === id ? f : await fiche(n); const k = etendre(x, n === id ? PAS : Math.ceil(PAS / 2)); rendre(); if (!k) info.insertAdjacentHTML('beforeend', '<p class="note">Aucun autre acteur à afficher.</p>'); };
  }
  function gestes(svg) {
    const D = new Map(); let deb = null, bouge = false;
    const loc = e => { const b = svg.getBoundingClientRect(); return [e.clientX - b.left, e.clientY - b.top]; };
    const zoomer = (z, cx, cy) => { const k = Math.min(3, Math.max(.25, V.k * z)); V.x = cx - (cx - V.x) * k / V.k; V.y = cy - (cy - V.y) * k / V.k; V.k = k; bouger(); };
    svg.addEventListener('pointerdown', e => { D.set(e.pointerId, loc(e)); bouge = false; deb = { ...V }; });
    svg.addEventListener('pointermove', e => {
      if (!D.has(e.pointerId)) return; const a = D.get(e.pointerId), b = loc(e);
      if (D.size === 1 && e.pointerType !== 'touch') { if (Math.hypot(b[0] - a[0], b[1] - a[1]) > 3) { bouge = true; svg.setPointerCapture(e.pointerId); } if (bouge) { V.x += b[0] - a[0]; V.y += b[1] - a[1]; D.set(e.pointerId, b); bouger(); } }
      else if (D.size === 2) { const c = [...D].find(([k]) => k !== e.pointerId)[1], d0 = Math.hypot(a[0] - c[0], a[1] - c[1]), d1 = Math.hypot(b[0] - c[0], b[1] - c[1]); V.x += (b[0] - a[0]) / 2; V.y += (b[1] - a[1]) / 2; D.set(e.pointerId, b); zoomer(d1 / d0 || 1, (b[0] + c[0]) / 2, (b[1] + c[1]) / 2); bouge = true; }
    });
    for (const n of ['pointerup', 'pointercancel', 'pointerleave']) svg.addEventListener(n, e => D.delete(e.pointerId));
    svg.addEventListener('touchmove', e => { if (e.touches.length > 1) e.preventDefault(); }, { passive: false });
    svg.addEventListener('wheel', e => { if (!e.ctrlKey && !e.metaKey) return; e.preventDefault(); zoomer(e.deltaY < 0 ? 1.12 : .89, ...loc(e)); }, { passive: false });
    svg.addEventListener('click', e => { const g = e.target.closest('.noeud'); if (g && !bouge) montrer(g.dataset.n); });
    svg.addEventListener('keydown', e => { const g = e.target.closest('.noeud'); if (g && (e.key === 'Enter' || e.key === ' ')) { e.preventDefault(); montrer(g.dataset.n); } });
    $$('[data-z]', zone).forEach(b => b.onclick = () => { const r = svg.getBoundingClientRect(); +b.dataset.z ? zoomer(+b.dataset.z, r.width / 2, r.height / 2) : cadrer(); });
  }
  $('#fr').addEventListener('change', () => {
    const F = new FormData($('#fr')), v = F.get('g'), c2 = $('[name=a2]', page); actifs = v ? new Set([v]) : new Set(G); an1 = +F.get('a1') || 0; if (c2) { c2.disabled = !an1; if (!an1) c2.value = ''; an2 = +c2.value || 0; } if (an2 === an1) an2 = 0;
    $('#legende').textContent = an1 && an2 ? `Trait plein : lien présent les deux années. Trait à tirets : seulement en ${an1}. Trait à points : seulement en ${an2}. Une relation sans date est comptée dans les deux.` : an1 ? `Relations en cours en ${an1}. Une relation sans date reste affichée.` : '';
    choisi = id; refaire(); rendre();
  });
  $('#img').onclick = async () => {
    if (forme_ !== 'schema') $('[data-vue=schema]', page).click();
    const s = $('svg.g', zone), L = [...N.values()], x0 = Math.min(...L.map(d => d.x)) - 110, y0 = Math.min(...L.map(d => d.y)) - 90, l = Math.max(...L.map(d => d.x)) + 110 - x0, h = Math.max(...L.map(d => d.y)) + 110 - y0, c = s.cloneNode(true), css = ['fill', 'stroke', 'stroke-width', 'stroke-dasharray', 'stroke-opacity', 'font', 'text-anchor', 'opacity', 'paint-order', 'stroke-linejoin'];
    const A1 = [...s.querySelectorAll('*')], B1 = [...c.querySelectorAll('*')]; A1.forEach((e, i) => { const g = getComputedStyle(e); for (const k of css) B1[i].setAttribute(k === 'font' ? 'data-f' : k, g.getPropertyValue(k)); if (e.tagName === 'text') { B1[i].setAttribute('font-size', g.fontSize); B1[i].setAttribute('font-family', 'sans-serif'); } });
    c.querySelector('#monde').removeAttribute('transform'); const fond = getComputedStyle(document.body).backgroundColor, encre = getComputedStyle(document.body).color, z = Math.min(2, 4000 / Math.max(l, h));
    c.setAttribute('xmlns', 'http://www.w3.org/2000/svg'); c.setAttribute('viewBox', `${x0} ${y0} ${l} ${h}`); c.setAttribute('width', l * z); c.setAttribute('height', h * z);
    c.insertAdjacentHTML('afterbegin', `<rect x="${x0}" y="${y0}" width="${l}" height="${h}" fill="${fond}"/>`);
    c.insertAdjacentHTML('beforeend', `<text x="${x0 + 16}" y="${y0 + 30}" font-size="20" font-family="serif" fill="${encre}">${esc('Autour de ' + f.n)}</text><text x="${x0 + 16}" y="${y0 + h - 34}" font-size="12" font-family="sans-serif" fill="${encre}">${esc(`Nexus, ${new Date().toLocaleDateString('fr-FR', { dateStyle: 'long' })}. Sources sur la fiche : ${location.origin}${location.pathname}#/fiche/${id}`)}</text><text x="${x0 + 16}" y="${y0 + h - 16}" font-size="12" font-family="sans-serif" fill="${encre}">Un lien montre un fait documenté. Il ne prouve ni complicité ni faute.</text>`);
    const im = new Image(); im.src = 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(new XMLSerializer().serializeToString(c));
    try { await im.decode(); const k = document.createElement('canvas'); k.width = l * z; k.height = h * z; k.getContext('2d').drawImage(im, 0, 0); const b = await new Promise(r => k.toBlob(r, 'image/png')), a = Object.assign(document.createElement('a'), { href: URL.createObjectURL(b), download: 'nexus-reseau.png' }); a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 4000); }
    catch { info.insertAdjacentHTML('beforeend', '<p class="note">Ce navigateur ne sait pas créer l’image. L’export CSV reste possible.</p>'); }
  };
  $$('[data-vue]', page).forEach(b => b.onclick = () => { forme_ = b.dataset.vue; $$('[data-vue]', page).forEach(x => x.setAttribute('aria-pressed', x === b)); rendre(); });
  $('#csv').onclick = () => {
    const c = s => `"${String(s ?? '').replace(/"/g, '""').replace(/^([=+\-@])/, "'$1")}"`;
    const t = '\ufeffacteur_1;acteur_2;type;debut;fin;relation\n' + [...A.values()].flatMap(e => e.L.map(r => [N.get(e.a).n, N.get(e.b).n, r.t, r.deb, r.fin, r.ph].map(c).join(';'))).join('\n') + `\n"Nexus, export du ${new Date().toISOString().slice(0, 10)}. Un lien ne prouve ni complicité ni faute."`;
    const a = Object.assign(document.createElement('a'), { href: URL.createObjectURL(new Blob([t], { type: 'text/csv' })), download: 'nexus-reseau.csv' }); a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 2000);
  };
  addEventListener('resize', () => { clearTimeout(redim); redim = setTimeout(() => forme_ === 'schema' && $('#monde') && cadrer(), 200); }, { signal: o.signal });
  rendre();
}

async function chemin(page, a, b, o) {
  page.innerHTML = '<p class="squelette">Recherche d’un chemin…</p>';
  const [I, G] = await Promise.all([index(true), lire('graphe.json')]); if (!o.actuel()) return;
  const ra = I.rang.get(a), rb = I.rang.get(b), exclus = new Set(['groupe', 'gouvernement', 'etudes', 'parrainage'].map(g => G.genres.indexOf(g)));
  if (ra == null || rb == null) { page.innerHTML = '<h1 tabindex="-1">Acteur introuvable</h1><p><a href="#/reseau">Recommencer</a></p>'; return; }
  const V = new Map(), E = G.aretes, ajout = (x, y) => { let s = V.get(x); if (!s) V.set(x, s = []); s.push(y); };
  for (let i = 0; i < E.length; i += 3) if (!exclus.has(E[i + 2])) { ajout(E[i], E[i + 1]); ajout(E[i + 1], E[i]); }
  const avant = new Map([[ra, null]]); let bord = [ra], ok = ra === rb;
  for (let d = 0; d < 3 && !ok; d++) { const suite = []; for (const x of bord) { if (x !== ra && (V.get(x)?.length || 0) > 250) continue; for (const y of V.get(x) || []) if (!avant.has(y)) { avant.set(y, x); suite.push(y); if (y === rb) ok = true; } } bord = suite; }
  const A = I.lignes[ra], B = I.lignes[rb]; o.titre(`${A[2]} et ${B[2]}`);
  if (!ok) { page.innerHTML = `<h1 tabindex="-1">${esc(A[2])} et ${esc(B[2])}</h1><p>Aucun chemin de trois relations ou moins dans le registre. Cela ne prouve pas l’absence de lien : le registre ne contient que des relations déclarées ou publiées.</p><p class="actions"><a class="bouton" href="#/reseau">Autre recherche</a></p>`; return; }
  const P = []; for (let x = rb; x != null; x = avant.get(x)) P.unshift(x);
  const F = []; for (const x of P) F.push(await fiche(I.lignes[x][0])); if (!o.actuel()) return;
  const etapes = F.slice(1).map((f, i) => { const r = (F[i].r || []).filter(r => r[2] === f.id && !['groupe', 'gouvernement', 'etudes', 'parrainage'].includes(r[0])); return r.map(x => phrase(F[i].n, x, f.n)); });
  page.innerHTML = `<h1 tabindex="-1">${esc(A[2])} et ${esc(B[2])}</h1><p class="intro">Un des chemins les plus courts, en ${etapes.length} relation${etapes.length > 1 ? 's' : ''}. D’autres peuvent exister.</p>
    <ol class="chrono">${F.map((f, i) => `<li><a href="#/fiche/${encodeURIComponent(f.id)}"><b>${esc(f.n)}</b></a><span class="note">${esc(f.s)}</span>${etapes[i] ? etapes[i].map(e => `<p>${esc(e)}.</p>`).join('') : ''}</li>`).join('')}</ol>
    <p class="avert">Un chemin montre des faits documentés mis bout à bout. Il ne prouve ni contact, ni influence, ni complicité entre les deux extrémités.</p><p class="actions"><a class="bouton creux" href="#/reseau">Autre recherche</a></p>`;
}
