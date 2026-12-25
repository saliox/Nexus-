"""Application des lois : textes (décrets, arrêtés) que chaque loi attend, publiés ou non. Baromètre de l'Assemblée nationale."""
import csv, io
from collections import defaultdict

from commun import Recolte, propre, telecharger

B = 'https://barometre.assemblee-nationale.fr/barometre_application_%s_assemblee.csv'
SOURCE = {'titre': 'Baromètre de l’application des lois', 'editeur': 'Assemblée nationale (données Légifrance)', 'licence': 'Licence Ouverte 2.0', 'url': 'https://www.assemblee-nationale.fr/dyn/taux-application-lois/', 'frequence': 'quotidienne'}
ETATS = {'appliqué': 0, "en attente d'application": 1, 'sans objet': 2}


def tables(k): return list(csv.DictReader(io.StringIO(telecharger(B % k, delai=120).decode('utf-8-sig')), delimiter=';'))


def assembler(lois, mesures):
    """[[identifiant, date, titre, mesures attendues, mesures prises, délai médian en jours, président, commission, dossier, [[article, objet, observation]…]]]"""
    M = defaultdict(list)
    for m in mesures:
        if m['État'] not in ETATS: raise ValueError('État inconnu : ' + m['État'])
        M[m['Identifiant loi']].append(m)
    out = []
    for l in lois:
        L = [m for m in M[l['Identifiant Légifrance de la loi']] if ETATS[m['État']] < 2]
        if not L: continue
        D = sorted(int(m["Délai d'application (en jours)"]) for m in L if ETATS[m['État']] == 0 and m["Délai d'application (en jours)"].lstrip('-').isdigit())
        out.append([l['Identifiant Légifrance de la loi'], l['Date de publication de la loi'], propre(l['Titre de la loi']), len(L), sum(ETATS[m['État']] == 0 for m in L), D[len(D) // 2] if D else None, l['Présidence'], propre(l["Libellé de la commission de l'Assemblée saisie au fond"]),
                    l["Chemin Assemblée du dossier législatif"], [[propre(m['Articles'])[:90], propre(m['Objet'] or m['Base légale'])[:420], propre(m['Objectif initial de publication, observations'])[:160]] for m in L if ETATS[m['État']] == 1]])
    return sorted(out, key=lambda x: (x[1], x[0]), reverse=True)


def collecter():
    r = Recolte(); T = tables('lois'); L = assembler(T, tables('mesures'))
    if len(L) < 500: raise ValueError(f'Volume anormal : {len(L)}')
    r.annexes['lois'] = L; r.annexes['recentes'] = sorted(([l['Identifiant Légifrance de la loi'], l['Date de publication de la loi'], propre(l['Titre de la loi'])] for l in T), key=lambda x: x[1], reverse=True)[:60]
    r.notes.append(f"{len(L)} lois qui demandent des textes d'application ; {sum(len(x[9]) for x in L)} mesures en attente")
    return r
