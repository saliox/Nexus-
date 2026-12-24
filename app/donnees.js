// Chargement des données, recherche tolérante. Aucune dépendance.
const cache = new Map();
export async function lire(chemin) {
  if (!cache.has(chemin)) cache.set(chemin, fetch('donnees/' + chemin).then(r => { if (!r.ok) throw Error(r.status); return r.json(); }).catch(e => { cache.delete(chemin); throw e; }));
  return cache.get(chemin);
}
export const norm = s => (s || '').replace(/œ/gi, 'oe').replace(/æ/gi, 'ae').normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().replace(/[^a-z0-9]+/g, ' ').trim();
// FNV-1a : même répartition que collecte/construire.py
const enc = new TextEncoder();
export function part(id) {
  let h = 0x811c9dc5;
  for (const o of enc.encode(id)) h = Math.imul(h ^ o, 0x01000193) >>> 0;
  return (h % 256).toString(16).padStart(2, '0');
}
export async function fiche(id) {
  const f = (await lire(`fiches/${part(id)}.json`))[id];
  if (!f) return null;
  if (f.gros && !f.r) f.r = await lire(`fiches/grandes/${f.gros}.json`);
  return f;
}
export const activites = async id => (await lire(`activites/${part(id)}.json`))[id] || [];

let idx, complet;
const ajouter = L => { for (const l of L) { idx.rang.set(l[0], idx.lignes.length); idx.lignes.push(l); const n = norm(l[2]); idx.plein.push(n); idx.mots.push((l[4] ? n + ' ' + norm(l[4]) : n).split(' ')); } };
// Les acteurs d'abord. Les organisations seulement citées arrivent ensuite, sans bloquer la première recherche.
export async function index(tout = false, suite = true) {
  if (!idx) { const { lignes, facettes, types } = await lire('index.json'); if (!idx) { idx = { lignes: [], facettes, types, rang: new Map(), mots: [], plein: [] }; ajouter(lignes); } }
  if (tout || suite) complet ||= lire('index-organisations.json').then(o => { ajouter(o.lignes.map(l => [l[0], 2, l[1], l[2] || 'Citée dans le répertoire des représentants d’intérêts', l[3], l[4], 1, -1])); idx.complet = true; }).catch(() => { complet = null; });
  if (tout) await complet;
  return idx;
}
function proche(a, b, max) { // distance d'édition bornée, inversion de lettres comprise
  if (Math.abs(a.length - b.length) > max) return max + 1;
  let p2, p = Array.from({ length: b.length + 1 }, (_, i) => i);
  for (let i = 1; i <= a.length; i++) {
    const c = [i]; let min = i;
    for (let j = 1; j <= b.length; j++) {
      c[j] = Math.min(p[j] + 1, c[j - 1] + 1, p[j - 1] + (a[i - 1] !== b[j - 1]));
      if (i > 1 && j > 1 && a[i - 1] === b[j - 2] && a[i - 2] === b[j - 1]) c[j] = Math.min(c[j], p2[j - 2] + 1);
      if (c[j] < min) min = c[j];
    }
    if (min > max) return max + 1;
    p2 = p; p = c;
  }
  return p[b.length];
}
const toutes = () => true;
export async function chercher(q, filtre = toutes, limite = 60) {
  const I = await index(filtre === toutes ? false : true), mots = norm(q).split(' ').filter(Boolean), nq = mots.join(' ');
  if (!mots.length) return { total: 0, lignes: [], approche: false };
  const passe = flou => {
    const out = [];
    for (let i = 0; i < I.lignes.length; i++) {
      const l = I.lignes[i]; if (!filtre(l)) continue;
      let s = 0;
      for (const m of mots) {
        let b = 0;
        for (const w of I.mots[i]) {
          if (w === m) { b = 3; break; }
          if (w.startsWith(m)) b = Math.max(b, 2);
          else if (flou && m.length > 3 && b < 1 && proche(m, w, m.length > 7 ? 2 : 1) <= (m.length > 7 ? 2 : 1)) b = 1;
        }
        if (!b) { s = -1; break; }
        s += b;
      }
      if (s < 0) continue;
      if (I.plein[i] === nq) s += 6; else if (I.plein[i].startsWith(nq)) s += 2;
      out.push([s * 4 + Math.log2(1 + l[5]) + (l[6] ? 1.5 : 0) + (l[1] === 6 ? 5 : 0), l]);
    }
    return out.sort((a, b) => b[0] - a[0]);
  };
  let r = passe(false), approche = false;
  if (r.length < 8 && !I.complet) { await complet; r = passe(false); }
  if (!r.length) { r = passe(true); approche = r.length > 0; }
  return { total: r.length, lignes: r.slice(0, limite).map(x => x[1]), approche };
}
