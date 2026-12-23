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
lk = lambda h, m='': sorted({(net(b)[:120], a) for a, b in re.findall(r'(?s)<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>', h) if re.search(m, a + b, re.I)})[:60]
essai('cds com', lambda: [x for x in re.findall(r'(?s)<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>', lire('https://www.commission-des-sondages.fr/hist/communiques/index.htm')) if len(net(x[1])) > 25][:130])
essai('hatvp', lambda: lk(lire('https://www.hatvp.fr/repertoire-de-linfluence-etrangere/liste-des-entites-influence-enregistrees/'), 'influence|argos|opendata|repertoire'))
essai('hatvp corps', lambda: (lambda h: h[max(0, h.find('<main')):][:6000])(lire('https://www.hatvp.fr/repertoire-de-linfluence-etrangere/liste-des-entites-influence-enregistrees/')))
essai('hatvp open', lambda: lk(lire('https://www.hatvp.fr/open-data/'), 'influence|argos|json|csv'))
essai('qe', lambda: (lambda h: h[h.find('Mis en ligne le 1er'):][:1500])(net(lire('https://www.assemblee-nationale.fr/dyn/17/questions/QANR5L17QE15594'))))
essai('arcom plur', lambda: (lambda h: [net(h)[:200], re.findall(r'hreflang="fr"[^>]*href="([^"]+)"', h), [m for m in re.findall(r'[^.]*third[^.]*\.', net(h))]])(lire('https://www.arcom.fr/en/about-us-our-missions/guaranteeing-plurality-and-social-cohesion/protecting-political-plurality')))
essai('rapport', lambda: [len(x := lire('https://www.assemblee-nationale.fr/dyn/16/rapports/ceingeren/l16b1311-t1_rapport-enquete.html')), re.findall(r'[^.]{0,250}(?:9,4 millions|First Czech|FCRB)[^.]{0,300}\.', net(x))[:14]])
Path('sonde.json').write_text(json.dumps(S, ensure_ascii=False, indent=0), encoding='utf-8')
