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


def essayer(nom, *args):
    import importlib; t = time.time(); m = importlib.import_module(nom); r = m.collecter(*args); return r.notes, round(time.time() - t), r.annexes


@essai
def e_pres():
    n, t, a = essayer('presidentielles', None); X = a['cache']['X']; return [n, t, {f'{an}-{k}': round(sum(v[j] for v in D.values() for j in range(3, len(v))) / sum(v[2] for v in D.values()) * 100, 3) for an, T in X.items() for k, (C, D, noms) in T.items()}]


@essai
def e_muni():
    n, t, a = essayer('municipales', None); X = a['cache']['X']; return [n, t, [X['1'].get(c) for c in ('14258', '61006', '75056')], [X['2'].get(c) for c in ('14258', '61006', '75056')], sum(1 for x in X['2'].values() if not x[5][0][0].strip())]


@essai
def e_enq():
    import enquetes as E
    t = texte(telecharger(E.SENAT)); u = re.sub(r'(?s)<(script|style).*?</\1>', '', t); i = [m.start() for m in re.finditer(r"(?i)commission d.enqu", u)]; S = E.senat(t)
    return [len(t), len(i), len(S), S[:3], S[-3:], [u[j - 350:j + 350] for j in (i[len(i) // 4], i[len(i) // 2], i[-30])]]


def lancer(g):
    t = time.time()
    try: S[g.__name__] = g()
    except Exception as e: S[g.__name__] = f'{type(e).__name__} {e}'
    print(g.__name__, round(time.time() - t), 's', file=sys.stderr)


with ThreadPoolExecutor(7) as x: list(x.map(lancer, P))
open('sonde.json', 'w').write('{}'); print(json.dumps(S, ensure_ascii=False, indent=1))
