"""Somme des dix plus hautes rémunérations dans chaque opérateur de l'État et dans les ministères qui la publient. Aucun nom : la loi demande un total."""
import csv, io, re
from datetime import date

from commun import Recolte, frais, propre, telecharger

O = 'https://data.economie.gouv.fr/api/explore/v2.1/catalog/datasets/plf-2027-pap-operateurs-les-10-plus-hautes-remunerations/exports/csv?use_labels=true'
SOURCE = {'titre': 'Les dix plus hautes rémunérations des opérateurs de l’État', 'editeur': 'Ministère chargé du Budget', 'licence': 'Licence Ouverte 2.0', 'url': 'https://www.data.gouv.fr/datasets/6aff8f9f691a726ea34282ce/', 'frequence': 'annuelle'}
VERSION, JOURS = 1, 30
M = {'Ministère de l’Économie': 'https://data.economie.gouv.fr/api/explore/v2.1/catalog/datasets/mef-somme-des-10-plus-hautes-remunerations/exports/csv?use_labels=true', 'Ministère de l’Éducation nationale': 'https://data.education.gouv.fr/api/explore/v2.1/catalog/datasets/fr-en-dix-plus-hautes-remunerations/exports/csv?use_labels=true', 'Ministère de la Culture': 'https://data.culture.gouv.fr/api/explore/v2.1/catalog/datasets/somme-des-dix-plus-hautes-remunerations-directement-versees-par-le-ministere-de-/exports/csv?use_labels=true'}


def nb(x):
    x = re.sub(r'[\s\u202f\xa0]', '', x or '').replace(',', '.'); return float(x) if re.fullmatch(r'\d+(\.\d+)?', x) else None


def operateurs(t):
    """[[nom, ministère, {année: euros}]]. Une valeur nulle veut dire « non transmise » : elle est écartée."""
    r = csv.DictReader(io.StringIO(t), delimiter=';'); A = {m[1]: c for c in r.fieldnames if (m := re.match(r'Montant\s+(20\d\d)', c))}; nom, mi = next(c for c in r.fieldnames if c.startswith('Opérateur')), next(c for c in r.fieldnames if c == 'Ministère'); L = []
    for l in r:
        v = {a: round(x * 1000) for a, c in sorted(A.items()) if (x := nb(l[c])) and x > 50}
        if v: L.append([propre(l[nom]), propre(l[mi]), v])
    return L


def ministere(t):
    r = csv.DictReader(io.StringIO(t), delimiter=';'); f = lambda *k: next(c for c in r.fieldnames if any(re.search(x, c, re.I) for x in k)); a, s, e, h = f(r'^ann[ée]e'), f(r'somme'), f(r'femmes'), f(r'hommes')
    return {l[a][:4]: [round(nb(l[s])), int(nb(l[e]) or 0), int(nb(l[h]) or 0)] for l in r if nb(l[s])}


def collecter(cache=None):
    r = Recolte()
    if not frais(cache, VERSION, JOURS):
        L = operateurs(telecharger(O).decode('utf-8-sig')); X = {}
        if len(L) < 200: raise ValueError(f'{len(L)} opérateurs')
        for n, u in M.items():
            try: X[n] = dict(sorted(ministere(telecharger(u, essais=2).decode('utf-8-sig')).items()))
            except (OSError, ValueError, StopIteration) as e: r.notes.append(f'{n} : {type(e).__name__}')
        cache = {'version': VERSION, 'le': date.today().isoformat(), 'L': L, 'M': X}
    r.annexes['cache'] = cache; r.notes.insert(0, f"{len(cache['L'])} opérateurs et {len(cache['M'])} ministères"); return r
