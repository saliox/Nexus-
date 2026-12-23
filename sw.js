// Coquille en cache, données toujours cherchées sur le réseau d'abord : une correction doit primer sur une copie locale.
const V = 'nexus-7f8038ac50';
const COQUILLE = ['./', 'app/style.css', 'app/theme.js', 'app/app.js', 'app/donnees.js', 'app/outils.js', 'app/reseau.js', 'app/eventail.js', 'app/vues.js', 'app/vivant.js', 'app/rendu.js', 'app/votes.js', 'app/public.js', 'app/polices/source-serif.woff', 'app/polices/source-sans.woff2', 'app/icone.svg', 'pages/methode.html', 'pages/mentions.html', 'pages/corrections.html'];
self.addEventListener('install', e => e.waitUntil(caches.open(V).then(c => c.addAll(COQUILLE))));
self.addEventListener('message', e => { if (e.data === 'prendre') self.skipWaiting(); });
self.addEventListener('activate', e => e.waitUntil(caches.keys().then(k => Promise.all(k.filter(x => x !== V && x !== 'donnees').map(x => caches.delete(x)))).then(() => self.clients.claim())));
async function reseau(req) {
  const c = await caches.open('donnees');
  try {
    const r = await fetch(req, { cache: 'no-cache' });
    if (r.ok) { c.put(req, r.clone()); const k = await c.keys(); if (k.length > 120) c.delete(k[0]); }
    else if (r.status === 404 || r.status === 410) c.delete(req); // retrait : la copie locale disparaît aussi
    return r;
  } catch (e) { const r = await c.match(req); if (r) return r; throw e; }
}
self.addEventListener('fetch', e => {
  const u = new URL(e.request.url);
  if (e.request.method !== 'GET' || u.origin !== location.origin) return;
  if (u.pathname.includes('/donnees/')) return e.respondWith(reseau(e.request));
  e.respondWith(caches.match(e.request, { ignoreSearch: true }).then(r => r || fetch(e.request)));
});
