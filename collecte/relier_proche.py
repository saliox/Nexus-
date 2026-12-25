"""Complète « Ma commune » (médecins, taxe foncière, police municipale, guichets publics, votes passés) et prépare les pages santé, prisons et Conseil constitutionnel."""
from collections import Counter, defaultdict

from commun import norm
from relier import annexe

dep = lambda c: (c[:3] if c.startswith('97') or c.startswith('98') else c[:2]).lower()
SOUS_DENSE = 2.5


def simple(s): return norm(s).replace('st ', 'saint ').replace('ste ', 'sainte ')


def proche(rec, fichiers, ecrire):
    M, I, P, V = (annexe(rec, k) or {} for k in ('medecins', 'impots_locaux', 'proximite', 'votes_passes')); C = defaultdict(dict); noms = {}
    for d, L in ((k[9:-5], v) for k, v in fichiers.items() if k.startswith('communes/') and k.count('/') == 1):
        for c, x in L.items(): noms[d, simple(x[0])] = c
    pol = {}
    for k, v in (P.get('P') or {}).items():
        d, n = k.split('|'); c = noms.get((d.lower(), simple(n)))
        if c and any(v): pol[c] = v
    ans = (I.get('ans') or [])[-5:]; G = P.get('G') or {}
    for c in {*(M.get('C') or {}), *(I.get('C') or {}), *pol, *G}:
        t = (I.get('C') or {}).get(c) or {}; der = t.get(ans[-1]) if ans else None
        C[dep(c)][c] = [(M.get('C') or {}).get(c), [[(t.get(a) or [None])[0] for a in ans], der[1:]] if der else None, pol.get(c), G.get(c) or []]
    for d, x in C.items(): ecrire(f'communes/proche/{d}.json', x)
    S = V.get('X') or {}; W = defaultdict(lambda: defaultdict(dict))
    for i, s in enumerate(S):
        for c, x in S[s]['C'].items(): W[dep(c)][c][i] = x
    for d, x in W.items(): ecrire(f'communes/passe/{d}.json', {c: [v.get(i) for i in range(len(S))] for c, v in x.items()})
    ecrire('communes-proche.json', {'medecins': {'ans': M.get('ans'), 'moy': M.get('moy')}, 'impots': {'ans': ans, 'M': {a: I['M'][a] for a in ans} if ans else {}}, 'police': {'an': P.get('an'), 'total': P.get('total')}, 'scrutins': [[s, x['N'], x['fr']] for s, x in S.items()]})
    print('communes, vie pratique :', sum(map(len, C.values())), '; polices municipales placées :', len(pol), 'sur', sum(any(v) for v in (P.get('P') or {}).values()), '; votes passés :', len(S), 'scrutins')


def sante(rec, fichiers, ecrire):
    M = annexe(rec, 'medecins') or {}
    if not M: return
    N, T = Counter(), Counter()
    pop = {c: x[1] or 0 for k, L in fichiers.items() if k.startswith('communes/') and k.count('/') == 1 for c, x in L.items()}
    for c, v in M['C'].items():
        if v[-1] and v[-1][0] is not None and c in pop: T[dep(c)] += pop[c]; N[dep(c)] += pop[c] if v[-1][0] < SOUS_DENSE else 0
    der = max(x[5] for x in M['maternites'])
    ecrire('sante.json', {'ans': M['ans'], 'moy': M['moy'], 'seuil': SOUS_DENSE, 'deps': {d: round(N[d] / n * 100, 1) for d, n in sorted(T.items()) if n}, 'part': round(sum(N.values()) / sum(T.values()) * 100, 1) if T else None, 'lits': M['lits'], 'medecins': M['medecins'], 'parAn': M['parAn'], 'fermees': [x for x in M['maternites'] if x[5] < der], 'ouvertes': len([x for x in M['maternites'] if x[5] == der]), 'der': der})


def divers(rec, ecrire):
    X = annexe(rec, 'prisons')
    if X: ecrire('prisons.json', {k: X[k] for k in ('total', 'nations', 'peines', 'infractions', 'fichier')})
    L = annexe(rec, 'sages', 'membres')
    if L: ecrire('sages.json', L)
