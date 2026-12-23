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
for k, u in {'hsbc': 'https://www.tribunal-de-paris.justice.fr/sites/default/files/2026-01/2026.01.08_CP%20CJIP%20HSBC.pdf', 'paprec': 'https://www.tribunal-de-paris.justice.fr/sites/default/files/2025-02/2500211_CP%20CJIP%20PAPREC%20VD.pdf', 'areva': 'https://www.tribunal-de-paris.justice.fr/sites/default/files/2024-12/20241209_CP%20CJIP%20AREVA%20ORANO_VD.pdf', 'colas': 'https://www.tribunal-de-paris.justice.fr/sites/default/files/2026-03/260319_CP%20CJIP%20COLAS.pdf'}.items(): essai(k, lambda: pdf(u, '', 5200))
essai('pnf', lambda: [x for x in lk(lire('https://www.tribunal-de-paris.justice.fr/75/convention-judiciaire-dinteret-public-cjip'), 'communiqu|CP') ])
for k, u in {'adlc-20-D-04': 'https://www.autoritedelaconcurrence.fr/fr/decision/relative-des-pratiques-mises-en-oeuvre-dans-le-secteur-de-la-distribution-de-produits-de-0', 'adlc-21-D-17': 'https://www.autoritedelaconcurrence.fr/fr/decision/relative-au-respect-des-injonctions-prononcees-lencontre-de-google-dans-la-decision-ndeg', 'adlc-20-D-11': 'https://www.autoritedelaconcurrence.fr/fr/decision/relative-des-pratiques-mises-en-oeuvre-dans-le-secteur-du-traitement-de-la-degenerescence', 'adlc-19-D-25': 'https://www.autoritedelaconcurrence.fr/fr/decision/relative-des-pratiques-mises-en-oeuvre-dans-le-secteur-des-titres-restaurant-0', 'adlc-17-D-20': 'https://www.autoritedelaconcurrence.fr/fr/decision/relative-des-pratiques-mises-en-oeuvre-dans-le-secteur-des-revetements-de-sols-resilients', 'adlc-15-D-19': 'https://www.autoritedelaconcurrence.fr/fr/decision/relative-des-pratiques-mises-en-oeuvre-dans-les-secteurs-de-la-messagerie-et-de-la', 'adlc-24-D-11': 'https://www.autoritedelaconcurrence.fr/fr/decision/relative-des-pratiques-mises-en-oeuvre-dans-le-secteur-de-la-fabrication-et-de-la-1', 'adlc-10-D-28': 'https://www.autoritedelaconcurrence.fr/fr/decision/relative-aux-tarifs-et-aux-conditions-liees-appliquees-par-les-banques-et-les'}.items(): essai(k, lambda: (lambda h: [net(h)[:3800], lk(h, 'communiqu|cour d|cassation|appel|recours|arr[eê]t')])(re.sub(r'(?s)<(script|style|nav|header|footer).*?</\1>', ' ', lire(u))))
Path('sonde.json').write_text(json.dumps(S, ensure_ascii=False, indent=0), encoding='utf-8')
