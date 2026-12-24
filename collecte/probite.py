"""Corruption et autres atteintes à la probité : infractions enregistrées et décisions de justice, comptées par l'Agence française anticorruption. Aucun nom."""
import json
from collections import defaultdict
from datetime import date

from commun import Recolte, frais, telecharger

B = 'https://data.economie.gouv.fr/api/explore/v2.1/catalog/datasets/'
JUGES, POLICE = 'atteintes-a-la-probite-dans-les-decisions-de-justice-donnees-nationales-agregees-2021-2025', 'ssmsi-afa-atteintes-a-la-probite0'
SOURCE = {'titre': 'Atteintes à la probité', 'editeur': 'Agence française anticorruption', 'licence': 'Licence Ouverte 2.0', 'url': 'https://data.economie.gouv.fr/explore/dataset/' + JUGES + '/', 'frequence': 'une fois par an'}
VERSION, JOURS = 1, 20


def decisions(L):
    """Nombre d'affaires. Un nombre masqué par la source (moins de cinq) reste masqué : None."""
    V = defaultdict(list)
    for l in L: V[l['vue']].append(l)
    n = lambda l: l.get('nombre_affaires')
    return {'ans': {l['annee_reference']: n(l) for l in V['total_annee']}, 'total': n(V['total_periode'][0]), 'periode': V['total_periode'][0]['periode_reference'],
            'peine': [[l['situation_peine'], n(l)] for l in V['situation_peine_periode']], 'types': [[l['libelle_afa'], l['annee_reference'], n(l)] for l in V['infractions_annee_libelle']],
            'peines': [[l['categorie_peine'], l['sous_categorie_peine'], l['modalite_peine'], l['annee_reference'], n(l)] for l in V['peines_annee_categorie_modalite']], 'auteurs': [[l['type_d_auteur'], l['annee_reference'], n(l)] for l in V['auteurs_annee_type']]}


def police(L):
    """{famille d'infraction: {année: nombre}}."""
    P = defaultdict(dict)
    for l in L:
        if l.get('famille_natinf') and l.get('annee') and l.get('nombre_infraction') is not None: P[l['famille_natinf']][l['annee']] = l['nombre_infraction']
    return dict(P)


def collecter(cache=None):
    r = Recolte()
    if not frais(cache, VERSION, JOURS):
        J, P = decisions(json.loads(telecharger(f'{B}{JUGES}/exports/json'))), police(json.loads(telecharger(f'{B}{POLICE}/exports/json')))
        if len(J['ans']) < 4 or len(P) < 5: raise ValueError(f"{len(J['ans'])} années jugées, {len(P)} familles d'infractions")
        cache = {'version': VERSION, 'le': date.today().isoformat(), 'J': J, 'P': P}
    r.annexes['cache'] = cache; r.notes.append(f"{cache['J']['total']} affaires jugées, {len(cache['P'])} familles d'infractions"); return r
