"""Sonde : regarde une source avant d'écrire ou de modifier un collecteur. Ne publie rien."""
import csv, io, json, re, sys, time, urllib.parse, zipfile
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from urllib.request import Request, urlopen
sys.path.insert(0, 'collecte')
from commun import UA, liste, norm, propre, telecharger, texte
S, P = {}, []
Q = urllib.parse.quote


def essai(g): P.append(g); return g


def j(u, donnees=None, entetes={}):
    with urlopen(Request(u, headers={**UA, **entetes}, data=donnees), timeout=90) as r: return json.loads(r.read())


def tete(u, n=9000, delai=200):
    b = telecharger(u, delai=delai); return [len(b), texte(b[:n]) if b[:2] != b'PK' else 'zip', b]


@essai
def elections():
    import elections as E
    X = E.collecter().annexes['cache']; S = X['S']
    return {'cles': {a: {t: [len(D), list(D)[:3], D[list(D)[0]]] for t, D in x.items()} for a, x in X['X'].items()}, 'sen': [len(S), S['Ain'] if 'Ain' in S else list(S.items())[:2]], 'nuances': {a: sorted({c[0] for D in x.values() for v in D.values() for c in v[3]}) for a, x in X['X'].items()}, 'dep': sorted({k.split('|')[0] for k in X['X']['2024']['1']})[:120]}


@essai
def petitions():
    import petitions as E
    r = E.collecter(); X = r.annexes['petitions']; return [r.notes, X['statuts'], X['paliers'], X['signatures'], len(X['L']), X['L'][:45], [p for p in X['L'] if p[5]][:6]]


@essai
def ademe():
    import ademe as E
    r = E.collecter(); X = r.annexes['ademe']; return [r.notes, X['total'], X['ans'], sorted(([v[1], k, v[0], v[2][:1]] for k, v in X['A'].items()), reverse=True)[:25]]


@essai
def structure_ue():
    import bruxelles as E
    from collections import defaultdict
    C, ex, n = Counter(), {}, 0
    def marche(e, p):
        for x in e:
            q = p + '/' + x.tag; C[q] += 1
            if q not in ex and x.text and x.text.strip(): ex[q] = x.text.strip()[:60]
            marche(x, q)
    for e in E.elements(telecharger(E.REGISTRE), 'interestRepresentative'):
        if (E.txt(e, 'headOffice/country') or '') == 'FRANCE': n += 1; marche(e, '')
    return [n, [[k, v, ex.get(k)] for k, v in C.most_common(130)]]


@essai
def bruxelles():
    import bruxelles as E
    r = E.collecter(); A = r.annexes; O = A['organisations']; return [r.notes, [[len(L), O[i], L[:2]] for i, L in sorted(A['reunions'].items(), key=lambda x: -len(x[1]))[:30]], {c: L[:25] for c, L in A['commissaires'].items()}, [o for o in O.values() if 'EDF' in (o[0] or '')][:5]]


@essai
def initiatives():
    import initiatives as E
    r = E.collecter(); X = r.annexes['cache']; k = '17-v1'; D = X[k]['D']; out = [r.notes, sorted(([len(v[0]), v[1], len(v[2]), a] for a, v in D.items()), reverse=True)[:8], D.get('PA722190'), sum(sum(p[3] for p in v[0]) for v in D.values())]
    for d in [v[0][0][2] for v in D.values() if v[0]][:3] + [v[2][0][2] for v in D.values() if v[2]][:3]:
        u = f'https://www.assemblee-nationale.fr/dyn/17/dossiers/{d}'
        try:
            with urlopen(Request(u, headers=UA), timeout=40) as x: out.append([u, x.status, x.url])
        except Exception as e: out.append([u, str(e)])
        time.sleep(1)
    return out


@essai
def deports():
    import assemblee as E
    r = E.collecter(); F = r.fiches; return [r.annexes['deports'], F['an-PA720242']['mandats'], sum(1 for f in F.values() if f['t'] == 'personne')]


def lancer(g):
    t = time.time()
    try: S[g.__name__] = g()
    except Exception as e: S[g.__name__] = f'{type(e).__name__} {e}'
    print(g.__name__, round(time.time() - t), 's', file=sys.stderr)


with ThreadPoolExecutor(7) as x: list(x.map(lancer, P))
open('sonde.json', 'w').write('{}'); print(json.dumps(S, ensure_ascii=False, indent=1))
