"""Lecture d'un tableau d'Eurostat (format JSON-stat), ligne par ligne. Outil partagé par les collecteurs « prix » et « immigration »."""
import json
from itertools import product

from commun import telecharger

B = 'https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/'


def lignes(x):
    """({dimension: code}, valeur) pour chaque case remplie."""
    D = [list(sorted(x['dimension'][d]['category']['index'].items(), key=lambda k: k[1])) for d in x['id']]
    for i, c in enumerate(product(*D)):
        v = x['value'].get(str(i))
        if v is not None: yield dict(zip(x['id'], (k for k, _ in c))), v


def tableau(jeu, filtres, delai=120):
    return json.loads(telecharger(f'{B}{jeu}?format=JSON&lang=FR&geo=FR&{filtres}', delai=delai))


def noms(x, dimension): return x['dimension'][dimension]['category']['label']
