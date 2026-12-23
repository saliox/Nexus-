"""Relevé d'échantillons (outil de développement, lancé à la main)."""
import csv, io, json, re, urllib.parse, urllib.request
from collections import Counter
from pathlib import Path
from commun import telecharger, texte
R = {}
def essai(nom, f):
    try: R[nom] = f()
    except Exception as e: R[nom] = f'ECHEC {type(e).__name__} {e}'[:300]
J = lambda u: json.loads(texte(telecharger(u)))
essai('hem', lambda: texte(telecharger('https://hemicycle-france.fr/data/export/candidatures-presidentielle-2027.csv'))[8000:])
def flux(u):
    t = texte(telecharger(u)); L = re.findall(r'<link>\s*(?:<!\[CDATA\[)?(https?://[^<\]]+)', t) or re.findall(r'<loc>(https?://[^<]+)', t); T = re.findall(r'<title>\s*(?:<!\[CDATA\[)?([^<\]]+)', t)
    return L, T
def verif(u, motif='.'):
    L, T = flux(u); L = [l for l in L if re.search(motif, l)]; o = {'n': len(L), 'titres': T[1:6], 'ex': []}
    for l in L[1:5]:
        try:
            p = texte(telecharger(l)); k = [json.loads(x) for x in re.findall(r'<script[^>]*ld\+json[^>]*>(.*?)</script>', p, re.S) if 'ClaimReview' in x]
            o['ex'].append([l, json.dumps(k, ensure_ascii=False)[:900] if k else 'aucun ClaimReview'])
        except Exception as e: o['ex'].append([l, repr(e)[:90]])
    return o
for n, u, m in (('afp', 'https://factuel.afp.com/rss.xml', 'factuel'), ('afp2', 'https://factuel.afp.com/list/all/37783/all/all/9', '.'), ('surligneurs', 'https://www.lessurligneurs.eu/feed/', 'surligneurs'), ('surligneurs2', 'https://lessurligneurs.eu/feed/', 'surligneurs'), ('tf1', 'https://www.tf1info.fr/feeds/rss-les-verificateurs.xml', 'tf1'), ('20min', 'https://www.20minutes.fr/feeds/rss-fake-off.xml', '20minutes'), ('franceinfo', 'https://www.franceinfo.fr/vrai-ou-fake.rss', 'franceinfo'), ('decodeurs', 'https://www.lemonde.fr/les-decodeurs/rss_full.xml', 'lemonde'), ('checknews', 'https://www.liberation.fr/arc/outboundfeeds/rss/category/checknews/?outputType=xml', 'liberation'), ('f24', 'https://observers.france24.com/fr/rss', 'france24'), ('lcp', 'https://www.lexpress.fr/arc/outboundfeeds/rss/factuel.xml', 'lexpress')): essai('v ' + n, lambda: verif(u, m))
def res(i): return [[r['title'], r['format'], r['url'], r.get('filesize'), r['id']] for r in J(f'https://www.data.gouv.fr/api/1/datasets/{i}/')['resources']]
essai('decp', lambda: res('608c055b35eb4e6ee20eb325')); essai('cnilr', lambda: res('591af43d88ee3826b379093a'))
def cnil():
    u = next(r for r in res('591af43d88ee3826b379093a') if r[1] == 'csv' and 'montant' not in r[2]); t = texte(telecharger(u[2])); return [u, t[:1500], len(t.splitlines()), t[-1200:]]
essai('cnil', cnil)
def tab():
    r = next(x for x in res('608c055b35eb4e6ee20eb325') if x[2].endswith('decp.parquet')); return J(f'https://tabular-api.data.gouv.fr/api/resources/{r[4]}/data/?page_size=2')
essai('decp tab', tab)
def entete(u, n=1500):
    q = urllib.request.Request(u, headers={'User-Agent': 'Nexus/1.0', 'Range': f'bytes=0-{n}'})
    with urllib.request.urlopen(q, timeout=60) as r: return [r.headers.get('Content-Length'), r.headers.get('Content-Range'), r.read(n).decode('utf-8', 'replace')]
def decpcsv(): return [entete(x[2]) for x in res('608c055b35eb4e6ee20eb325') if x[2].endswith('.csv')][:3]
essai('decp csv', decpcsv)
essai('ps', lambda: re.sub(r'\s+', ' ', re.sub('<[^>]+>', ' ', texte(telecharger('https://www.publicsenat.fr/actualites/politique/election-presidentielle-2027-qui-sont-les-candidats-declares-ou-presque'))))[1500:3500])
essai('pres hist', lambda: [[x['title'], x['id'], [r['url'] for r in x['resources'][:9]]] for x in J('https://www.data.gouv.fr/api/1/datasets/?page_size=9&organization=534fff91a3a7292c64a77f53&q=' + urllib.parse.quote('présidentielle'))['data']])
essai('wikidata', lambda: J('https://query.wikidata.org/sparql?format=json&query=' + urllib.parse.quote('SELECT ?e ?eLabel ?t ?d WHERE { ?e wdt:P31 wd:Q15283424 . ?e wdt:P585 ?d } LIMIT 12')))
Path('sonde.json').write_text(json.dumps(R, ensure_ascii=False, indent=1)[:90000], encoding='utf-8')
