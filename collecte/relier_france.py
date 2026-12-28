"""Chiffres nationaux et budgets des départements et des régions : prépare les fichiers des pages, sans calcul d'opinion."""
from collections import defaultdict

from collectivites import AGREGATS
from relier import annexe

# mandats présidentiels depuis 1958, dates de prise de fonction ; les deux intérims d'Alain Poher sont réunis au mandat suivant
PRESIDENTS = [['Charles de Gaulle', '1959-01-08'], ['Georges Pompidou', '1969-06-20'], ['Valéry Giscard d’Estaing', '1974-05-27'], ['François Mitterrand', '1981-05-21'], ['Jacques Chirac', '1995-05-17'], ['Nicolas Sarkozy', '2007-05-16'], ['François Hollande', '2012-05-15'], ['Emmanuel Macron', '2017-05-14']]

# ces collectivités font aussi le travail d'une commune ou d'un département : hors moyenne, montrées à part
A_PART = {'dep': ('Paris', 'Métropole de Lyon'), 'reg': ('Corse', 'Martinique', 'Guyane', 'Mayotte')}


def france(rec, ecrire):
    if X := annexe(rec, 'insee').get('X'): ecrire('economie.json', {'series': X, 'presidents': PRESIDENTS})
    c = annexe(rec, 'probite')
    if c.get('J'): ecrire('probite.json', {'J': c['J'], 'P': c['P']})
    if X := annexe(rec, 'casier').get('X'): ecrire('casier.json', X)
    c = annexe(rec, 'collectivites').get('X')
    if not c: return
    out = {'postes': AGREGATS}
    for k, A in c.items():
        ans = sorted({a for x in A.values() for a in x[2]}); der = next(a for a in reversed(ans) if sum(a in x[2] for x in A.values()) > len(A) * .8); L, M = [], defaultdict(lambda: [0, 0])
        for code, (nom, s, Y) in sorted(A.items()):
            if der not in Y or not Y[der][0]: continue
            pop, V = Y[der]; h = [round(V[str(i)] / pop) if str(i) in V else None for i in range(len(AGREGATS))]
            for i, v in enumerate(h):
                if v is not None and nom not in A_PART[k]: M[i][0] += V[str(i)]; M[i][1] += pop
            L.append([code, nom, pop, h, [[a, round(Y[a][1]['4'] / Y[a][0])] for a in ans if a in Y and Y[a][0] and '4' in Y[a][1]], V.get('4')])
        out[k] = {'an': der, 'L': L, 'part': [l[0] for l in L if l[1] in A_PART[k]], 'moy': [round(M[i][0] / M[i][1]) if M[i][1] else None for i in range(len(AGREGATS))]}
    ecrire('collectivites.json', out); print('collectivités :', {k: [len(x['L']), x['an']] for k, x in out.items() if k != 'postes'})
