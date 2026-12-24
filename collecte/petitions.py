"""Pétitions déposées à l'Assemblée nationale : signatures et suite donnée. Ni le nom du déposant ni son texte ne sont repris."""
import csv, io, re
from collections import Counter

from commun import Recolte, propre, telecharger, texte

URL = 'https://data-pipeline-open.s3.sbg.io.cloud.ovh.net/an_petitions/petitions.csv'
SOURCE = {'titre': 'Pétitions de l’Assemblée nationale', 'editeur': 'Assemblée nationale, relevé par data.gouv.fr', 'licence': 'Licence Ouverte', 'url': 'https://www.data.gouv.fr/datasets/petitions-de-lassemblee-nationale', 'frequence': 'hebdomadaire'}
SEUIL = 5000


def lire(t):
    csv.field_size_limit(10_000_000); L = list(csv.DictReader(io.StringIO(t), delimiter=';' if t[:300].count(';') > t[:300].count(',') else ','))
    if manque := {'titre', 'date_publication', 'nb_votes', 'statut', 'commission', 'decision_commission', 'url'} - set(L[0] if L else {}): raise ValueError(f'Colonnes disparues : {sorted(manque)}')
    P = [[propre(x['titre']), x['date_publication'][:10], int(float(x['nb_votes'] or 0)), x['statut'].strip(), re.sub(r'^Commission (?:des |de la |de l’|de l\'|du )?', '', propre(x['commission']) or ''), propre(re.sub(r'<[^>]+>', ' ', x['decision_commission'] or '')) or None, x['url'].strip()] for x in L if x['url'].startswith('https://petitions.assemblee-nationale.fr/')]
    P.sort(key=lambda p: (-p[2], p[6]))
    return {'n': len(P), 'signatures': sum(p[2] for p in P), 'statuts': Counter(p[3] for p in P).most_common(), 'paliers': [[k, sum(p[2] >= k for p in P)] for k in (100000, 500000)], 'L': [p for p in P if p[2] >= SEUIL]}


def collecter():
    r = Recolte(); X = r.annexes['petitions'] = lire(texte(telecharger(URL)))
    if X['n'] < 4000: raise ValueError(f"Volume anormal : {X['n']} pétitions")
    r.notes.append(f"{X['n']} pétitions lues, {len(X['L'])} avec au moins {SEUIL} signatures")
    return r
