// Attaque le site comme si une source ou une adresse était piégée : node tests/securite.mjs
// Chaque texte des données reçoit une balise, chaque lien devient « javascript: », et chaque page est ouverte. Rien ne doit passer.
import http from 'node:http'; import fs from 'node:fs'; import path from 'node:path'; import { createRequire } from 'node:module';
const require = createRequire(import.meta.url), pw = require(process.env.PW || 'playwright'), R = path.resolve(import.meta.dirname, '..');
const elu = 'an-PA720614', orga = 'siren-542051180', dossier = 'dossier-materiel-electrique', remplir = s => s.replace(/`([^`]*)`/g, (_, t) => JSON.stringify(t.replace('${elu}', elu).replace('${orga}', orga).replace('${dossier}', dossier)));
const PAGES = Object.fromEntries([...remplir(fs.readFileSync(path.join(R, 'tests/site.mjs'), 'utf8').match(/const PAGES = \{(.*?)\};\n/s)[1]).matchAll(/(?:'([^']+)'|([\p{L}\d_]+)): (?:'([^']+)'|"([^"]+)")/gu)].map(m => [m[1] || m[2], m[3] || m[4]]));
const T = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.woff2': 'font/woff2', '.woff': 'font/woff', '.svg': 'image/svg+xml', '.webmanifest': 'application/manifest+json' };
const PIEGE = `"'><b data-piege></b>`; let mode = 'aucun';
const pieger = x => typeof x === 'string' ? /^https?:/.test(x) ? mode === 'lien' ? `javascript:alert(1)//${x}` : x : mode === 'texte' && (/[\s’éèàôîç]/.test(x) || /^[A-ZÀ-Ý][a-zà-ÿ]{3,}$|^M[\d.\sLlHhVvCcZz-]+$/.test(x)) ? x + PIEGE : x : Array.isArray(x) ? x.map(pieger) : x && typeof x === 'object' ? Object.fromEntries(Object.entries(x).map(([k, v]) => [k, pieger(v)])) : x;
const srv = http.createServer((q, r) => {
  let p; try { p = path.join(R, decodeURIComponent(q.url.split('?')[0])); } catch { r.writeHead(400); return r.end(); }
  if (q.url === '/cadre') { r.writeHead(200, { 'Content-Type': 'text/html' }); return r.end(`<iframe src="http://127.0.0.1:${srv.address().port}/#/mentions" width="400" height="600"></iframe>`); }
  if (!p.startsWith(R)) { r.writeHead(403); return r.end(); } if (p.endsWith(path.sep)) p += 'index.html';
  fs.readFile(p, (e, b) => { if (e) { r.writeHead(404); return r.end(); } if (mode !== 'aucun' && p.includes('/donnees/') && p.endsWith('.json')) b = Buffer.from(JSON.stringify(pieger(JSON.parse(b)))); r.writeHead(200, { 'Content-Type': T[path.extname(p)] || 'application/octet-stream' }); r.end(b); }); });
