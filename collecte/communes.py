"""Budget de chaque commune, comparé à celui des communes de même taille : comptes individuels de la direction générale des Finances publiques."""
import csv, io, urllib.parse
from datetime import date

from commun import Recolte, frais, propre, telecharger, texte

B = 'https://data.economie.gouv.fr/api/explore/v2.1/catalog/datasets/comptes-individuels-des-communes-fichier-global-'
SOURCE = {'titre': 'Comptes individuels des communes', 'editeur': 'Ministère de l’Économie (DGFiP)', 'licence': 'Licence Ouverte 2.0', 'url': 'https://data.economie.gouv.fr/explore/dataset/comptes-individuels-des-communes-fichier-global-2025/', 'frequence': 'une fois par an'}
VERSION, JOURS, JEUX = 1, 25, ('2023-2024', '2025')
# euros par habitant : [commune, moyenne des communes comparables]
POSTES = ['prod', 'charge', 'impo1', 'dgf', 'perso', 'subv', 'equip', 'dette']
DOM = {'101': '971', '103': '972', '102': '973', '104': '974', '106': '976'}
nombre = lambda v: round(float(v)) if v not in ('', None) else None


def insee(dep, icom):
    d = DOM.get(dep, dep[1:] if len(dep) == 3 and dep[0] == '0' else dep); return d, (d[:2] + icom.zfill(3))


def lire(t):
    """{année: {département: {code: [nom, population, groupe de comparaison, dette totale en milliers d'euros, [[commune, moyenne], …]]}}}"""
    A = {}
    for l in csv.DictReader(io.StringIO(t.lstrip('\ufeff')), delimiter=';'):
        d, c = insee(l['dep'].strip(), l['icom'].strip()); V = [[nombre(l['f' + p]), nombre(l['m' + p])] for p in POSTES]
        if not float(l['pop1'] or 0) or V[0][0] is None: continue
        A.setdefault(l['an'][:4], {}).setdefault(d, {})[c] = [propre(l['inom']), int(float(l['pop1'])), f"{propre(l['nomsst1'])}, {propre(l['nomsst2'])}", nombre(l['dette']), V]
    return A


def collecter(cache=None):
    r = Recolte()
    if not frais(cache, VERSION, JOURS):
        A = {}; champs = ['an', 'dep', 'icom', 'inom', 'pop1', 'nomsst1', 'nomsst2', 'dette'] + [x + p for p in POSTES for x in 'fm']
        for j in JEUX:
            for a, D in lire(texte(telecharger(f"{B}{j}/exports/csv?" + urllib.parse.urlencode({'select': ','.join(champs), 'delimiter': ';', 'use_labels': 'false'}), delai=180))).items(): A[a] = D
        n = {a: sum(map(len, D.values())) for a, D in A.items()}
        if len(n) < 3 or min(n.values()) < 33000: raise ValueError(f'communes lues : {n}')
        cache = {'version': VERSION, 'le': date.today().isoformat(), 'A': A}
    r.annexes['cache'] = cache; r.notes.append(' ; '.join(f'{a} : {sum(map(len, D.values()))} communes' for a, D in sorted(cache['A'].items()))); return r
