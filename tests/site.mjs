// Tests du site sur les données réelles : node tests/site.mjs chromium|firefox|webkit
import http from 'node:http'; import fs from 'node:fs'; import path from 'node:path'; import zlib from 'node:zlib'; import { createRequire } from 'node:module';
const require = createRequire(import.meta.url), pw = require(process.env.PW || 'playwright'), R = path.resolve(import.meta.dirname, '..'), nom = process.argv[2] || 'chromium';
const T = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.woff2': 'font/woff2', '.svg': 'image/svg+xml', '.png': 'image/png', '.webmanifest': 'application/manifest+json' };
const srv = http.createServer((q, r) => { let p = path.join(R, decodeURIComponent(q.url.split('?')[0])); if (!p.startsWith(R)) return r.end(); if (p.endsWith(path.sep)) p += 'index.html'; fs.readFile(p, (e, b) => { if (e) { r.writeHead(404); return r.end(); } r.writeHead(200, { 'Content-Type': T[path.extname(p)] || 'application/octet-stream' }); r.end(b); }); });
await new Promise(f => srv.listen(0, f)); const base = `http://localhost:${srv.address().port}/`;
let ko = 0; const dire = (ok, m) => { console.log(`${ok ? '  ok ' : 'ÉCHEC'} [${nom}] ${m}`); if (!ok) ko++; };
const nav = await pw[nom].launch();
const ouvrir = async (o = {}) => { const c = await nav.newContext({ viewport: { width: 390, height: 844 }, ...o }), p = await c.newPage(); p.erreurs = []; p.on('pageerror', e => p.erreurs.push(e.message)); p.on('console', m => m.type() === 'error' && p.erreurs.push(m.text())); p.on('response', r => r.status() > 399 && p.erreurs.push(r.status() + ' ' + r.url())); return p; };
const aller = async (p, u) => { await p.goto(base + u); await p.waitForFunction(() => document.querySelector('#contenu h1') && !document.querySelector('#contenu .squelette'), null, { timeout: 30000 }); };
const elu = 'an-PA720614', orga = 'siren-542051180', dossier = 'dossier-materiel-electrique';
const PAGES = { accueil: '#/', dossiers: '#/dossiers', dossier: `#/fiche/${dossier}`, élu: `#/fiche/${elu}`, organisation: `#/fiche/${orga}`, acteurs: '#/acteurs', réseau: `#/reseau?de=${orga}`, 'choix réseau': '#/reseau', chiffres: '#/chiffres', sondages: '#/sondages', médias: '#/medias', sondage: '#/fiche/sondage-2470', propriétaire: '#/fiche/prop-bernard-arnault', média: '#/fiche/media-l-opinion', parti: '#/fiche/an-rattachement-rassemblement-national', méthode: '#/methode', mentions: '#/mentions' };

