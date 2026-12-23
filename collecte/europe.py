"""Eurodéputés élus en France depuis 1979 et groupe actuel."""
import json
from concurrent.futures import ThreadPoolExecutor

from commun import Recolte, propre, telecharger, titre_nom

B = 'https://data.europarl.europa.eu/api/v2/'
Q = 'country-of-representation=FR&format=application%2Fld%2Bjson&offset=0&limit='
SOURCE = {'titre': 'Députés au Parlement européen', 'editeur': 'Parlement européen', 'licence': 'Réutilisation autorisée avec mention de la source', 'url': 'https://data.europarl.europa.eu/', 'frequence': 'quotidienne'}
GROUPES = {'PPE': 'Groupe du Parti populaire européen', 'S&D': 'Alliance progressiste des socialistes et démocrates', 'PfE': 'Patriotes pour l’Europe', 'ECR': 'Conservateurs et réformistes européens',
           'Renew': 'Renew Europe', 'Verts/ALE': 'Verts / Alliance libre européenne', 'The Left': 'La Gauche au Parlement européen', 'ESN': 'L’Europe des nations souveraines', 'NI': 'Non-inscrits au Parlement européen'}


def detail(i, cache):
    if i not in cache:
        d = json.loads(telecharger(f'{B}meps/{i}?format=application%2Fld%2Bjson', accept='application/ld+json'))['data'][0]
        siege = [m['memberDuring'] for m in d.get('hasMembership', []) if m.get('membershipClassification', '').endswith('EU_INSTITUTION')]
        cache[i] = {'naiss': d.get('bday'), 'deces': d.get('deathDate'), 'mandats': sorted([p.get('startDate'), p.get('endDate')] for p in siege if p.get('startDate'))}
    return cache[i]


def collecter(cache=None):
    r, cache = Recolte(), cache if cache is not None else {}
    tous = json.loads(telecharger(B + 'meps?' + Q + '2000', accept='application/ld+json'))['data']
    actuels = {m['identifier']: m for m in json.loads(telecharger(B + 'meps/show-current?' + Q + '200', accept='application/ld+json'))['data']}
    if len(tous) < 500:
        raise ValueError(f'Volume anormal : {len(tous)} eurodéputés')
    # L'interface limite à 500 requêtes par 5 minutes : 420 nouvelles fiches par passage, les élus actuels d'abord.
    neufs = [m['identifier'] for m in sorted(tous, key=lambda m: m['identifier'] not in actuels) if m['identifier'] not in cache]
    permis = set(neufs[:420])
    def un(m):
        try:
            return detail(m['identifier'], cache) if m['identifier'] in cache or m['identifier'] in permis else {}
        except Exception as e:
            r.notes.append(f"Détail manquant pour {m['label']} : {type(e).__name__}")
            return {}
    if len(neufs) > 420: r.notes.append(f'{len(neufs) - 420} anciens eurodéputés seront détaillés aux prochains passages.')
    with ThreadPoolExecutor(6) as p:
        details = list(p.map(un, tous))
    for m, d in zip(tous, details):
        i, a = m['identifier'], actuels.get(m['identifier'])
        nom, prenom = titre_nom(m['familyName']), titre_nom(m['givenName'])
        M = [['Membre du Parlement européen', 'France', x, y, None, None] for x, y in d.get('mandats', [])] or [['Membre du Parlement européen', 'France', None, None, None, None]]
        r.fiche(f'pe-{i}', 'personne', f'{prenom} {nom}', nom=[nom, prenom], naiss=d.get('naiss'), deces=d.get('deces'), mandats=M, ue=bool(a),
                liens=[['Fiche Parlement européen', f'https://www.europarl.europa.eu/meps/fr/{i}']])
        if a and (g := propre(a.get('api:political-group'))):
            r.fiche(f'pe-groupe-{g}', 'institution', GROUPES.get(g, g), s='Groupe politique au Parlement européen', al=[g])
            r.relation(f'pe-{i}', 'groupe', f'pe-groupe-{g}', None, None, 'Situation actuelle')
    r.annexes['cache'] = cache
    return r
