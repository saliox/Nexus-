"""Comment chaque commune a voté (présidentielle 2022, législatives 2024) et dans quelle circonscription elle se trouve. Scrutins passés : lus une fois, puis gardés."""
from collections import defaultdict
from datetime import date

from commun import Recolte, propre, telecharger, titre_nom
from elections import JEUX, adresse, entier, lire, table

SOURCE = {'titre': 'Résultats définitifs par commune, présidentielle 2022 et législatives 2024', 'editeur': 'Ministère de l’Intérieur', 'licence': 'Licence Ouverte', 'url': 'https://www.data.gouv.fr/organizations/ministere-de-l-interieur/', 'frequence': 'après chaque scrutin'}
VERSION, MINI = 1, 34000
PRES = (('62581fdf02e05e365ea227a1', r'subcom-t1-france-entiere\.txt$'), ('626a86215fb310e32b48b137', r'subcom-t2-france-entiere\.txt$')); LEGIS = ('6682d0c255dcda5df20b1d90', r'par-communes\.csv$')
OUTREMER = {'ZA': '971', 'ZB': '972', 'ZC': '973', 'ZD': '974', 'ZM': '976', 'ZS': '975', 'ZX': '977', 'ZW': '986', 'ZP': '987', 'ZN': '988'}


def insee(dep, com):
    """« ZA », « 105 » → « 97105 » ; « 01 », « 004 » → « 01004 »."""
    d = OUTREMER.get(dep, dep.zfill(2)); return d[:2] + com.zfill(3) if d.startswith('97') and len(d) == 3 else d + com.zfill(3) if len(d) == 2 else d[:2] + com.zfill(3)


def presidentielle(b):
    """({code: [inscrits, votants, exprimés, voix…]}, noms) dans l'ordre officiel des panneaux."""
    L, A, N = table(b), {}, []
    for l in L[1:]:
        C = [[propre(l[j + 3]).title() + ' ' + titre_nom(propre(l[j + 2])), entier(l[j + 4])] for j in range(19, len(l) - 4, 7) if l[j + 2].strip()]; N = N or [c[0] for c in C]
        if [c[0] for c in C] != N: raise ValueError(f'ordre des candidats inattendu : {l[:4]}')
        A[insee(l[0], l[2])] = [entier(l[5]), entier(l[8]), entier(l[16]), *[c[1] for c in C]]
    return A, N


def legislatives(b, C):
    """{code: [inscrits, votants, exprimés, {nuance: voix}, [circonscriptions]]}. La circonscription se lit aux candidats : un même nom n'est candidat qu'à un endroit du département."""
    L = table(b); T = [propre(c) for c in L[0]]; dep, com, ins, vot, exp = (T.index(c) for c in ('Libellé département', 'Code commune', 'Inscrits', 'Votants', 'Exprimés')); deb = T.index('Numéro de panneau 1'); pas = T.index('Numéro de panneau 2') - deb; ou = {(k.split('|')[0], c[1], c[2]): int(k.split('|')[1]) for k, x in C.items() for c in x[3]}; A = {}
    for l in L[1:]:
        V, K, d = defaultdict(int), defaultdict(int), propre(l[dep])
        for j in range(deb, len(l) - pas + 1, pas):
            if not l[j + 2].strip(): continue
            v = entier(l[j + 5]); V[l[j + 1].strip()] += v; n = ou.get((d, titre_nom(propre(l[j + 2])), propre(l[j + 3])))
            if n and v: K[n] += v
        A[l[com].strip().zfill(5)] = [entier(l[ins]), entier(l[vot]), entier(l[exp]), dict(sorted(V.items(), key=lambda x: -x[1])), sorted(K)]
    return A


def collecter(cache=None):
    r = Recolte()
    if not cache or cache.get('version') != VERSION:
        (P1, N1), (P2, N2) = (presidentielle(telecharger(adresse(*x), delai=200)) for x in PRES); G = legislatives(telecharger(adresse(*LEGIS), delai=200), lire(telecharger(adresse(*JEUX['2024', 1]))))
        if min(len(P1), len(P2), len(G)) < MINI: raise ValueError(f'{len(P1)}, {len(P2)}, {len(G)} communes')
        cache = {'version': VERSION, 'le': date.today().isoformat(), 'N1': N1, 'N2': N2, 'P1': P1, 'P2': P2, 'G': G}
    r.annexes['cache'] = cache; r.notes.append(f"{len(cache['P1'])} communes à la présidentielle, {len(cache['G'])} aux législatives, {sum(not x[4] for x in cache['G'].values())} sans circonscription reconnue"); return r
