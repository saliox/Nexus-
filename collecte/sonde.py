"""Relevé d'échantillons (outil de développement, lancé à la main)."""
import json, re
from html import unescape
from pathlib import Path
from urllib.parse import quote, urljoin
from commun import telecharger, texte

S = {}
def essai(nom, f):
    try: S[nom] = f()
    except Exception as e: S[nom] = f'ÉCHEC {type(e).__name__} {e}'[:300]
def lire(u): return texte(telecharger(u, essais=2, delai=60))
net = lambda t: re.sub(r'\s+', ' ', unescape(re.sub('<[^>]+>', ' ', t))).strip()
def page(u, n=2500, m=90):
    h = lire(u); corps = re.sub(r'(?s)<(script|style|nav|header|footer).*?</\1>', ' ', h)
    return {'octets': len(h), 'tables': [re.sub(r'\s+', ' ', t)[:1800] for t in re.findall(r'(?s)<table.*?</table>', h)[:2]], 'texte': net(corps)[:n], 'liens': [[net(t)[:120], urljoin(u, l)] for l, t in re.findall(r'(?s)<a[^>]+href="([^"#]+)"[^>]*>(.*?)</a>', corps) if net(t)][:m]}
API = 'https://www.data.gouv.fr/api/1/'
def jeux(q): return [[d['title'], d['id'], (d.get('organization') or {}).get('name'), d['last_update'][:10], [[r['title'][:80], r['format'], r['url'][:200]] for r in d['resources'][:4]]] for d in json.loads(lire(q))['data']]
def gh(r): return [[x['tag_name'], x['published_at'][:10], [[a['name'], a['size']] for a in x['assets']][:30]] for x in json.loads(lire(f'https://api.github.com/repos/{r}/releases?per_page=2'))]
import gzip, io, subprocess, tempfile, zipfile
def pdf(u, mot, n=6000):
    with tempfile.NamedTemporaryFile(suffix='.pdf') as f:
        f.write(telecharger(u)); f.flush(); x = subprocess.run(['pdftotext', '-layout', f.name, '-'], capture_output=True, text=True).stdout
    i = x.find(mot); return [len(x), x[max(i, 0):max(i, 0) + n]]
essai('senat cadeaux', lambda: pdf('https://www.senat.fr/fileadmin/cru-1797329324/Connaitre_le_Senat/Fiches_techniques/Deontologie/Liste_cadeaux_avantages_invitations.pdf', 'xx', 7000))
essai('hatvp ie', lambda: page('https://www.hatvp.fr/repertoire-de-linfluence-etrangere/', 3500, 120))
essai('hatvp ie html', lambda: re.findall(r'(?:https?:)?//[^"\' <>]+(?:json|csv|influence)[^"\' <>]*', lire('https://www.hatvp.fr/repertoire-de-linfluence-etrangere/'))[:40])
essai('hatvp od', lambda: re.findall(r'href="([^"]+(?:json|csv|xml|influence)[^"]*)"', lire('https://www.hatvp.fr/open-data/'))[:40])
for u in ('https://www.hatvp.fr/open-data-influence-etrangere/', 'https://www.hatvp.fr/influence-etrangere/repertoire/', 'https://www.hatvp.fr/agora/opendata/influence/agora_influence_etrangere.json'): essai(u, lambda: page(u, 900, 40))
essai('an deonto liens', lambda: [l for l in page('https://www.assemblee-nationale.fr/dyn/deontologie', 10, 400)['liens']] + re.findall(r'href="([^"]*(?:deonto|don|voyage|invit)[^"]*)"', lire('https://www.assemblee-nationale.fr/dyn/deontologie')))
def ressources(i): d = json.loads(lire(API + f'datasets/{i}/')); return [[r['title'][:90], r['format'], r['url']] for r in d['resources']]
def tetes():
    out = []
    for t, f, u in ressources('6afdd1148cebd074e37794c6'):
        try: x = telecharger(u, essais=1); out.append([t, u, len(x), texte(x)[:500]])
        except Exception as e: out.append([t, u, str(e)[:80]])
    return out
essai('tdp', tetes)
essai('arcom pages', lambda: [[k, len(re.findall('card-title', lire(f'https://www.arcom.fr/se-documenter/espace-juridique/decisions?page={k}')))] for k in (0, 10, 20, 30, 40, 50)])
essai('arcom tags', lambda: sorted(set(re.findall(r'<option[^>]*value="(\d+)"[^>]*>([^<]+)</option>|name="([^"]*type[^"]*)"', lire('https://www.arcom.fr/se-documenter/espace-juridique/decisions'))))[:80])
Path('sonde.json').write_text(json.dumps(S, ensure_ascii=False, indent=0), encoding='utf-8')
