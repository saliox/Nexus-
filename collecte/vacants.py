"""Logements vides du parc privé, commune par commune. Un petit nombre est caché par la source (« s ») : il reste absent."""
import csv, io, json, re
from datetime import date

from commun import Recolte, frais, telecharger, texte

D = 'https://www.data.gouv.fr/api/1/datasets/61816c6e23197bb34835228e/'
SOURCE = {'titre': 'Logements vacants du parc privé (LOVAC)', 'editeur': 'Ministère chargé du Logement et Cerema', 'licence': 'Licence Ouverte 2.0', 'url': 'https://www.data.gouv.fr/datasets/61816c6e23197bb34835228e/', 'frequence': 'annuelle'}
VERSION, JOURS = 1, 30


def nb(x):
    x = re.sub(r'\s', '', x or ''); return int(float(x)) if re.fullmatch(r'\d+(\.\d+)?', x) else None


def lire(t):
    """{commune: [vides, vides depuis plus de deux ans, logements privés, vides à la première année]} et les deux années."""
    r = csv.DictReader(io.StringIO(t), delimiter=';'); A = sorted(int(m[1]) for c in r.fieldnames if (m := re.fullmatch(r'pp_vacant_(\d\d)', c))); a, z = A[0], A[-1]; C = {}
    code = next(c for c in r.fieldnames if c.startswith('CODGEO')); parc = max(c for c in r.fieldnames if c.startswith('ff_pp_total_'))
    for l in r:
        v = [nb(l[f'pp_vacant_{z}']), nb(l[f'pp_vacant_plus_2ans_{z}']), nb(l[parc]), nb(l[f'pp_vacant_{a}'])]
        if v[0] is not None and v[2]: C[l[code].zfill(5)] = v
    return C, [2000 + a, 2000 + z]


def collecter(cache=None):
    r = Recolte()
    if not frais(cache, VERSION, JOURS):
        u = next(x['url'] for x in json.loads(telecharger(D))['resources'] if 'commune' in (x['title'] + x['url']).lower() and x['url'].endswith('.csv')); C, A = lire(texte(telecharger(u, delai=120)))
        if len(C) < 15000: raise ValueError(f'{len(C)} communes')
        cache = {'version': VERSION, 'le': date.today().isoformat(), 'ans': A, 'C': C}
    r.annexes['cache'] = cache; r.notes.append(f"{len(cache['C'])} communes, années {cache['ans'][0]} à {cache['ans'][1]}"); return r
