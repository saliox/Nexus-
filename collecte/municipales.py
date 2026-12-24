"""Municipales de mars 2026 : listes, voix et participation dans chaque commune. Scrutin passé : lu une fois, puis gardé."""
import csv, io, re

from commun import Recolte, propre, telecharger, texte, titre_nom
from elections import adresse, entier

SOURCE = {'titre': 'Résultats des élections municipales de mars 2026', 'editeur': 'Ministère de l’Intérieur', 'licence': 'Licence Ouverte', 'url': 'https://www.data.gouv.fr/datasets/69b82a7de5d58cc06ad35ce0', 'frequence': 'à chaque élection'}
VERSION, MOTIF = 2, r'/municipales-2026-resultats-communes-2026[^/]*\.csv$'
JEUX = {1: '69b82a7de5d58cc06ad35ce0', 2: '69c17fed9f18c7781fd11a14'}


def lire(t):
    """{code commune: [département, commune, inscrits, votants, exprimés, [[tête de liste, liste, nuance, voix], …]]}. Au premier tour, le ministère ne donne pas la tête de liste : seulement le nom de la liste."""
    L = csv.reader(io.StringIO(t), delimiter=';'); T = [propre(c) for c in next(L)]; k = {c: T.index(c) for c in ('Code département', 'Code commune', 'Libellé commune', 'Inscrits', 'Votants', 'Exprimés')}; P, R = [], {}
    while f'Voix {len(P) + 1}' in T: P.append([T.index(f'{c} {len(P) + 1}') for c in ('Prénom candidat', 'Nom candidat', 'Libellé abrégé de liste', 'Nuance liste', 'Voix')] + [T.index(f'Libellé de liste {len(P) + 1}') if f'Libellé de liste {len(P) + 1}' in T else None])
    for l in L:
        if len(l) < 20: continue
        l += [''] * (len(T) - len(l)); C = [[f'{propre(l[a])} {titre_nom(propre(l[b]))}', propre(l[c]) if g is None or len(propre(l[c])) > 8 else propre(l[g])[:90], propre(l[d]), entier(l[e])] for a, b, c, d, e, g in P if (l[b] + l[c]).strip() and l[e].strip()]
        if C: R[l[k['Code commune']]] = [l[k['Code département']], propre(l[k['Libellé commune']]), entier(l[k['Inscrits']]), entier(l[k['Votants']]), entier(l[k['Exprimés']]), sorted(C, key=lambda c: -c[3])]
    return R


def collecter(cache=None):
    r = Recolte()
    if not cache or cache.get('version') != VERSION:
        X = {str(t): lire(texte(telecharger(adresse(id, MOTIF)))) for t, id in JEUX.items()}
        if len(X['1']) < 33000 or len(X['2']) < 1200: raise ValueError(f"{len(X['1'])} et {len(X['2'])} communes")
        cache = {'version': VERSION, 'X': X}
    r.annexes['cache'] = cache; r.notes.append(f"{len(cache['X']['1'])} communes au premier tour, {len(cache['X']['2'])} au second"); return r
