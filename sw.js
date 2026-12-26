// En ligne, le site et ses données viennent toujours du réseau : personne ne doit rester sur une ancienne version. Le cache sert hors ligne ou quand le réseau tarde.
const V = 'nexus-3854787b9d';
const COQUILLE = ['./', 'app/style.css', 'app/theme.js', 'app/app.js', 'app/donnees.js', 'app/outils.js', 'app/reseau.js', 'app/eventail.js', 'app/vues.js', 'app/proche.js', 'app/societe.js', 'app/nommer.js', 'app/vivant.js', 'app/rendu.js', 'app/votes.js', 'app/public.js', 'app/argent.js', 'app/medias.js', 'app/affaires.js', 'app/elus.js', 'app/textes.js', 'app/programmes.js', 'app/registres.js', 'app/referendums.js', 'app/entreprises.js', 'app/etat.js', 'app/budget.js', 'app/accords.js', 'app/france.js', 'app/guide.js', 'app/commune.js', 'app/vivre.js', 'app/gouv.js', 'app/pays.js', 'app/autour.js', 'app/vie.js', 'app/monde.js', 'app/polices/source-serif.woff', 'app/polices/source-sans.woff2', 'app/icone.svg', 'pages/methode.html', 'pages/mentions.html', 'pages/corrections.html'];
const ATTENTE = 3500, depuisCache = new Set(); // onglets ouverts depuis le cache : tous leurs fichiers en viennent, pour ne pas mélanger deux versions
self.addEventListener('install', e => e.waitUntil(caches.open(V).then(c => c.addAll(COQUILLE.map(u => new Request(u, { cache: 'reload' })))).then(() => self.skipWaiting())));
self.addEventListener('activate', e => e.waitUntil((async () => {
  const k = await caches.keys(); await Promise.all(k.filter(x => x !== V && x.startsWith('nexus-')).map(x => caches.delete(x))); await self.clients.claim();
  // Les versions nexus-1 à nexus-9 gardaient l'ancien site tant qu'un onglet restait ouvert : on recharge ces onglets une seule fois.
  if (k.some(x => /^nexus-\d$/.test(x))) for (const c of await self.clients.matchAll({ type: 'window' })) c.navigate(c.url).catch(() => { });
})()));
async function donnees(req) {
  const c = await caches.open('donnees');
  try {
    const r = await fetch(req, { cache: 'no-cache' });
    if (r.ok) { c.put(req, r.clone()); const k = await c.keys(); if (k.length > 120) c.delete(k[0]); }
    else if (r.status === 404 || r.status === 410) c.delete(req); // retrait : la copie locale disparaît aussi
    return r;
  } catch (e) { const r = await c.match(req); if (r) return r; throw e; }
}
const copie = req => caches.match(req, { ignoreSearch: true });
async function page(e) {
  const secours = async () => { const r = await copie(e.request) || await copie('./'); if (r) depuisCache.add(e.resultingClientId); return r; };
  const reseau = fetch(e.request, { cache: 'no-cache' }); let minuteur;
  try { const r = await Promise.race([reseau, new Promise(f => { minuteur = setTimeout(f, ATTENTE); })]); if (r) return r; } catch { } finally { clearTimeout(minuteur); }
  return await secours() || reseau;
}
async function fichier(e) {
  if (depuisCache.has(e.clientId)) { const r = await copie(e.request); if (r) return r; }
  try { return await fetch(e.request, { cache: 'no-cache' }); } catch (x) { const r = await copie(e.request); if (r) return r; throw x; }
}
self.addEventListener('fetch', e => {
  const u = new URL(e.request.url);
  if (e.request.method !== 'GET' || u.origin !== location.origin) return;
  e.respondWith(u.pathname.includes('/donnees/') ? donnees(e.request) : e.request.mode === 'navigate' ? page(e) : fichier(e));
});
