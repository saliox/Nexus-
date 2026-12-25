"""Taux de la taxe foncière et de la taxe d'ordures ménagères, commune par commune, depuis 2021. Taux votés, sans calcul de montant : la valeur du logement n'est pas publique."""
import csv, io
from collections import defaultdict
from datetime import date

from commun import Recolte, frais, telecharger

J = 'https://data.economie.gouv.fr/api/explore/v2.1/catalog/datasets/fiscalite-locale-des-particuliers/'
SOURCE = {'titre': 'Fiscalité locale des particuliers', 'editeur': 'Direction générale des finances publiques', 'licence': 'Licence Ouverte 2.0', 'url': 'https://data.economie.gouv.fr/explore/dataset/fiscalite-locale-des-particuliers/', 'frequence': 'annuelle'}
VERSION, JOURS, MINI = 1, 30, 34000
CHAMPS = ['exercice', 'insee_com', 'mpoid', 'e12vote', 'e32vote', 'taux_global_tfb', 'taux_plein_teom', 'h12vote', 'thsurtaxrstau']


def f(v): return round(float(v), 2) if v not in ('', None) else None


def lire(t):
    """({commune: {année: [taux total, part de la commune, part de l'intercommunalité, ordures, résidences secondaires, surtaxe]}}, {année: {dep ou 'fr': taux moyen}})"""
    C, S = defaultdict(dict), defaultdict(lambda: [0., 0.])
    for l in csv.DictReader(io.StringIO(t), delimiter=';'):
        a, c, v = l['exercice'][:4], l['insee_com'].zfill(5), f(l['taux_global_tfb'])
        if v is None: continue
        C[c][a] = [v, f(l['e12vote']), f(l['e32vote']), f(l['taux_plein_teom']), f(l['h12vote']), f(l['thsurtaxrstau'])]; p = f(l['mpoid']) or 0
        for k in (c[:3] if c[:2] == '97' else c[:2], 'fr'): S[a, k.lower()][0] += v * p; S[a, k.lower()][1] += p
    M = defaultdict(dict)
    for (a, k), (s, p) in S.items():
        if p: M[a][k] = round(s / p, 2)
    return C, M


def collecter(cache=None):
    r = Recolte()
    if not frais(cache, VERSION, JOURS):
        C, M = lire(telecharger(f"{J}exports/csv?delimiter=%3B&select={','.join(CHAMPS)}", delai=240).decode('utf-8-sig')); an = max(M)
        if sum(an in x for x in C.values()) < MINI: raise ValueError(f'{an} : {sum(an in x for x in C.values())} communes')
        cache = {'version': VERSION, 'le': date.today().isoformat(), 'ans': sorted(M), 'M': M, 'C': C}
    r.annexes['cache'] = cache; r.notes.append(f"Taux de {cache['ans'][0]} à {cache['ans'][-1]} : {len(cache['C'])} communes, moyenne {cache['M'][cache['ans'][-1]]['fr']} %"); return r
