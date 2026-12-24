// Le registre en éventail : une teinte par branche, une case par fiche. Les noms apparaissent en zoomant. WebGL 2, sans bibliothèque.
import { familles, joli } from './vivant.js';
const TAU = Math.PI * 2, borne = (v, a, b) => Math.max(a, Math.min(b, v)), nb = n => n.toLocaleString('fr-FR'), hex = h => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16) / 255), mele = (a, b, k) => a.map((v, i) => v + (b[i] - v) * k), e = s => String(s ?? '').replace(/[&<>"']/g, x => `&#${x.charCodeAt(0)};`);
// Une teinte par type de fiche, la même partout sur le site.
const TEINTES = { personne: 'pe', parti: 'or', organisation: 'or', representant: 'ri', institution: 'in', dossier: 'do', decision: 'do', media: 'me', proprietaire: 'me', sondage: 'so', vote: 'vo', verif: 've', force: 'fo' };
const COURTS = { 'Médias et milliardaires': 'Médias', 'Affirmations vérifiées': 'Vérifications', 'Présidentielle 2027': 'Présidentielle', 'Travail parlementaire': 'Travail', 'Déclarations publiques': 'Déclarations', 'Intérêts déclarés': 'Intérêts', 'Partis et groupes': 'Partis' };
const compacter = s => s.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().replace(/[^a-z0-9]+/g, ' ').trim();

/* ---------- mise en place : branches, groupes, puis cases de même proportion ---------- */
// B = [{cle, nom, type, q, lien, vide, groupes: [{nom, lien, n, items?: [[id, nom, sous]]}]}]
export function disposer(B, a0, a1, profil) {
  const [R0, R1, R2] = profil, C = [], sens = a1 > a0 ? 1 : -1, total = Math.abs(a1 - a0), pb = b => b.groupes.reduce((s, g) => s + g.n, 0), large = profil[3] || .17, poidsB = B.map(b => b.vide ? 9 : profil[3] ? 13 + Math.pow(pb(b), .6) * 2 : 17 + Math.pow(pb(b), .5) * .56), sB = poidsB.reduce((s, x) => s + x, 0), grand = Math.max(...B.map(pb), 1);
  let a = a0; const ajoute = o => { o.i = C.length; C.push(o); return o; };
  B.forEach((b, k) => {
    const da = poidsB[k] / sB * total, x0 = a, x1 = a + sens * da; a = x1; const seul = b.groupes.length < 2, br = ajoute({ g: 'branche', b: k, a0: Math.min(x0, x1), a1: Math.max(x0, x1), r0: R0, r1: R1, nom: b.nom, sous: b.vide ? 'aucune donnée' : b.q ? nb(b.q) : '', type: b.type, vide: b.vide, lien: b.lien, id: b.id });
    if (b.vide) return;
    const poidsG = b.groupes.map(g => 1.4 + Math.pow(g.n, .62)), sG = poidsG.reduce((s, x) => s + x, 0); let c = x0;
    b.groupes.forEach((g, j) => {
      const dg = poidsG[j] / sG * da, y0 = c, y1 = c + sens * dg, g0 = Math.min(y0, y1), g1 = Math.max(y0, y1); c = y1; let r = seul ? R1 : R2;
      const gr = seul ? br : ajoute({ g: 'groupe', b: k, k: j, a0: g0, a1: g1, r0: R1, r1: R2, nom: g.nom, sous: nb(g.n), type: b.type, lien: g.lien });
      if (!g.n) return;
      // Les cases gardent la même proportion : la place disponible fixe leur taille. Plus un groupe est fourni, plus il s'étend.
      const bout = r + (1 - r) * (profil[3] ? 1 : .3 + .7 * Math.pow(g.n / grand, .24)), larg = g1 - g0, corps = profil[3] || g.n < 5 ? g.n : Math.ceil(g.n * .82), remplir = w => { let q = r, n = 0, L = []; while (n < corps && L.length < 90) { const f = w * Math.pow(.975, L.length), cap = Math.max(1, Math.min(corps - n, Math.round(larg * (q + f * 3) / f))), h = Math.min(large, f * (profil[3] ? 9 : 6.5)); L.push([q, q + h, cap]); q += h; n += cap; } return [q, L]; };
      let lo = .0002, hi = profil[3] ? .3 : .06; for (let t = 0; t < 26; t++) { const m = (lo + hi) / 2; remplir(m)[0] > r + (bout - r) * (profil[3] ? .98 : .86) ? hi = m : lo = m; }
      const [q, L] = remplir(lo); let n = 0; for (const [p0, p1, cap] of L) for (let i = 0; i < cap; i++) { const u = sens > 0 ? i : cap - 1 - i; ajoute({ g: 'case', b: k, k: j, n: n++, a0: g0 + larg * u / cap, a1: g0 + larg * (u + 1) / cap, r0: p0, r1: p1, type: b.type }); }
      // La frange : les fiches restantes, rangées par ordre alphabétique autour de l'arc. Les pointes sont les initiales les plus courantes.
      const reste = g.n - n; if (reste > 0) { const der = L[L.length - 1], cols = Math.max(1, Math.min(reste, Math.round(der[2] * .9))), h = (der[1] - der[0]) * .92, piles = new Uint16Array(cols), plafond = Math.max(2, Math.ceil(reste / cols * 1.4), Math.min(Math.ceil(reste / cols * 2.6), Math.floor(.15 / h))), ordre = g.items ? g.items.slice(n).map((x, i) => [compacter(x[1].split(' ').slice(-1)[0]), i]).sort((x, y) => x[0] < y[0] ? -1 : 1) : null; const rang = s => { let v = 0; for (let i = 0; i < 3; i++) v = v * 27 + borne((s.charCodeAt(i) || 96) - 96, 0, 26); return v / 19683; };
        for (let i = 0; i < reste; i++) { const base = ordre ? borne(rang(ordre[i][0]) * cols | 0, 0, cols - 1) : (i * .6180339887 % 1) * cols | 0; let m = base; for (let d = 1; piles[m] >= plafond && d < cols; d++) { if (base + d < cols && piles[base + d] < plafond) m = base + d; else if (base - d >= 0 && piles[base - d] < plafond) m = base - d; } const p = piles[m]++; ajoute({ g: 'case', b: k, k: j, n: n + (ordre ? ordre[i][1] : i), a0: g0 + larg * m / cols, a1: g0 + larg * (m + 1) / cols, r0: q + h * p, r1: q + h * (p + 1), type: b.type }); }
      }
      if (seul) br.unique = g;
    });
  });
  return C;
}

/* ---------- dessin ---------- */
const VS = `#version 300 es
precision highp float;layout(location=0)in vec2 p;layout(location=1)in vec4 b;layout(location=2)in vec4 c;uniform vec2 t,o;uniform float s,q,m;out vec2 v;flat out vec4 k;flat out vec4 d;
void main(){float a=m+(p.x-m)*q,r=p.y*mix(.86,1.,q);vec2 x=o+vec2(cos(a),-sin(a))*r*s;gl_Position=vec4(x.x/t.x*2.-1.,1.-x.y/t.y*2.,0.,1.);v=p;k=b;d=c;}`;
const FS = `#version 300 es
precision highp float;in vec2 v;flat in vec4 k;flat in vec4 d;uniform float s,h,al;uniform vec3 f,n;out vec4 z;
void main(){float w=(k.y-k.x)*v.y*s,g=(k.w-k.z)*s,l=min(min(v.x-k.x,k.y-v.x)*v.y,min(v.y-k.z,k.w-v.y))*s;float t=(1.-smoothstep(.35,1.05,l))*smoothstep(2.2,8.,min(w,g));vec3 c=mix(d.rgb,f,t*.92);if(h>=0.&&abs(d.a-h)<.5){c=mix(d.rgb,n,.16);c=mix(c,n,1.-smoothstep(.9,1.7,l));}z=vec4(c,1.)*al;}`;
function pinceau(cv) {
  const g = cv.getContext('webgl2', { antialias: true, premultipliedAlpha: true, alpha: true, powerPreference: 'low-power' }); if (!g) return null;
  const P = g.createProgram(); for (const [t, s] of [[g.VERTEX_SHADER, VS], [g.FRAGMENT_SHADER, FS]]) { const x = g.createShader(t); g.shaderSource(x, s); g.compileShader(x); if (!g.getShaderParameter(x, g.COMPILE_STATUS)) { console.error(g.getShaderInfoLog(x)); return null; } g.attachShader(P, x); } g.linkProgram(P); g.useProgram(P);
  const U = {}; for (const n of ['t', 'o', 's', 'q', 'm', 'h', 'al', 'f', 'n']) U[n] = g.getUniformLocation(P, n); g.enable(g.BLEND); g.blendFunc(g.ONE, g.ONE_MINUS_SRC_ALPHA);
  return {
    taille(w, h) { cv.width = w; cv.height = h; g.viewport(0, 0, w, h); },
    scene(C, couleur) {
      let n = 0; for (const c of C) n += Math.max(1, Math.ceil((c.a1 - c.a0) / .022)) * 6; const V = new Float32Array(n * 10); let i = 0;
      for (const c of C) { const S = Math.max(1, Math.ceil((c.a1 - c.a0) / .022)), k = couleur(c); for (let s = 0; s < S; s++) { const x = c.a0 + (c.a1 - c.a0) * s / S, y = c.a0 + (c.a1 - c.a0) * (s + 1) / S; for (const [a, r] of [[x, c.r0], [y, c.r0], [x, c.r1], [x, c.r1], [y, c.r0], [y, c.r1]]) { V[i++] = a; V[i++] = r; V[i++] = c.a0; V[i++] = c.a1; V[i++] = c.r0; V[i++] = c.r1; V[i++] = k[0]; V[i++] = k[1]; V[i++] = k[2]; V[i++] = c.i; } } }
      const a = g.createVertexArray(), b = g.createBuffer(); g.bindVertexArray(a); g.bindBuffer(g.ARRAY_BUFFER, b); g.bufferData(g.ARRAY_BUFFER, V, g.STATIC_DRAW); [[0, 2, 0], [1, 4, 8], [2, 4, 24]].forEach(([l, t, d]) => { g.enableVertexAttribArray(l); g.vertexAttribPointer(l, t, g.FLOAT, false, 40, d); });
      return { a, n, jeter() { g.deleteVertexArray(a); g.deleteBuffer(b); } };
    },
    image(L, w, h, fond, encre) { g.clearColor(0, 0, 0, 0); g.clear(g.COLOR_BUFFER_BIT); g.uniform2f(U.t, w, h); g.uniform3fv(U.f, fond); g.uniform3fv(U.n, encre); for (const x of L) { g.uniform2f(U.o, x.x, x.y); g.uniform1f(U.s, x.s); g.uniform1f(U.q, x.q); g.uniform1f(U.m, x.m); g.uniform1f(U.h, x.h ?? -1); g.uniform1f(U.al, x.al); g.bindVertexArray(x.scene.a); g.drawArrays(g.TRIANGLES, 0, x.scene.n); } }
  };
}

/* ---------- la page ---------- */
export function monter(boite, { lire, fiche, ouvrir, montrerFiche, informer }) {
  boite.innerHTML = `<canvas class="aplat" aria-hidden="true"></canvas><canvas class="noms" tabindex="0" role="img" aria-label="Éventail du registre. La même liste est donnée en texte juste après. Flèches pour se déplacer, plus et moins pour zoomer."></canvas><header class="tete"></header><p class="bulle" hidden></p><div class="outils-r"><button type="button" class="pil" data-z="-1" aria-label="Dézoomer">−</button><button type="button" class="pil n" data-z="0" aria-label="Revenir à la vue entière">100 %</button><button type="button" class="pil" data-z="1" aria-label="Zoomer">+</button></div><div class="lecteur" aria-live="polite"></div>`;
  const $ = s => boite.querySelector(s), cv = $('.noms'), g = cv.getContext('2d'), rendu = pinceau($('.aplat')); if (!rendu) { boite.innerHTML = ''; return null; }
  const calme = matchMedia('(prefers-reduced-motion:reduce)').matches; let W = 1, H = 1, dpr = 1, vues = [], z = 1, zc = 1, pan = { x: 0, y: 0 }, pc = { x: 0, y: 0 }, base = { x: 0, y: 0, r: 100, a0: 0, a1: 1, profil: [] }, vif = false, survol = null, sale = true, tour = 0, T = {}, noms, structure, dessus = null, tPrec = 0;
  const etroit = () => W < H * 1.05, vue = () => vues[vues.length - 1];
  function couleurs() { const s = getComputedStyle(document.documentElement), v = n => hex((s.getPropertyValue(n).trim() || '#888888')); T = { fond: v('--fond'), encre: v('--encre'), encre2: s.getPropertyValue('--encre2').trim(), noir: s.getPropertyValue('--encre').trim(), sombre: document.documentElement.dataset.theme !== 'clair' }; for (const k of ['pe', 'or', 'ri', 'in', 'do', 'me', 'so', 'vo', 've', 'fo']) T[k] = v('--' + k); }
  // Plus une case est loin du centre, plus sa teinte s'éclaircit. Une branche sans donnée reste presque blanche.
  const teinte = c => { const t = T[TEINTES[c.type]] || T.in, k = c.vide ? .82 : c.g === 'branche' ? 0 : c.g === 'groupe' ? .13 : .18 + .42 * borne((c.r0 - .4) / .6, 0, 1) + (c.i % 2) * .035; return mele(t, T.fond, k); };
  function cadre() {
    const haut = document.querySelector('.haut').getBoundingClientRect().bottom, tete = $('.tete').offsetHeight, bas = document.querySelector('.vues')?.offsetHeight || 0, y0 = haut + tete + 6, y1 = H - bas - 74, h = Math.max(200, y1 - y0);
    if (etroit()) { const demi = 1.33, r = Math.min(W - 14, (h + 34) / 2 / Math.sin(demi)); base = { x: 0, y: y0 + h / 2 - 12, r, a0: demi, a1: -demi, profil: [.12, .5, .59] }; }
    else { const demi = 1.72, L = document.body.classList.contains('feuillet') ? W - document.querySelector('main').offsetWidth - 16 : W, r = Math.min(L * .47, (H - haut - bas - 60) / (1 + .16)), x = L / 2; base = { x, y: haut + 8 + r + Math.max(0, (H - haut - bas - 60 - r * 1.16) / 2), r, a0: Math.PI / 2 + demi, a1: Math.PI / 2 - demi, profil: [.09, .27, .36] }; }
  }
  const ou = (a, r) => { const s = base.r * zc; return [base.x + pc.x + Math.cos(a) * r * s, base.y + pc.y - Math.sin(a) * r * s]; };
  function chercher(x, y) { const X = x - base.x - pc.x, Y = -(y - base.y - pc.y), s = base.r * zc, r = Math.hypot(X, Y) / s; if (r < base.profil[0]) return 'coeur'; let a = Math.atan2(Y, X); const v = vue(); if (!v) return null; for (const t of [a, a + TAU, a - TAU]) { const c = v.C.find(c => t >= c.a0 && t < c.a1 && r >= c.r0 && r < c.r1); if (c) return c; } return null; }

  /* contenu */
  const items = (v, c) => v.B[c.b].groupes[c.g === 'branche' ? 0 : c.k]?.items?.[c.n];
  async function plante(id) {
    if (id === 'racine') { structure ||= await lire('eventail.json'); const B = structure.branches.map(([cle, nom, type, lien, G]) => ({ id: cle, nom, type, lien, q: G.reduce((s, x) => s + x[2], 0), groupes: G.map(([n, l, k], j) => ({ nom: n, lien: l, n: k, items: noms?.[cle]?.[j] })) })); return { id, nom: 'Qui est lié à qui ?', B, sous: `${nb(B.reduce((s, b) => s + b.q, 0))} fiches sur les élus, les partis, les entreprises et les médias. Touche une couleur pour entrer.` }; }
    const f = await fiche(id); if (!f) return null; const F = familles(f), lien = '#/fiche/' + encodeURIComponent(id);
    return { id, f, nom: f.t === 'dossier' ? f.n.split(' : ')[0] : joli(f.n), sous: f.s, B: F.map(x => ({ id: x.nom, nom: x.nom, type: x.type, q: x.q, vide: !x.q, lien, groupes: [{ nom: x.nom, n: x.items.length, items: x.items.map(n => [n.id || n.h || null, n.nom, n.sous || '', n.type]) }] })) };
  }
  function poser(P) { const C = disposer(P.B, base.a0, base.a1, P.f ? [base.profil[0], base.profil[1], base.profil[1], .52] : base.profil); return { ...P, C, scene: rendu.scene(C, c => teinte(P.f && c.g === 'case' ? { ...c, type: items(P.B ? { B: P.B } : P, c)?.[3] || c.type } : c)) }; }
  async function montrer(id) {
    const t = ++tour; boite.classList.add('charge'); let P; try { P = await plante(id); } catch { P = null; } if (t !== tour) return; boite.classList.remove('charge'); if (!P) { informer('Cette fiche n’a pas pu être chargée.'); if (!vues.length && id !== 'racine') await montrer('racine'); return; }
    titrer(P); cadre(); const n = poser(P); n.ne = performance.now(); for (const v of vues) v.fin ??= n.ne; vues.push(n); vers(1, 0, 0, true); survol = null; bulle(null); sale = true;
    if (id === 'racine' && !noms) new Promise(f => (window.requestIdleCallback || setTimeout)(f, { timeout: 1500 })).then(() => lire('eventail-noms.json')).then(N => { noms = N; const v = vue(); if (v?.id !== 'racine') return; v.B.forEach(b => b.groupes.forEach((g, j) => { g.items = N[b.id]?.[j]; })); const m = poser(v); v.scene.jeter(); v.C = m.C; v.scene = m.scene; sale = true; }).catch(() => { });
  }
  function titrer(P) {
    const f = P.f, h = i => '#/?de=' + encodeURIComponent(i), aller = x => !x ? null : x.startsWith('#') || x.startsWith('http') ? x : h(x);
    $('.tete').innerHTML = `${f ? '<a class="pil retour" href="#/">‹ Réseau</a>' : ''}${f ? '' : '<p class="marque">Nexus</p>'}<h1 tabindex="-1">${e(P.nom)}</h1><p>${e(P.sous)}</p>${f ? '' : '<p class="actions"><a class="bouton creux" href="#/guide">Par où commencer ?</a></p>'}${f ? `<p class="actions"><button type="button" class="bouton" data-fiche>Ouvrir la fiche</button><a class="bouton creux" href="#/reseau?de=${encodeURIComponent(P.id)}">Liste et chemins</a></p>` : ''}`;
    $('.lecteur').innerHTML = `<ul>${P.B.map(b => `<li>${b.vide ? `${e(b.nom)} : aucune donnée` : `<a href="${e(b.lien)}">${e(b.nom)}</a> : ${nb(b.q)}`}${f && b.groupes[0]?.items ? `<ul>${b.groupes[0].items.slice(0, 40).map(x => `<li>${aller(x[0]) ? `<a href="${e(aller(x[0]))}">${e(x[1])}</a>` : e(x[1])}${x[2] ? ', ' + e(x[2]) : ''}</li>`).join('')}</ul>` : b.groupes.length > 1 ? `<ul>${b.groupes.map(g => `<li>${g.lien ? `<a href="${e(g.lien)}">${e(g.nom)}</a>` : e(g.nom)} : ${nb(g.n)}</li>`).join('')}</ul>` : ''}</li>`).join('')}</ul>`;
  }

  /* mouvement */
  const zMax = () => { const v = vue(); if (!v) return 10; let m = 1; for (const c of v.C) if (c.g === 'case') m = Math.min(m, (c.a1 - c.a0) * c.r0); return borne(24 / (m * base.r), 3, 90); };
  function vers(k, x, y, net) { z = borne(k, .8, zMax()); pan = { x, y }; const s = base.r * z, mx = W / 2, my = H / 2; const bx = base.x + pan.x, by = base.y + pan.y; pan.x += borne(bx, mx - s, mx + s * .9) - bx; pan.y += borne(by, my - s, my + s) - by; if (z <= 1) pan = { x: 0, y: 0 }; if (net || calme) { zc = z; pc = { ...pan }; } sale = true; boite.classList.toggle('pres', z > 1.3); $('[data-z="0"]').textContent = Math.round(z * 100).toLocaleString('fr-FR') + ' %'; }
  const zoomer = (f, X, Y, net) => { const k = borne(z * f, .8, zMax()), q = k / z, x = X - base.x - pan.x, y = Y - base.y - pan.y; vers(k, pan.x + x * (1 - q), pan.y + y * (1 - q), net); };
  function viser(c, part = .62) { const a = (c.a0 + c.a1) / 2, r1 = c.g === 'case' ? c.r1 : 1, r0 = c.r0, haut = (c.a1 - c.a0) * (r0 + r1) / 2, k = Math.min(H * part / (haut * base.r), Math.min(W, 900) * (c.g === 'case' ? .5 : .95) / ((r1 - r0) * base.r)), s = base.r * borne(k, 1, zMax()), r = (r0 + r1) / 2; vers(k, W / 2 - Math.cos(a) * r * s - base.x, H / 2 + Math.sin(a) * r * s - base.y); }
  function toucher(c, souris) {
    if (c === 'coeur') { const v = vue(); if (v?.f) montrerFiche(v.id); else vers(1, 0, 0); return; } if (!c) { bulle(null); survol = null; sale = true; return; }
    const v = vue(), hauteur = (c.a1 - c.a0) * c.r0 * base.r * z;
    if (c.g !== 'case') { if (c.vide) return informer(`${c.nom} : aucune donnée dans les sources suivies.`); if (dessus === c.i && z > 1.02 && c.lien && !v.f) { location.hash = c.lien; return; } dessus = c.i; survol = c.i; viser(c, .8); bulle(c); return; }
    const x = items(v, c); if (!x) return; if (!souris && hauteur < 15 && dessus !== c.i) { dessus = c.i; survol = c.i; viser(c, .05); bulle(c); return; }
    dessus = c.i; if (!x[0]) return informer([x[1], v.f ? x[2] : ''].filter(Boolean).join(', ') + '.'); if (x[0].startsWith('#')) { location.hash = x[0]; return; } if (x[0].startsWith('http')) return informer([x[1], x[2]].filter(Boolean).join(', ') + '.', x[0]); survol = c.i; sale = true; v.f ? ouvrir(x[0]) : montrerFiche(x[0]);
  }
  function bulle(c) { const b = $('.bulle'); if (!c) { b.hidden = true; return; } const v = vue(), x = c.g === 'case' ? items(v, c) : [0, c.nom, c.sous]; if (!x) { b.hidden = true; return; } b.textContent = [x[1], v.f || c.g !== 'case' ? x[2] : ''].filter(Boolean).join(', '); b.hidden = false; b.c = c; suivre(); }
  function suivre() { const b = $('.bulle'); if (b.hidden || !b.c) return; const c = b.c, [x, y] = ou((c.a0 + c.a1) / 2, (c.r0 + c.r1) / 2), w = b.offsetWidth, h = Math.min(60, (c.a1 - c.a0) * c.r1 * base.r * zc / 2); b.style.transform = `translate(${borne(x - w / 2, 8, W - w - 8)}px,${borne(y - h - 44, 60, H - 120)}px)`; }

  /* une image */
  function noter(c, x, sous, S, t) {
    const am = (c.a0 + c.a1) / 2, rm = (c.r0 + c.r1) / 2, [X, Y] = ou(am, rm), long = (c.r1 - c.r0) * S, haut = (c.a1 - c.a0) * rm * S; if (X < -long || X > W + long || Y < -long || Y > H + long) return 0;
    const arc = c.g !== 'case' && haut > long * 1.5 && !etroit(), L = arc ? haut : long, E = arc ? long : haut, max = c.g === 'branche' ? (etroit() ? 17 : 19) * borne(z, 1, 1.5) : c.g === 'groupe' ? 15.5 : 17, taille = Math.min(max, E * .72); if (taille < 8.2 || L < 26) return 0;
    const serif = `${c.g === 'branche' ? 500 : 400} 20px Titrage`; g.font = serif; t.larg ??= new Map(); if (c.g === 'branche' && COURTS[x] && g.measureText(x).width / 20 * taille > L - 20) x = COURTS[x]; const cle = c.g + x; let w = t.larg.get(cle); if (w === undefined) { w = g.measureText(x).width / 20; t.larg.set(cle, w); } const marge = 10, dispo = L - marge * 2; let s = taille, lignes = [x];
    if (w * s > dispo) { const mots = x.split(' '); if (mots.length > 1 && E > s * 2.5) { let k = 1, mieux = 1e9; for (let i = 1; i < mots.length; i++) { const m = Math.max(g.measureText(mots.slice(0, i).join(' ')).width, g.measureText(mots.slice(i).join(' ')).width); if (m < mieux) { mieux = m; k = i; } } lignes = [mots.slice(0, k).join(' '), mots.slice(k).join(' ')]; w = mieux / 20; s = Math.min(s, E / 2.6); } if (w * s > dispo) s = Math.max(c.g === 'branche' ? 10.5 : 8.2, dispo / w); }
    if (c.g !== 'branche' && w * s > dispo * (z < 1.6 ? 1.04 : 1.7)) return 0;
    if (w * s > dispo + 2) lignes = lignes.map(l => { let k = l.length; while (k > 3 && g.measureText(l.slice(0, k) + '…').width / 20 * s > dispo) k--; return k < l.length ? l.slice(0, k).trim() + '…' : l; });
    let ang = -am + (arc ? Math.PI / 2 : 0); while (ang > Math.PI / 2 + .001) ang -= Math.PI; while (ang < -Math.PI / 2 - .001) ang += Math.PI; const deux = sous && E > s * (lignes.length + 1) * 1.32, n = lignes.length + (deux ? .86 : 0);
    g.save(); g.translate(X, Y); g.rotate(ang); g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillStyle = c.vide ? T.encre2 : T.noir; g.globalAlpha = t.al * borne((s - 7.6) / 2, 0, 1); g.font = `${c.g === 'branche' ? 500 : 400} ${s}px Titrage`; lignes.forEach((l, i) => g.fillText(l, 0, (i - (n - 1) / 2) * s * 1.12)); if (deux) { g.font = `400 ${Math.max(9, s * .74)}px "Source Sans 3"`; g.fillStyle = T.encre2; let q = sous; while (q.length > 4 && g.measureText(q).width > dispo) q = q.slice(0, -4).trim() + '…'; g.fillText(q, 0, ((n - 1) / 2) * s * 1.12 + 1); } g.restore(); return 1;
  }
  function peindre(t) {
    const v = vue(); if (!v) return; const S = base.r * zc, x = base.x + pc.x, y = base.y + pc.y, L = []; let anime = false;
    for (const u of vues) { const q = calme ? 1 : borne((t - u.ne) / 620, 0, 1), o = u.fin === undefined ? 1 : 1 - borne((t - u.fin) / 260, 0, 1); if (q < 1 || o < 1) anime = true; if (o <= 0) { u.scene.jeter(); u.mort = 1; continue; } L.push({ scene: u.scene, x: x * dpr, y: y * dpr, s: S * dpr, q: 1 - (1 - q) ** 3, m: (base.a0 + base.a1) / 2, h: u === v ? survol ?? -1 : -1, al: Math.min(o, .2 + q * .8) }); u.o = o; u.q = q; } vues = vues.filter(u => !u.mort);
    rendu.image(L, W * dpr, H * dpr, T.fond, T.encre); g.setTransform(dpr, 0, 0, dpr, 0, 0); g.clearRect(0, 0, W, H); v.al = borne((v.q - .55) / .45, 0, 1);
    if (v.al > 0) { let n = 0; for (const c of v.C) { if (c.g !== 'case') noter(c, c.nom, c.sous, S, v); else if ((c.a1 - c.a0) * c.r1 * S > 11 && n < 420) { const i = items(v, c); if (i) n += noter(c, i[1], v.f ? i[2] : '', S, v); } } }
    // le cœur
    const r = base.profil[0] * S - 3, cx = x, cy = y; if (cx > -r && cx < W + r && cy > -r && cy < H + r) { g.globalAlpha = 1; g.beginPath(); g.arc(cx, cy, r, 0, TAU); g.fillStyle = T.sombre ? '#22241E' : '#FFFFFF'; g.fill(); const i = v.f ? initiales(v.nom) : 'N', tx = etroit() ? Math.max(cx + r * .42, 14) : cx; g.fillStyle = T.noir; g.textAlign = 'center'; g.textBaseline = 'middle'; g.font = `400 ${r * (etroit() ? .5 : .72)}px Titrage`; g.fillText(i, tx, cy + r * .04); }
    suivre(); return anime;
  }
  const initiales = n => n.split(' ').filter(m => /^\p{Lu}/u.test(m)).map(m => m[0]).slice(0, 2).join('') || n[0];
  function boucle(t) { if (!vif) return; requestAnimationFrame(boucle); const dt = Math.min(.05, (t - tPrec) / 1000); tPrec = t; const k = 1 - Math.exp(-dt * 11), dz = Math.abs(zc / z - 1), dp = Math.abs(pc.x - pan.x) + Math.abs(pc.y - pan.y); if (dz > .0006 || dp > .3) { const avant = zc; zc *= Math.pow(z / zc, k); if (dz > .0006) { const u = (zc - avant) / ((z - avant) || 1); pc.x += (pan.x - pc.x) * u; pc.y += (pan.y - pc.y) * u; } else { pc.x += (pan.x - pc.x) * k; pc.y += (pan.y - pc.y) * k; } sale = true; } else if (zc !== z || dp) { zc = z; pc = { ...pan }; sale = true; } if (sale) { sale = false; if (peindre(t)) sale = true; } }

  /* gestes */
  const doigts = new Map(), ici = e => { const r = cv.getBoundingClientRect(); return [e.clientX - r.left, e.clientY - r.top]; }; let bouge = 0, elan = { x: 0, y: 0 };
  cv.addEventListener('pointerdown', e => { try { cv.setPointerCapture(e.pointerId); } catch { } doigts.set(e.pointerId, ici(e)); bouge = 0; document.activeElement?.blur?.(); });
  cv.addEventListener('pointermove', e => { const p = doigts.get(e.pointerId), q = ici(e); if (!p) { if (e.pointerType !== 'mouse') return; const c = chercher(...q), i = c && c !== 'coeur' ? c.i : null; cv.style.cursor = c ? 'pointer' : 'grab'; if (i !== survol) { survol = i; bulle(i === null ? null : c); sale = true; } return; } const dx = q[0] - p[0], dy = q[1] - p[1]; if (doigts.size === 1) { bouge += Math.hypot(dx, dy); if (bouge > 8) { vers(z, pan.x + dx, pan.y + dy, true); elan = { x: dx, y: dy }; } } else { const o = [...doigts].find(([k]) => k !== e.pointerId)[1]; zoomer(Math.hypot(q[0] - o[0], q[1] - o[1]) / (Math.hypot(p[0] - o[0], p[1] - o[1]) || 1), (q[0] + o[0]) / 2, (q[1] + o[1]) / 2, true); vers(z, pan.x + dx / 2, pan.y + dy / 2, true); bouge = 99; } doigts.set(e.pointerId, q); });
  const lever = e => { if (!doigts.delete(e.pointerId) || doigts.size) return; if (bouge < 9 && e.type === 'pointerup') toucher(chercher(...ici(e)), e.pointerType === 'mouse'); else if (bouge > 8 && bouge < 98 && z > 1) vers(z, pan.x + elan.x * 7, pan.y + elan.y * 7); elan = { x: 0, y: 0 }; }; cv.addEventListener('pointerup', lever); cv.addEventListener('pointercancel', lever); cv.addEventListener('pointerleave', e => { if (e.pointerType === 'mouse' && !doigts.size) { survol = null; bulle(null); sale = true; } });
  cv.addEventListener('wheel', e => { e.preventDefault(); zoomer(Math.exp(-e.deltaY * (e.ctrlKey ? .01 : .0022)), ...ici(e)); }, { passive: false });
  cv.addEventListener('keydown', e => { const d = { ArrowLeft: [80, 0], ArrowRight: [-80, 0], ArrowUp: [0, 80], ArrowDown: [0, -80] }[e.key]; if (d) vers(z, pan.x + d[0], pan.y + d[1]); else if (e.key === '+' || e.key === '=') zoomer(1.5, W / 2, H / 2); else if (e.key === '-') zoomer(1 / 1.5, W / 2, H / 2); else if (e.key === '0' || e.key === 'Escape') vers(1, 0, 0); else return; e.preventDefault(); });
  boite.addEventListener('click', e => { const b = e.target.closest('[data-z]'); if (b) { +b.dataset.z ? zoomer(+b.dataset.z > 0 ? 1.8 : 1 / 1.8, W / 2, H / 2) : vers(1, 0, 0); } if (e.target.closest('[data-fiche]')) montrerFiche(vue().id); });
  function toile() { const r = boite.getBoundingClientRect(); if (!r.width) return; W = r.width; H = r.height; dpr = Math.min(2, devicePixelRatio || 1); cv.width = W * dpr; cv.height = H * dpr; rendu.taille(W * dpr, H * dpr); cadre(); for (const v of vues) { const m = poser(v); v.scene.jeter(); v.C = m.C; v.scene = m.scene; } vers(z, pan.x, pan.y, true); }
  new ResizeObserver(() => vif && toile()).observe(boite); new MutationObserver(() => { couleurs(); if (vif) toile(); }).observe(document.documentElement, { attributes: true, attributeFilter: ['data-theme'] }); couleurs(); document.fonts?.load?.('400 20px Titrage').then(() => { for (const v of vues) v.larg = null; sale = true; });
  // la fiche s'ouvre à droite : l'éventail se décale au lieu de passer dessous
  function recadrer() { if (!vif || !vue()) return; const a = { ...base }; cadre(); pc.x += a.x - base.x; pc.y += a.y - base.y; zc *= a.r / base.r; bulle(null); sale = true; }
  return { montrer, recadrer, reveiller() { if (vif) return; vif = true; toile(); tPrec = performance.now(); requestAnimationFrame(boucle); }, dormir() { vif = false; }, etat: () => ({ z, W, H, base, cases: vue()?.C.length, noms: !!noms }), trouver: nom => { const v = vue(); return v.C.find(c => (c.g === 'case' ? items(v, c)?.[1] : c.nom) === nom); }, ecran: c => ou((c.a0 + c.a1) / 2, (c.r0 + c.r1) / 2), viser };
}
