"""Terres agricoles et naturelles bétonnées depuis 2011, commune par commune."""
import csv, io, json, re
from datetime import date

from commun import Recolte, frais, telecharger, texte

D = 'https://www.data.gouv.fr/api/1/datasets/6a01b9280dd2d45907e5fc61/'
SOURCE = {'titre': 'Consommation d’espaces naturels, agricoles et forestiers', 'editeur': 'Cerema', 'licence': 'Licence Ouverte 2.0', 'url': 'https://www.data.gouv.fr/datasets/6a01b9280dd2d45907e5fc61/', 'frequence': 'annuelle'}
VERSION, JOURS = 1, 30


def lire(t):
    """{commune: [m² 2011-2021, m² depuis 2021, dont logement, dont activité, surface de la commune en m²]} et dernière année."""
    r = csv.DictReader(io.StringIO(t)); z = max(m[1] for c in r.fieldnames if (m := re.fullmatch(r'naf21art(\d\d)', c)) and m[1] > '22'); s = next(c for c in r.fieldnames if c.startswith('surfcom')); n = lambda l, k: round(float(l[k] or 0)); C = {}
    for l in r:
        v = [n(l, 'naf11art21'), n(l, f'naf21art{z}'), n(l, f'art21hab{z}'), n(l, f'art21act{z}'), n(l, s)]
        if v[4]: C[l['idcom'].zfill(5)] = v
    return C, 2000 + int(z)


def collecter(cache=None):
    r = Recolte()
    if not frais(cache, VERSION, JOURS):
        u = next(x['url'] for x in json.loads(telecharger(D))['resources'] if x['title'].lower() == 'conso_com.csv'); C, z = lire(texte(telecharger(u, delai=150)))
        if len(C) < 30000: raise ValueError(f'{len(C)} communes')
        cache = {'version': VERSION, 'le': date.today().isoformat(), 'fin': z, 'C': C}
    r.annexes['cache'] = cache; t = [sum(v[i] for v in cache['C'].values()) / 1e4 for i in (0, 1)]; r.notes.append(f"{len(cache['C'])} communes : {t[0]:.0f} hectares de 2011 à 2021, {t[1]:.0f} de 2021 à {cache['fin']}"); return r