await new Promise(f => srv.listen(0, f)); const base = `http://localhost:${srv.address().port}/`;
let ko = 0; const dire = (ok, m) => { console.log(`${ok ? '  ok ' : 'ÉCHEC'} ${m}`); if (!ok) ko++; };
const nav = await pw.chromium.launch({ channel: process.env.CANAL || undefined, args: ['--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const ADRESSES = Object.fromEntries('recherche?q=X commune?q=X commune?c=X votes?q=X acteurs?q=X&g=X&t=personne dossiers?q=X&c=X&d=X&p=X duel?a=X&b=X partis?a=X&b=X locaux?d=X&q=X fiche/X vote/X reseau?de=X&vers=X sujets?s=X niches?q=X application?l=X&q=X cedh?a=X aides-presse?q=X amendements?o=X elections?a=X collectivites?c=X&k=X presidentielle?c1=X&c2=X libertes?l=X autorites?a=X ?de=X portrait?c=X carte?d=X interets?q=X questions?q=X reserve?q=X subventions?q=X entreprises?q=X laboratoires?q=X rappels?q=X refus?q=X enquetes?q=X prix?d=X&p=X trains?k=X&q=X trains?k=idf&q=X onu?v=X&t=X&a=X&q=X prisons?q=X immigration route aides-entreprises'.split(' ').map(u => [u, '#/' + u]));
const attaquer = async (titre, L) => {
  const mal = [], dehors = new Set(), csp = new Set();
  for (const [n, u] of Object.entries(L)) {
    const c = await nav.newContext({ viewport: { width: 390, height: 844 }, serviceWorkers: 'block' }), p = await c.newPage(); let alerte = 0;
    p.on('dialog', d => { alerte++; d.dismiss(); }); p.on('request', r => { if (!r.url().startsWith(base) && !/^(data|blob|about):/.test(r.url())) dehors.add(r.url().slice(0, 90)); });
    await p.addInitScript(() => { window.refus = []; addEventListener('securitypolicyviolation', e => refus.push(`${e.violatedDirective} ${String(e.blockedURI).slice(0, 60)}`)); });
    await p.goto(base + u).catch(() => { }); await p.waitForTimeout(550);
    await p.evaluate(async () => { for (const d of document.querySelectorAll('#contenu details')) d.open = true; for (const b of [...document.querySelectorAll('#contenu button')].slice(0, 8)) if (!b.disabled && b.type !== 'submit') b.click(); }).catch(() => { }); await p.waitForTimeout(250);
    const r = await p.evaluate(() => ({ n: document.querySelectorAll('[data-piege]').length, ou: document.querySelector('[data-piege]')?.parentElement.outerHTML.slice(0, 140), csp: window.refus || [],
      h: [...document.querySelectorAll('a[href],area[href],[src],form[action]')].map(a => a.getAttribute('href') || a.getAttribute('src') || a.getAttribute('action') || '').filter(v => { try { return !['http:', 'https:', 'data:', 'blob:'].includes(new URL(v, location.href).protocol); } catch { return false; } }) })).catch(() => ({ n: 0, h: [], csp: [] }));
    r.csp.forEach(x => csp.add(x)); if (r.n || r.h.length || alerte) mal.push(`${n} (${r.ou || r.h[0] || 'alerte'})`); await c.close();
  }
  dire(!mal.length, `${titre} : ${Object.keys(L).length} pages ${mal.join(' | ')}`); dire(!dehors.size, `${titre} : aucune requête vers un autre site ${[...dehors].join(' ')}`); if (mode !== 'lien') dire(!csp.size, `${titre} : la politique de contenu n’a rien eu à bloquer ${[...csp].slice(0, 4).join(' | ')}`);
};
dire(Object.keys(PAGES).length > 80, `${Object.keys(PAGES).length} pages connues`);
for (mode of ['texte', 'lien']) await attaquer(`données piégées, ${mode}`, PAGES);
mode = 'aucun'; for (const [n, x] of [['balise', encodeURIComponent(PIEGE)], ['chemin', encodeURIComponent('../../../autre/x')], ['code invalide', '%E0%A4%A']]) await attaquer(`adresse piégée, ${n}`, Object.fromEntries(Object.entries(ADRESSES).map(([k, u]) => [k, u.replaceAll('X', x)])));
{ const p = await nav.newPage(); await p.goto(base + 'cadre'); await p.waitForTimeout(900); const f = p.frames()[1]; dire(await f.evaluate(() => document.documentElement.classList.contains('encadre') && getComputedStyle(document.querySelector('main')).display === 'none'), 'affiché dans un autre site, Nexus masque son contenu'); await p.close(); }
{ const p = await nav.newPage(); for (const f of ['index.html', ...fs.readdirSync(path.join(R, 'pages')).map(x => 'pages/' + x), 'dossiers/' + fs.readdirSync(path.join(R, 'dossiers')).find(x => x.endsWith('.html'))]) { const t = fs.readFileSync(path.join(R, f), 'utf8'); dire(/Content-Security-Policy" content="default-src 'none'/.test(t) && /name="referrer" content="no-referrer"/.test(t) && !/<script(?![^>]*src=)|\son\w+="|style="/.test(t), `${f} : politique stricte, aucun script dans la page`); } await p.close(); }
await nav.close(); srv.close(); console.log(ko ? `${ko} échec(s)` : 'Aucune attaque ne passe'); process.exit(ko ? 1 : 0);
