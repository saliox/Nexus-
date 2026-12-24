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
    n, t, a = essayer('presidentielles', None); out = {}
    for an, T in sorted(a['cache']['X'].items()):
        for k, (C, D, noms) in sorted(T.items()):
            tot = [sum(v[j] for v in D.values()) for j in range(3 + len(C))]; out[f'{an}-{k}'] = [len(D), tot[:3], [[c, tot[3 + j], round(tot[3 + j] / tot[2] * 100, 2)] for j, c in enumerate(C)]]
    return [n, t, out, {c: noms[c] for c in noms}]


@essai
def e_cada():
    n, t, a = essayer('cada', None); c = a['cache']; import random; random.seed(8); L = [x for v in c['A'].values() for x in v[2]]; return [n, t, sum(not x[3] for x in L), len(L), [x[3] for x in random.sample([x for x in L if x[3]], 60)]]


@essai
def e_sante():
    n, t, a = essayer('sante', None); c = a['cache']; S = lambda k: sorted((b for b in c['B'] if b[0] == k), key=lambda b: -b[4])
    return [n, t, {k: [len(S(k)), [b[:7] + [b[7][:1]] for b in S(k)[:12]]] for k in ('PRE', 'AUS', 'FON')}, len(json.dumps(c))]


@essai
def entetes():
    out = {}
    for id in ('5901a718c751df3f49b29ff8', '62581fdf02e05e365ea227a1', '626a86215fb310e32b48b137', '5914141088ee386741d8d6f1'):
        for f in j(f'https://www.data.gouv.fr/api/1/datasets/{id}/')['resources']:
            if re.search(r'dpt.*txt$|BVot.*txt$', f['url']): L = texte(telecharger(f['url'])).splitlines(); out[f['url'][-60:]] = [len(L), L[0][:700], L[1][:400]]
    return out


@essai
def e_enq():
    n, t, a = essayer('enquetes', None); c = a['cache']; return [n, t, {k: v[:3] for k, v in c['an'].items()}, c['senat'][:4], c['senat'][-4:], sum(x[0] is None for x in c['senat'])]


@essai
def e_fin():
    import json as J, urllib.request; b = urlopen(Request('https://saliox.github.io/Nexus-/donnees/index-organisations.json', headers=UA), timeout=60).read(); S = sorted(set(re.findall(r'siren-(\d{9})', b.decode())))[:3000]
    n, t, a = essayer('finances', None, {'x': {'fiches': {'siren-' + s: 1 for s in S} | {'siren-652014051': 1, 'siren-300349636': 1, 'siren-552032534': 1}}}); c = a['cache']
    return [len(S), n, t, [c['A'].get(k) for k in ('652014051', '300349636', '552032534')], list(c['A'].items())[:3]]


@essai
def municipales():
    out = {}
    for id in ('69c17fed9f18c7781fd11a14', '69b82a7de5d58cc06ad35ce0'):
        for f in j(f'https://www.data.gouv.fr/api/1/datasets/{id}/')['resources']:
            if re.search(r'municipales-2026-resultats-communes', f['url']): L = texte(telecharger(f['url'])).splitlines(); out[f['url']] = [len(L), L[0][:1500], L[1][:700], L[-1][:500]]
    return out


def lancer(g):
    t = time.time()
    try: S[g.__name__] = g()
    except Exception as e: S[g.__name__] = f'{type(e).__name__} {e}'
    print(g.__name__, round(time.time() - t), 's', file=sys.stderr)


with ThreadPoolExecutor(7) as x: list(x.map(lancer, P))
open('sonde.json', 'w').write('{}'); print(json.dumps(S, ensure_ascii=False, indent=1))