for (const w of nom === 'chromium' ? [320, 390, 768, 1280, 1920, 3440] : [320, 1280]) {
  const p = await ouvrir({ viewport: { width: w, height: 800 } }); const mal = [];
  for (const [n, u] of Object.entries(PAGES)) { await aller(p, u); const d = await p.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth); if (d > 0) mal.push(`${n} +${d}px`); }
  dire(!mal.length, `aucun débordement à ${w} px ${mal.join(', ')}`); dire(!p.erreurs.length, `aucune erreur à ${w} px ${p.erreurs.slice(0, 3).join(' | ')}`); await p.context().close();
}
{ const p = await ouvrir(); await aller(p, '#/');
  await p.fill('#q', 'melanchon'); await p.waitForSelector('#reponse .ligne'); dire((await p.textContent('#reponse')).includes('Mélenchon'), 'une faute de frappe trouve quand même la fiche');
  await p.fill('#q', 'total energies se'); await p.waitForTimeout(600); dire((await p.textContent('#reponse')).length > 20, 'recherche à plusieurs mots');
  await p.fill('#q', 'zzzzqqqq'); await p.waitForFunction(() => /Aucun résultat/.test(document.querySelector('#reponse').textContent)); dire(true, 'une recherche vide explique quoi faire');
  await p.fill('#q', 'eaux minerales'); await p.press('#q', 'Enter'); await p.waitForFunction(() => location.hash.includes('recherche') && document.querySelector('#reponse .ligne')); await p.click('#reponse .ligne'); await p.waitForSelector('.chrono'); dire((await p.title()).includes('Eaux minérales'), 'de la recherche au dossier');
  const sans = await p.$$eval('.feuille > p, .chrono li', L => L.filter(e => !e.closest('.sources') && /\d{4}|euros/.test(e.textContent) && !e.querySelector('.ap') && !e.matches('.note,.src')).map(e => e.textContent.slice(0, 60))); dire(!sans.length, 'chaque affirmation du dossier porte sa source ' + sans.join(' | '));
  await p.click('.ap'); dire(await p.evaluate(() => document.activeElement.id.startsWith('s')), 'un appel de source mène à la source'); await p.context().close(); }
{ const p = await ouvrir(); await aller(p, PAGES.élu); dire(await p.$$eval('[data-rel]', L => L.length > 2 && L.every(s => s.querySelector('.src a'))), 'chaque groupe de relations cite sa source');
  await aller(p, PAGES.organisation); await p.click('[data-act]'); await p.waitForSelector('#la .act'); dire((await p.$$('#la .act')).length > 5, 'les actions de lobbying se chargent'); await p.context().close(); }
{ const p = await ouvrir(); await aller(p, PAGES.réseau); const n = await p.$$eval('.noeud', L => L.length); dire(n > 3 && n <= 60, `réseau lisible sur téléphone : ${n} acteurs`);
  await p.focus('.noeud:last-of-type'); await p.keyboard.press('Enter'); dire(/déclare|sanctionnée|cité|siégé/.test(await p.textContent('#info')), 'le clavier ouvre la relation'); await p.click('[data-vue=tableau]'); dire((await p.$$('#zone tbody tr')).length >= n - 1, 'le tableau donne les mêmes relations');
  await aller(p, `#/reseau?de=${elu}&vers=${orga}`); await p.waitForFunction(() => /chemin|Aucun chemin/.test(document.querySelector('#contenu').textContent)); dire(/Il ne prouve|ne prouve pas/.test(await p.textContent('#contenu')), 'le chemin rappelle ce qu’il ne prouve pas'); await p.context().close(); }
{ const p = await ouvrir({ viewport: { width: 1280, height: 800 } }); await aller(p, '#/'); await p.keyboard.press('Tab'); if (nom !== 'webkit') dire(await p.evaluate(() => document.activeElement.className === 'evite'), 'lien d’évitement en premier');
  await p.click('#theme'); await p.click('#theme'); dire(await p.evaluate(() => getComputedStyle(document.body).backgroundColor) === 'rgb(25, 22, 36)', 'thème sombre au choix'); await p.context().close(); }
if (nom === 'chromium') {
  const gz = L => L.reduce((s, f) => s + zlib.gzipSync(fs.readFileSync(path.join(R, f))).length, 0) / 1024, B = { 'JavaScript': [gz(['app/app.js', 'app/donnees.js', 'app/outils.js', 'app/theme.js']), 90], 'CSS': [gz(['app/style.css']), 25], 'données de l’accueil': [gz(['donnees/etat.json', 'donnees/dossiers.json']), 300] };
  B.polices = [['bitter', 'source-sans'].reduce((s, f) => s + fs.statSync(path.join(R, `app/polices/${f}.woff2`)).size, 0) / 1024, 120]; for (const [n, [v, m]] of Object.entries(B)) dire(v <= m, `budget ${n} : ${v.toFixed(0)} Ko sur ${m}`);
  let axe; try { axe = fs.readFileSync(require.resolve('axe-core'), 'utf8'); } catch { console.log('axe-core absent : contrôle d’accessibilité non fait'); }
  if (axe) for (const colorScheme of ['light', 'dark']) { const p = await ouvrir({ colorScheme, bypassCSP: true }); for (const [n, u] of Object.entries(PAGES)) { await aller(p, u); await p.evaluate(axe); const v = await p.evaluate(() => axe.run(document, { runOnly: ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa'] }).then(r => r.violations.map(v => `${v.id} ×${v.nodes.length} ${v.nodes[0].target} ${v.nodes[0].failureSummary.slice(0, 160)}`))); dire(!v.length, `accessibilité ${n}, thème ${colorScheme} ${v.join(' || ')}`); } await p.context().close(); }
}
await nav.close(); srv.close(); console.log(ko ? `${ko} échec(s)` : 'Tout est bon'); process.exit(ko ? 1 : 0);
