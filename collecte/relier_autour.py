"""Complète « Ma commune » (carburants, hygiène, accidents, logements vides, terres bétonnées, fibre, Ehpad) et prépare les pages prix, immigration, trains, ONU, route et hauts salaires."""
import json
from collections import defaultdict
from pathlib import Path

from relier import annexe
from relier_proche import dep

RED = Path(__file__).resolve().parents[1] / 'redaction'
STATIONS = 8  # par commune


def ville(c):
    """Paris, Lyon et Marseille : les arrondissements sont réunis."""
    return '75056' if '75101' <= c <= '75120' else '69123' if '69381' <= c <= '69389' else '13055' if '13201' <= c <= '13216' else c


def somme(D, vide):
    S = {}
    for c, v in D.items(): k = ville(c); S[k] = [a + b for a, b in zip(S.get(k, vide), v)]
    return S


def autour(rec, ecrire):
    X = {k: annexe(rec, k) or {} for k in ('hygiene', 'route', 'vacants', 'sols', 'fibre', 'ehpad')}; C = defaultdict(lambda: [None] * 7); nat = {}
    Q = (rec.get('carburants') or {}).get('annexes') or {}
    if Q:
        S = defaultdict(list)
        for c, L in Q['C'].items(): S[ville(c)] += L
        for c, L in S.items():
            L.sort(key=lambda s: (min((v for v in s[1][:3] if v), default=9), s[0])); C[c][0] = [len(L), L[:STATIONS]]
        nat['carburants'] = {'M': Q['M'], 'le': Q['le'], 'n': Q['n']}
    if H := X['hygiene']:
        S = defaultdict(lambda: defaultdict(lambda: [0] * 4)); K = defaultdict(list)
        for c, F in H['C'].items():
            for f, v in F.items(): S[ville(c)][f] = [a + b for a, b in zip(S[ville(c)][f], v)]
        for c, L in H['K'].items(): K[ville(c)] += L
        for c, F in S.items(): C[c][1] = [F, sorted(K.get(c, []), key=lambda k: (-k[1], k[0]))]
        nat['hygiene'] = {'F': H['F'], 'dates': H['dates']}
    if R := X['route']:
        ans = sorted(R['T']); S = defaultdict(lambda: {a: [0, 0, 0] for a in ans})
        for c, V in R['C'].items():
            for a, v in V.items(): S[ville(c)][a] = [x + y for x, y in zip(S[ville(c)][a], v)]
        for c, V in S.items(): C[c][2] = [V[a] for a in ans]
        nat['route'] = {'ans': ans}
        D = defaultdict(lambda: [0, 0, 0])
        for c, V in S.items(): D[dep(c)] = [x + y for x, y in zip(D[dep(c)], V[ans[-1]])]
        ecrire('route.json', {'ans': ans, 'T': [R['T'][a] for a in ans], 'D': dict(sorted(D.items()))})
    if V := X['vacants']:
        for c, v in V['C'].items(): C[c][3] = v
        nat['vacants'] = {'ans': V['ans'], 'part': round(sum(v[0] for v in V['C'].values()) / sum(v[2] for v in V['C'].values()) * 100, 1)}
    if Z := X['sols']:
        for c, v in Z['C'].items(): C[c][4] = v
        t = [sum(v[i] for v in Z['C'].values()) for i in range(5)]; nat['sols'] = {'fin': Z['fin'], 'ha': [round(t[0] / 1e4), round(t[1] / 1e4)], 'part': round((t[0] + t[1]) / t[4] * 100, 2)}
    if F := X['fibre']:
        S = somme(F['C'], [0, 0])
        for c, v in S.items(): C[c][5] = v
        nat['fibre'] = {'date': F['date'], 'part': round(sum(v[1] for v in S.values()) / sum(v[0] for v in S.values()) * 100, 1)}
    if E := X['ehpad']:
        S = defaultdict(list)
        for c, L in E['C'].items(): S[ville(c)] += L
        for c, L in S.items(): C[c][6] = sorted(L, key=lambda e: (e[1], e[0]))
        nat['ehpad'] = {k: E[k] for k in ('mois', 'median', 'bas', 'haut', 'n')}
    P = defaultdict(dict)
    for c, v in C.items(): P[dep(c)][c] = v
    for d, x in P.items(): ecrire(f'communes/autour/{d}.json', x)
    ecrire('autour.json', nat); print('autour de chez soi :', len(C), 'communes,', len(nat), 'thèmes sur 7')


def pages(rec, ecrire):
    for k, f in (('prix', 'prix.json'), ('immigration', 'immigration.json'), ('trains', 'trains.json'), ('hauts_salaires', 'hauts-salaires.json')):
        if X := annexe(rec, k): ecrire(f, {a: b for a, b in X.items() if a not in ('version', 'le')})
    if O := annexe(rec, 'onu'):
        T = json.loads((RED / 'onu.json').read_text(encoding='utf-8')); K = sorted(((k.lower(), v) for k, v in T['titres'].items()), key=lambda k: -len(k[0]))
        fr = lambda t: next((v for k, v in K if t.lower().startswith(k)), None)
        ecrire('onu.json', {k: O[k] for k in ('ans', 'themes', 'avec', 'debut', 'fin', 'n')}); ecrire('onu-votes.json', [[*l, fr(l[2])] for l in O['L']])
    if P := annexe(rec, 'prisons_lieux'): ecrire('prisons-lieux.json', {k: P[k] for k in ('date', 'places', 'detenus', 'suite', 'L')})
