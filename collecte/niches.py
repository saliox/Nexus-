"""Niches fiscales (« dépenses fiscales ») : chaque avantage d'impôt, son coût et l'impôt concerné."""
import json, urllib.parse
from datetime import date

from commun import Recolte, frais, propre, telecharger

J = 'https://data.economie.gouv.fr/api/explore/v2.1/catalog/datasets/plf-2026-budget-vert'
SOURCE = {'titre': 'Projet de loi de finances pour 2026, liste des dépenses fiscales (annexe sur l’environnement)', 'editeur': 'Ministère de l’Économie', 'licence': 'Licence Ouverte 2.0', 'url': 'https://data.economie.gouv.fr/explore/dataset/plf-2026-budget-vert/', 'frequence': 'annuelle'}
VERSION, JOURS = 1, 30
AN = (('execution_2024_cp', '2024'), ('lfi_2025_cp_ou_prevision_2025_si_depense_fiscale', '2025'), ('plf_2026_cp_ou_prevision_2026_si_depense_fiscale', '2026'))


def lire(L):
    """[[code, nom, impôt, mission, 2024, 2025, 2026, effet sur l'environnement]] ; un avantage réparti sur plusieurs lignes est réuni."""
    G = {}
    for x in L:
        k = str(x['code_depense']); g = G.setdefault(k, [k, propre(x['libelle']), propre(x.get('impot_si_depense_fiscale') or ''), propre(x.get('mission') or ''), None, None, None, propre(x.get('cotation_globale') or '')])
        for i, (c, _) in enumerate(AN):
            if x.get(c) is not None: g[4 + i] = round((g[4 + i] or 0) + x[c])
    return sorted(G.values(), key=lambda g: (-(g[6] or 0), g[0]))


def collecter(cache=None):
    r = Recolte()
    if not frais(cache, VERSION, JOURS):
        L = lire(json.loads(telecharger(f'{J}/exports/json?where=' + urllib.parse.quote("type_depense='Dépenses fiscales'"), delai=90)))
        if len(L) < 300: raise ValueError(f'Volume anormal : {len(L)}')
        cache = {'version': VERSION, 'le': date.today().isoformat(), 'L': L, 'ans': [a for _, a in AN]}
    r.annexes['cache'] = cache; r.notes.append(f"Niches fiscales : {len(cache['L'])}, {round(sum(x[6] or 0 for x in cache['L']) / 1e9, 1)} milliards d'euros prévus en 2026")
    return r
