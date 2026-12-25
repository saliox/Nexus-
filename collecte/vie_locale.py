"""Vie locale, commune par commune : habitants, niveau de vie, services présents (Insee) et prix des logements vendus (ventes enregistrées par les impôts)."""
import csv, io, json, zipfile
from collections import defaultdict

from commun import Recolte, frais, telecharger

CATALOGUE = 'https://api.insee.fr/melodi/catalog/all'
VENTES = 'https://www.data.gouv.fr/api/1/datasets/64998de5926530ebcecc7b15/'
SOURCE = {'titre': 'Populations, niveaux de vie, équipements et services', 'editeur': 'Insee', 'licence': 'Licence Ouverte 2.0', 'url': 'https://catalogue-donnees.insee.fr/', 'frequence': 'annuelle'}
VERSION, JOURS, MINI = 1, 45, 30000
# services montrés, avec les codes de la base permanente des équipements
SERVICES = [('Médecins généralistes', 'D265'), ('Dentistes', 'D277'), ('Infirmiers', 'D281'), ('Kinésithérapeutes', 'D279'), ('Pharmacies', 'D307'), ('Centres et maisons de santé', 'D108 D113'), ('Services d’urgences', 'D106'), ('Maternités', 'D107'),
            ('Crèches et micro-crèches', 'D502 D509'), ('Établissements pour personnes âgées', 'D401'), ('Bureaux, agences et relais de La Poste', 'A206 A207 A208'), ('Maisons France services', 'A128'), ('Gendarmeries et commissariats', 'A104 A140'), ('Banques', 'A203'),
            ('Boulangeries', 'B207'), ('Épiceries et supermarchés', 'B104 B105 B201 B202'), ('Stations-service', 'B316'), ('Gares', 'E107 E108 E109'), ('Bibliothèques', 'F307'), ('Cinémas', 'F303')]
RANG = {c: i for i, (_, L) in enumerate(SERVICES) for c in L.split()}
ANS = (('PSDC', '1968'), ('PSDC', '1999'), ('PMUN', '2015'), ('PMUN', None))  # None : dernière année publiée


def lignes(z):
    with z.open(next(n for n in z.namelist() if n.endswith('_data.csv'))) as f: yield from csv.DictReader(io.TextIOWrapper(f, 'utf-8'), delimiter=';')


def lieu(l):
    """'com:14258', 'dep:14' ou 'fr' : les autres découpages de l'Insee ne servent pas ici."""
    g, o = l['GEO'], l['GEO_OBJECT']; return f'com:{g}' if o == 'COM' else f'dep:{g.lower()}' if o == 'DEP' else 'fr' if o == 'FRANCE' else None


def nombre(v): return None if v in ('', None) else round(float(v), 1)


def services(L):
    S = defaultdict(lambda: [0] * len(SERVICES)); an = ''
    for l in L:
        if (i := RANG.get(l['FACILITY_TYPE'])) is not None and l['BPE_MEASURE'] == 'FACILITIES' and (g := lieu(l)): S[g][i] += int(float(l['OBS_VALUE'] or 0)); an = l['TIME_PERIOD']
    return S, an


def niveaux(L):
    N, an = defaultdict(lambda: [None, None]), ''
    for l in L:
        k = ('MED_SL', 'PR_MD60').index(l['FILOSOFI_MEASURE']) if l['FILOSOFI_MEASURE'] in ('MED_SL', 'PR_MD60') else None
        if k is not None and l['OBS_VALUE'] and (g := lieu(l)): N[g][k] = nombre(l['OBS_VALUE']); an = l['TIME_PERIOD']
    return N, an


def habitants(L):
    P = defaultdict(dict)
    for l in L:
        if l['OBS_VALUE'] and (g := lieu(l)): P[g][l['POPREF_MEASURE'], l['TIME_PERIOD']] = int(float(l['OBS_VALUE']))
    an = max(a for x in P.values() for m, a in x if m == 'PMUN')
    return {g: [x.get((m, a or an)) for m, a in ANS] for g, x in P.items()}, an


def prix(texte):
    """{lieu: [ventes d'appartements, prix médian du m², ventes de maisons, prix médian du m²]}"""
    P = {}
    for l in csv.DictReader(io.StringIO(texte)):
        g = {'commune': f"com:{l['code_geo']}", 'departement': f"dep:{l['code_geo'].lower()}", 'nation': 'fr'}.get(l['echelle_geo'])
        v = [int(float(l[k])) if l[k] else 0 for k in ('nb_ventes_whole_appartement', 'med_prix_m2_whole_appartement', 'nb_ventes_whole_maison', 'med_prix_m2_whole_maison')]
        if g and any(v): P[g] = v
    return P


def collecter(cache=None):
    r = Recolte()
    if not frais(cache, VERSION, JOURS):
        from datetime import date
        K = {d['identifier']: d for d in json.loads(telecharger(CATALOGUE, delai=90))}
        def jeu(k): return zipfile.ZipFile(io.BytesIO(telecharger(next(p['accessURL'] for p in K[k]['product'] if 'CSV_FR' in p['accessURL']), delai=240)))
        S, aS = services(lignes(jeu('DS_BPE'))); N, aN = niveaux(lignes(jeu('DS_FILOSOFI_CC'))); P, aP = habitants(lignes(jeu('DS_POPULATIONS_HISTORIQUES')))
        d = json.loads(telecharger(VENTES)); u = next(x for x in d['resources'] if 'whole_period' in x['url'])['url']; V = prix(telecharger(u, delai=240).decode('utf-8'))
        L = {g: [P.get(g, [None] * 4), *N.get(g, [None, None]), S.get(g, []), V.get(g, [])] for g in {*S, *N, *P, *V}}
        if sum(g.startswith('com:') for g in L) < MINI or 'fr' not in L: raise ValueError(f'Volume anormal : {len(L)}')
        cache = {'version': VERSION, 'le': date.today().isoformat(), 'services': [n for n, _ in SERVICES], 'ans': [aS, aN, ['1968', '1999', '2015', aP], d['last_update'][:10]], 'L': L}
    r.annexes['cache'] = cache; r.notes.append(f"Vie locale : {len(cache['L'])} territoires, services {cache['ans'][0]}, niveau de vie {cache['ans'][1]}, habitants {cache['ans'][2][-1]}")
    return r
