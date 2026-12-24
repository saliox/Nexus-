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


def tete(u, n=9000, delai=200):
    b = telecharger(u, delai=delai); return [len(b), texte(b[:n]) if b[:2] != b'PK' else 'zip', b]


def ods(base, ds, **k):
    return j(f'{base}/api/explore/v2.1/catalog/datasets/{ds}/records?' + urllib.parse.urlencode(k))


def tenter(d):
    out = {}
    for k, f in d.items():
        try: out[k] = f()
        except Exception as e: out[k] = repr(e)[:300]
    return out


def ligne_csv(b, sep=',', n=3):
    t = texte(b); L = list(csv.reader(io.StringIO(t), delimiter=sep)); return [len(L), L[:n]]


@essai
def ecarts():
    import presidentielles as P
    out = {}
    for f in json.loads(texte(telecharger(P.SCPO)))['resources']:
        m = re.search(r'presi(\d{4})t(\d)_circ\.csv$', f['url'])
        if not m: continue
        L = list(csv.reader(io.StringIO(texte(telecharger(f['url']))))); T = [propre(x) for x in L[0]]; k = T.index('Blancs et nuls') + 1 if 'Blancs et nuls' in T else T.index('Exprimés') + 1; e = T.index('Exprimés'); X = []
        for l in L[1:]:
            if len(l) < len(T) or not l[0].strip(): continue
            v = [P.ent(x) for x in l[k:len(T)]]
            if abs(sum(v) - P.ent(l[e])) > 50: X.append([l, sum(v) - P.ent(l[e])])
        if X: out[m[0]] = [T, len(X), sorted(X, key=lambda x: -abs(x[1]))[:8], sum(x[1] for x in X)]
    return out


@essai
def muni():
    import municipales as M
    out = {}
    for t, id in M.JEUX.items():
        u = M.adresse(id, M.MOTIF); b = telecharger(u); x = texte(b); L = x.split('\n'); out[str(t)] = [u, len(b), b[:60].hex(), len(L), L[0][:900], [l[:500] for l in L[1:4]], [r['url'] for r in json.loads(texte(telecharger(f'https://www.data.gouv.fr/api/1/datasets/{id}/')))['resources']]]
    return out


def lancer(g):
    t = time.time()
    try: S[g.__name__] = g()
    except Exception as e: S[g.__name__] = f'{type(e).__name__} {e}'
    print(g.__name__, round(time.time() - t), 's', file=sys.stderr)


with ThreadPoolExecutor(7) as x: list(x.map(lancer, P))
open('sonde.json', 'w').write('{}'); print(json.dumps(S, ensure_ascii=False, indent=1))
