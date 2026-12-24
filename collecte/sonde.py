"""Sonde : regarde une source avant d'écrire ou de modifier un collecteur. Ne publie rien."""
import csv, gzip, io, json, re, sys, time, urllib.parse, zipfile
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from urllib.request import Request, urlopen
sys.path.insert(0, 'collecte')
from commun import UA, liste, norm, propre, telecharger, texte
S, P = {}, []
Q = urllib.parse.quote


def essai(g): P.append(g); return g


def j(u, donnees=None, entetes={}):
    with urlopen(Request(u, headers={**UA, **entetes}, data=donnees), timeout=90) as r: b = r.read(); return json.loads(gzip.decompress(b) if b[:2] == b'\x1f\x8b' else b)


def tenter(d):
    out = {}
    for k, f in d.items():
        try: out[k] = f()
        except Exception as e: out[k] = repr(e)[:300]
    return out


@essai
def tribunaux():
    out = {}
    def page(u): return texte(telecharger(u, essais=2, delai=40))
    for nom, u in (('tj', 'https://www.tribunal-de-paris.justice.fr/'), ('ca', 'https://www.cours-appel.justice.fr/paris'), ('pnf', 'https://www.tribunal-de-paris.justice.fr/75/parquet-national-financier'), ('tjcp', 'https://www.tribunal-de-paris.justice.fr/75/communiques-de-presse'), ('cacp', 'https://www.cours-appel.justice.fr/paris/communiques-de-presse')):
        try:
            t = page(u); L = re.findall(r'(?s)<a[^>]*href="([^"]+)"[^>]*>(.*?)</a>', t); L = [[h, re.sub(r'\s+', ' ', re.sub('<[^>]+>', '', x)).strip()[:110]] for h, x in L]
            out[nom] = [len(t), [x for x in L if re.search(r'communiqu|presse|\.pdf|actualit', x[0] + x[1], re.I)][:60]]
        except Exception as e: out[nom] = repr(e)[:200]
    return out


def lancer(g):
    t = time.time()
    try: S[g.__name__] = g()
    except Exception as e: S[g.__name__] = f'{type(e).__name__} {e}'
    print(g.__name__, round(time.time() - t), 's', file=sys.stderr)


with ThreadPoolExecutor(7) as x: list(x.map(lancer, P))
open('sonde.json', 'w').write('{}'); print(json.dumps(S, ensure_ascii=False, indent=1))
