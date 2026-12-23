"""Temps de parole politique par antenne et par formation, d'après les relevés de l'Arcom consolidés par Tant de parole. Aucune moyenne, aucun jugement : des durées mesurées."""
import csv, io, re
from collections import defaultdict

from commun import Recolte, propre, telecharger, texte

B = 'https://tantdeparole.fr/api/v1/donnees/fichiers/tantdeparole-'
SOURCE = {'titre': 'Temps de parole des formations politiques, relevés de l’Arcom', 'editeur': 'Arcom, consolidé par Tant de parole', 'licence': 'Licence Ouverte 2.0', 'url': 'https://www.data.gouv.fr/datasets/6afdd1148cebd074e37794c6', 'frequence': 'mensuelle'}
FICHIERS = ('partis-par-antenne-et-mois.csv', 'avant-2025-partis-par-antenne-et-mois.csv')


def agreger(textes):
    A, T, mois = {}, defaultdict(lambda: defaultdict(lambda: defaultdict(int))), set()
    for t in textes:
        L = csv.DictReader(io.StringIO(t), delimiter=';')
        if manque := {'mois', 'intitule_arcom', 'nature', 'compte_dans_le_total', 'id_antenne', 'antenne', 'type_antenne', 'total_secondes'} - set(L.fieldnames or []): raise ValueError(f'Colonnes disparues : {sorted(manque)}')
        for l in L:
            s = int(float(l['total_secondes'] or 0))
            if not s or propre(l['compte_dans_le_total']).lower() != 'oui': continue
            A[l['id_antenne']] = [propre(l['antenne']), propre(l['type_antenne'])]; mois.add(l['mois'])
            T[l['id_antenne']][l['mois'][:4]][re.sub(r'^dont (Président de la République).*', r'\1 (débat politique national)', propre(l['intitule_arcom']))] += s
    return {'antennes': {k: [*v, {an: sorted(([n, s] for n, s in f.items()), key=lambda x: (-x[1], x[0])) for an, f in sorted(T[k].items())}] for k, v in sorted(A.items())}, 'mois': [min(mois), max(mois)] if mois else None}


def collecter():
    r = Recolte(); D = agreger(texte(telecharger(B + f)) for f in FICHIERS)
    if len(D['antennes']) < 15: raise ValueError(f"Volume anormal : {len(D['antennes'])} antennes")
    r.annexes['parole'] = D
    r.notes.append(f"{len(D['antennes'])} antennes, de {D['mois'][0]} à {D['mois'][1]}, hors campagnes électorales. Le jeu est consolidé par un tiers : l’Arcom ne garantit pas cette mise en forme.")
    return r
