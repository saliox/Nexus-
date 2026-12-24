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
def m_ue():
    import argent_ue as M
    x = M.annee(M.lignes(telecharger(M.B + 'download/2024_FTS_dataset_en.xlsx', delai=180))); S = sorted(x['S'].items(), key=lambda y: -y[1][2]); from collections import Counter as K
    dispo = {}
    for an in (2018, 2019, 2020, 2021, 2022, 2023):
        try: r = urlopen(Request(M.B + f'download/{an}_FTS_dataset_en.xlsx', headers={'User-Agent': UA}, method='HEAD'), timeout=30); dispo[an] = [r.status, r.headers.get('Content-Length')]
        except Exception as e: dispo[an] = repr(e)[:80]
    return [x['tot'], x['sans'], x['n'], x['P'], x['publie'], len(S), K(v[1] for _, v in S).most_common(12), S[:12], S[500:503], dispo]


@essai
def m_climat():
    import climat as M
    c = M.collecter().annexes['cache']; A = c['A']; T = sorted(A.items(), key=lambda y: -(y[1][3][0][1] or 0)); from collections import Counter as K
    return [c['n'], len(A), K(v[1] for v in A.values()).most_common(8), [[s, v[0][:40], v[1], v[3][:3]] for s, v in T[:45]], A.get('542051180'), A.get('552120784')]


@essai
def m_oper():
    import operateurs as M
    c = M.collecter().annexes['cache']; O = c['O']; return [len(O), c['emplois'], list(O.items())[:4], sorted(((k, v[1]) for k, v in O.items() if v[1]), key=lambda y: -y[1][1])[:12], sorted(((k, y) for k, v in O.items() for y in v[2]), key=lambda y: -(y[1][3] or 0))[:25], sum(1 for v in O.values() if v[1] and v[2])]


@essai
def m_cc():
    import ccomptes as M; from collections import Counter as K
    M.PREMIER = 12; c = M.collecter().annexes['cache']; L = list(c['L'].values()); return [len(L), c['fond'], L[:6], K(x[1] for x in L).most_common(25), K(x[4] for x in L).most_common(20)]


@essai
def m_com():
    import communes as M
    c = M.collecter().annexes['cache']['A']; return [{a: [len(D), sorted(D)[:3], sorted(D)[-8:], sum(map(len, D.values()))] for a, D in c.items()}, c['2025']['14']['14258'], c['2024']['14']['14258'], list(c['2025'].get('971', {}).items())[:2], list(c['2025'].get('2A', {}).items())[:1], c['2025'].get('75')]


def lancer(g):
    t = time.time()
    try: S[g.__name__] = g()
    except Exception as e: S[g.__name__] = f'{type(e).__name__} {e}'
    print(g.__name__, round(time.time() - t), 's', file=sys.stderr)


with ThreadPoolExecutor(7) as x: list(x.map(lancer, P))
open('sonde.json', 'w').write('{}'); print(json.dumps(S, ensure_ascii=False, indent=1))
