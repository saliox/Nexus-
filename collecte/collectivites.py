"""Comptes des départements et des régions depuis 2012 : recettes, dépenses, dette, allocations. Budgets principaux et annexes réunis."""
import json, urllib.parse
from datetime import date

from commun import Recolte, frais, telecharger

B = 'https://data.ofgl.fr/api/explore/v2.1/catalog/datasets/'
SOURCE = {'titre': 'Comptes consolidés des départements et des régions', 'editeur': 'Observatoire des finances et de la gestion publique locales', 'licence': 'Licence Ouverte 2.0', 'url': 'https://data.ofgl.fr/explore/dataset/ofgl-base-departements-consolidee/', 'frequence': 'une fois par an'}
VERSION, JOURS = 1, 20
AGREGATS = ['Recettes de fonctionnement', 'Dépenses de fonctionnement', 'Frais de personnel', "Dépenses d'équipement", 'Encours de dette', 'Allocations RSA', 'Allocations APA', 'Subventions aux personnes de droit privé', 'Dotation globale de fonctionnement']
JEUX = {'dep': 'ofgl-base-departements-consolidee', 'reg': 'ofgl-base-regions-consolidee'}


def ranger(L, k):
    """{code: [nom, siren, {année: [population, {rang de l'agrégat: euros}]}]}"""
    A = {}
    for l in L:
        x = A.setdefault(l[f'{k}_code'], ['', l.get('siren'), {}]); x[0] = l[f'{k}_name']; y = x[2].setdefault(str(l['exer'])[:4], [l.get('ptot') or 0, {}])
        y[1][str(AGREGATS.index(l['agregat']))] = round(l['montant'] or 0) + y[1].get(str(AGREGATS.index(l['agregat'])), 0)
    return A


def collecter(cache=None):
    r = Recolte()
    if not frais(cache, VERSION, JOURS):
        X = {}
        for k, jeu in JEUX.items():
            q = urllib.parse.urlencode({'select': f'exer,{k}_code,{k}_name,siren,agregat,montant,ptot', 'where': 'agregat in (' + ','.join('"' + a + '"' for a in AGREGATS) + ')'})
            X[k] = ranger(json.loads(telecharger(f'{B}{jeu}/exports/json?{q}', delai=120)), k)
        if len(X['dep']) < 90 or len(X['reg']) < 13: raise ValueError(f"{len(X['dep'])} départements, {len(X['reg'])} régions")
        cache = {'version': VERSION, 'le': date.today().isoformat(), 'X': X}
    r.annexes['cache'] = cache; r.notes.append(f"{len(cache['X']['dep'])} départements, {len(cache['X']['reg'])} régions"); return r
