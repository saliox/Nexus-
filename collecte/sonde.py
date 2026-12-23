"""Relevé d'échantillons (outil de développement, lancé à la main)."""
import json, re
from html import unescape
from pathlib import Path
from urllib.parse import quote, urljoin
from commun import telecharger, texte

S = {}
import signal
def trop(*_): raise TimeoutError('45 secondes')
signal.signal(signal.SIGALRM, trop)
def essai(nom, f):
    signal.alarm(45)
    try: S[nom] = f()
    except BaseException as e: S[nom] = f'ÉCHEC {type(e).__name__} {e}'[:300]
    signal.alarm(0); Path('sonde.json').write_text(json.dumps(S, ensure_ascii=False, indent=0), encoding='utf-8')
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
for n in ('dons', 'voyages'):
    essai('an ' + n, lambda: (lambda h: [len(h), len(re.findall('<tr', h)), re.sub(r'\s+', ' ', h[max(h.find('<table'), 0):][:3500]), sorted(set(re.findall(r'href="([^"]*(?:page|export|csv|legislature|donsetvoyages)[^"]*)"', h)))[:25]])(lire(f'https://www.assemblee-nationale.fr/dyn/donsetvoyages/{n}')))
essai('49-3', lambda: [re.sub(r'\s+', ' ', x)[:900] for x in re.findall(r'(?s)(<h[2-4][^>]*>.*?</h[2-4]>|<tr.*?</tr>)', lire('https://www.assemblee-nationale.fr/connaissance/engagements-49-3.asp'))][-25:])
essai('49-3 n', lambda: [len(re.findall('<table', h := lire('https://www.assemblee-nationale.fr/connaissance/engagements-49-3.asp'))), len(re.findall('<tr', h)), [net(x) for x in re.findall(r'(?s)<h[1-5][^>]*>(.*?)</h[1-5]>', h)][:40]])
Path('sonde.json').write_text(json.dumps(S, ensure_ascii=False, indent=0), encoding='utf-8')
