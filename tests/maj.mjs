// Un visiteur déjà venu doit voir la version en ligne, même s'il recharge un onglet resté ouvert. Chromium, HTTPS local avec certificat jetable.
import https from 'node:https'; import fs from 'node:fs'; import os from 'node:os'; import path from 'node:path'; import { execFileSync } from 'node:child_process'; import { fileURLToPath } from 'node:url'; import { createRequire } from 'node:module';
const { chromium } = createRequire(import.meta.url)(process.env.PW || 'playwright'), R = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..'), tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'nexus-'));
execFileSync('openssl', ['req', '-x509', '-newkey', 'rsa:2048', '-nodes', '-keyout', `${tmp}/k`, '-out', `${tmp}/c`, '-days', '2', '-subj', '/CN=localhost'], { stdio: 'ignore' });
const T = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.woff2': 'font/woff2', '.svg': 'image/svg+xml' }, VIEUX = fs.readFileSync(path.join(R, 'tests/anciens/sw.js'), 'utf8');
let etape = 0, lent = 0; // 0 et 1 : deux anciennes versions, 2 : la version à publier
const srv = https.createServer({ key: fs.readFileSync(`${tmp}/k`), cert: fs.readFileSync(`${tmp}/c`) }, (q, r) => {
  const u = decodeURIComponent(q.url.split('?')[0]), f = path.join(R, u.endsWith('/') ? u + 'index.html' : u), envoi = b => setTimeout(() => { r.writeHead(200, { 'Content-Type': T[path.extname(f)] || 'application/octet-stream', 'Cache-Control': 'max-age=600' }); r.end(b); }, lent);
  if (u === '/sw.js' && etape < 2) return envoi(etape ? VIEUX.replace('nexus-6', 'nexus-8') : VIEUX);
  fs.readFile(f, (e, b) => { if (e || !f.startsWith(R)) { r.writeHead(404); return r.end(); } envoi(path.basename(f) === 'index.html' ? String(b).replace('<html', `<html data-etape="${etape}"`) : b); });
});
await new Promise(f => srv.listen(0, f)); const u = `https://localhost:${srv.address().port}/#/dossiers`; let ko = 0; const dire = (ok, m) => { console.log(`${ok ? '  ok ' : 'ÉCHEC'} [mise à jour] ${m}`); if (!ok) ko++; };
const visiteur = async () => { const c = await chromium.launchPersistentContext(fs.mkdtempSync(path.join(tmp, 'p')), { viewport: { width: 390, height: 844 }, ignoreHTTPSErrors: true, args: ['--ignore-certificate-errors'] }), p = await c.newPage(); etape = lent = 0; await p.goto(u); await p.waitForFunction(() => navigator.serviceWorker.controller, null, { timeout: 15000 }); await p.reload(); return [c, p]; };
const version = p => p.evaluate(() => document.documentElement.dataset.etape), attendre = p => p.waitForFunction(() => document.documentElement.dataset.etape === '2' && document.querySelector('#contenu h1') && !document.querySelector('#contenu .squelette'), null, { timeout: 20000 }).then(() => true, () => false);
{ const [c, p] = await visiteur(); etape = 1; await p.reload(); await p.waitForFunction(async () => (await navigator.serviceWorker.getRegistration()).waiting, null, { timeout: 15000 }); await p.reload(); dire(await version(p) === '0', 'le blocage d’origine est bien reproduit');
  etape = 2; await p.reload(); dire(await attendre(p), 'un onglet bloqué sur l’ancien site passe seul à la version en ligne'); await p.waitForTimeout(1500);
  await p.reload(); dire(await version(p) === '2', 'et y reste au rechargement');
  await c.setOffline(true); srv.closeAllConnections(); await p.reload(); await p.waitForSelector('#contenu h1'); dire(/dossiers/i.test(await p.textContent('#contenu h1')), 'une page déjà ouverte se lit hors ligne'); await c.setOffline(false);
  lent = 6000; const t = Date.now(); await p.reload({ waitUntil: 'commit' }); await p.waitForSelector('#contenu h1', { timeout: 30000 }); dire(Date.now() - t < 6000, `réseau très lent : le site s’ouvre depuis le cache (${((Date.now() - t) / 1000).toFixed(1)} s)`); await c.close(); }
srv.closeAllConnections(); srv.close(); fs.rmSync(tmp, { recursive: true, force: true }); console.log(ko ? `${ko} échec(s)` : 'Mise à jour : tout est bon'); process.exit(ko ? 1 : 0);
