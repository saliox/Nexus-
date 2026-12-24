// Version du cache = empreinte des fichiers mis en cache. Sans elle, un visiteur garderait l'ancien code après une correction.
// node tests/coquille.mjs --ecrire met sw.js à jour ; site.mjs vérifie.
import crypto from 'node:crypto'; import fs from 'node:fs'; import path from 'node:path'; import { fileURLToPath } from 'node:url';
const R = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..'), sw = path.join(R, 'sw.js');
export const attendue = () => { const L = fs.readFileSync(sw, 'utf8').match(/COQUILLE = \[([^\]]*)\]/)[1].match(/'[^']+'/g).map(x => x.slice(1, -1)), h = crypto.createHash('sha256'); for (const f of L) h.update(fs.readFileSync(path.join(R, f === './' ? 'index.html' : f))); return 'nexus-' + h.digest('hex').slice(0, 10); };
export const oubliees = () => { const L = fs.readFileSync(sw, 'utf8'); return fs.readdirSync(path.join(R, 'app')).filter(f => f.endsWith('.js') && !L.includes(`'app/${f}'`)); };
export const ecrite = () => fs.readFileSync(sw, 'utf8').match(/const V = '([^']+)'/)[1];
if (process.argv.includes('--ecrire')) { fs.writeFileSync(sw, fs.readFileSync(sw, 'utf8').replace(/const V = '[^']+'/, `const V = '${attendue()}'`)); console.log(ecrite()); }
