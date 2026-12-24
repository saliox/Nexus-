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
def communiques():
    import subprocess, os
    out = {}; T = []
    for nom, u in (('tj', 'https://www.tribunal-de-paris.justice.fr/75/communiques-de-presse'), ('pr', 'https://www.tribunal-de-paris.justice.fr/75/communiques-de-presse-et-discours'), ('pnf', 'https://www.tribunal-de-paris.justice.fr/75/communiques-de-presse-0'), ('ca', 'https://www.cours-appel.justice.fr/paris/communiques-de-presse'), ('ver', 'https://www.cours-appel.justice.fr/versailles/communiques-de-presse')):
        try:
            t = texte(telecharger(u, essais=2, delai=40)); L = []
            for h, x in re.findall(r'(?s)<a[^>]*href="([^"]+)"[^>]*>(.*?)</a>', t):
                if '.pdf' in h.lower(): L.append([urllib.parse.urljoin(u, h), re.sub(r'\s+', ' ', re.sub('<[^>]+>', '', x)).strip()[:140]])
            out[nom + '-liste'] = L[:80]; T += [(nom, h) for h, x in L if re.search(r'202[56]-', h)][:45]
        except Exception as e: out[nom + '-liste'] = repr(e)[:200]
    def un(z):
        n, h = z; f = f'/tmp/c{abs(hash(h))}.pdf'
        try:
            open(f, 'wb').write(telecharger(h, essais=1, delai=40)); return h, re.sub(r'\s+', ' ', subprocess.run(['pdftotext', f, '-'], capture_output=True, text=True).stdout)[:5200]
        except Exception as e: return h, repr(e)[:100]
    with ThreadPoolExecutor(5) as X: out['textes'] = dict(X.map(un, T))
    return out


def lancer(g):
    t = time.time()
    try: S[g.__name__] = g()
    except Exception as e: S[g.__name__] = f'{type(e).__name__} {e}'
    print(g.__name__, round(time.time() - t), 's', file=sys.stderr)


with ThreadPoolExecutor(7) as x: list(x.map(lancer, P))
open('sonde.json', 'w').write('{}'); print(json.dumps(S, ensure_ascii=False, indent=1))
