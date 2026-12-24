"""Complète la page d'une commune : ses députés et sénateurs, son vote, son eau, la délinquance enregistrée. Prépare aussi les comparaisons européennes et la dépense publique."""
import re
from collections import defaultdict

from commun import norm
from relier import annexe


def elus(F, deps):
    """({département: {circonscription: [[id, nom, groupe]…]}}, {département: [[id, nom, groupe]…]}), élus en fonction seulement, d'après le mandat écrit sur leur fiche."""
    code = {norm(n).removeprefix('la '): c for c, n in deps}; D, S = defaultdict(lambda: defaultdict(list)), defaultdict(list)
    for id, f in F.items():
        if f['t'] != 'personne' or f.get('actif') != 1: continue
        for titre, lieu, debut, fin, *_ in f.get('mandats') or []:
            if fin or not debut or not lieu: continue
            if titre.startswith('Député') and (m := re.match(r'(.+), (\d+)(?:re|e) circonscription$', lieu)):
                if c := code.get(norm(m[1]).removeprefix('la ')): D[c][m[2]].append([id, f['n'], f.get('fac') or '']); break
            elif titre.startswith('Sénat') and (c := code.get(norm(lieu).removeprefix('la '))): S[c].append([id, f['n'], f.get('fac') or '']); break
    return D, {c: sorted(L, key=lambda x: norm(x[1])) for c, L in S.items()}


def plus(F, rec, fichiers, ecrire):
    E, X, V = annexe(rec, 'eau').get('X') or {}, annexe(rec, 'delinquance'), annexe(rec, 'vote_commune'); deps = [(x[0], x[1]) for x in (fichiers.get('locaux.json') or {}).get('deps', [])]
    if not deps: return
    D, S = elus(F, deps); C = defaultdict(dict); dep = lambda c: c[:3] if c[:2] in ('97', '98') else c[:2]
    codes = set().union(*(x['A'] for x in E.values()), X.get('A') or {}, V.get('P1') or {}, V.get('G') or {})
    for c in sorted(codes):
        g = (V.get('G') or {}).get(c)
        C[dep(c)][c] = [[[a, *x['A'][c]] for a, x in sorted(E.items()) if c in x['A']], (X.get('A') or {}).get(c, []), [(V.get('P1') or {}).get(c), (V.get('P2') or {}).get(c), g and g[:4]], g[4] if g else []]
    connus = {c for c, _ in deps}
    for d, L in C.items():
        if d in connus: ecrire(f'communes/plus/{d.lower()}.json', {'dp': {k: v for k, v in sorted(D.get(d, {}).items(), key=lambda x: int(x[0]))}, 'sn': S.get(d, []), 'c': L})
    I = X.get('I') or []; an = (X.get('ans') or [None])[-1]; taux = {}
    for d, x in (X.get('D') or {}).items():
        taux[d.lower()] = [round(x[i][an][0] / x[i][an][2] * 1000, 2) if i in x and an in x[i] and x[i][an][2] else None for i in I]
    tous = [(sum(x[i][an][0] for x in X['D'].values() if i in x and an in x[i]), sum(x[i][an][2] for x in X['D'].values() if i in x and an in x[i])) for i in I] if I else []
    ecrire('communes-plus.json', {'I': I, 'ans': X.get('ans') or [], 'taux': taux, 'france': [round(n / p * 1000, 2) if p else None for n, p in tous], 'N1': V.get('N1') or [], 'N2': V.get('N2') or [], 'eau': {a: x['jusque'] for a, x in E.items()},
                                  'nc': {a: [sum(1 for v in x['A'].values() if v[2]), sum(1 for v in x['A'].values() if v[1]), len(x['A'])] for a, x in E.items()}})
    print('communes complétées :', sum(map(len, C.values())), '; députés placés :', sum(len(v) for x in D.values() for v in x.values()), '; sénateurs :', sum(map(len, S.values())))


def voisins(rec, ecrire):
    c = annexe(rec, 'voisins')
    if c.get('X'): ecrire('voisins.json', c['X']); ecrire('depenses.json', c['depenses'])
