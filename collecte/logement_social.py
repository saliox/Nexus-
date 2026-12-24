"""Logements sociaux par commune : inventaire de la loi SRU, taux atteint, taux demandé, communes carencées et prélèvement."""
import json, re
from datetime import date

from commun import Recolte, frais, propre, telecharger, texte

API = 'https://www.data.gouv.fr/api/1/datasets/6564969d3579e21795ebd378/'
SOURCE = {'titre': 'Communes et inventaire SRU', 'editeur': 'Ministère de la Transition écologique', 'licence': 'Licence Ouverte 2.0', 'url': 'https://www.data.gouv.fr/datasets/6564969d3579e21795ebd378', 'frequence': 'une fois par an'}
VERSION, JOURS, MINI = 1, 15, 1500


def nombre(s):
    s = re.sub(r'[^\d,.-]', '', s or '').replace(',', '.')
    try: return float(s)
    except ValueError: return None


def lire(t):
    """{code commune: [taux, taux demandé, logements, déficitaire, carencée, exemptée, prélèvement en euros]}. Une commune sans inventaire est écartée."""
    L = [l.rstrip('\r').split(';') for l in t.split('\n') if l.strip()]; T = [propre(c).lower() for c in L[0]]
    def col(m):
        i = next((i for i, c in enumerate(T) if re.search(m, c)), None)
        if i is None: raise ValueError(f'colonne absente : {m}')
        return i
    code, lls, taux, cible, defi, care, exem, pre = [col(m) for m in ('code_insee', 'nombre_lls', r'^taux_sru', 'taux_cible', 'deficitaire', 'carencee', 'exemptee', 'prelevement')]; A = {}
    for l in L[1:]:
        if len(l) <= pre or (v := nombre(l[taux]) if '%' in l[taux] else None) is None: continue
        A[l[code].strip().zfill(5)] = [round(v, 2), nombre(l[cible]), int(nombre(l[lls]) or 0), *[1 if l[i].strip() == '1' else 0 for i in (defi, care, exem)], round(nombre(l[pre]) or 0)]
    return A


def collecter(cache=None):
    r = Recolte()
    if not frais(cache, VERSION, JOURS):
        R = [(m[1], x['url']) for x in json.loads(telecharger(API))['resources'] if x['format'] == 'csv' and (m := re.search(r'donnees-sru\D*(\d{4})', x['title']))]
        an, u = max(R); A = lire(texte(telecharger(u)))
        if len(A) < MINI: raise ValueError(f'{len(A)} communes lues')
        cache = {'version': VERSION, 'le': date.today().isoformat(), 'an': an, 'A': A}
    r.annexes['cache'] = cache; r.notes.append(f"{len(cache['A'])} communes, édition {cache['an']}"); return r
