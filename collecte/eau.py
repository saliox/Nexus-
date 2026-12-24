"""Eau du robinet : résultats du contrôle sanitaire officiel, réseau par réseau, rattachés aux communes desservies."""
import csv, io, json, re, zipfile
from collections import Counter, defaultdict
from datetime import date

from commun import Recolte, frais, telecharger

API = 'https://www.data.gouv.fr/api/1/datasets/5cf8d9ed8b4c4110294c841d/'
SOURCE = {'titre': 'Contrôle sanitaire de l’eau distribuée, commune par commune', 'editeur': 'Ministère de la Santé', 'licence': 'Licence Ouverte 2.0', 'url': 'https://www.data.gouv.fr/datasets/5cf8d9ed8b4c4110294c841d', 'frequence': 'chaque mois'}
VERSION, JOURS, MINI = 1, 30, 30000


def depasse(valeur, limite):
    """Vrai si la valeur mesurée sort de la limite de qualité écrite par la source : « <=0,1 µg/L », « >=6,5 et <=9 unité pH »."""
    try: v = float(valeur.replace(',', '.'))
    except ValueError: return False
    return any((v > float(n.replace(',', '.'))) if s == '<=' else (v < float(n.replace(',', '.'))) for s, n in re.findall(r'(<=|>=)\s*([\d]+(?:[.,]\d+)?)', limite or ''))


def annee(z, res=True):
    """({commune: [prélèvements, non conformes aux bactéries, non conformes à la chimie, {paramètre: nombre}]}, dernière date)"""
    f = lambda m: io.TextIOWrapper(z.open(next(n for n in z.namelist() if m in n)), encoding='utf-8', errors='replace', newline='')
    P, R, der = defaultdict(lambda: [0, 0, 0]), {}, ''
    for l in csv.DictReader(f('_PLV_')):
        b, c, n = l['plvconformitebacterio'] == 'N', l['plvconformitechimique'] == 'N', l['cdreseau']; x = P[n]; x[0] += 1; x[1] += b; x[2] += c; der = max(der, l['dateprel'][:10])
        if b or c: R[l['referenceprel']] = n
    Q = defaultdict(Counter)
    if res:
        with f('_RESULT_') as g:
            T = next(csv.reader([g.readline()])); i = {c: T.index(c) for c in ('referenceprel', 'libminparametre', 'limitequal', 'valtraduite')}
            for l in g:
                p = l.split(',', 2)
                if len(p) < 3 or p[1].strip('"') not in R: continue
                x = next(csv.reader([l]))
                if len(x) == len(T) and x[i['limitequal']] and depasse(x[i['valtraduite']], x[i['limitequal']]): Q[R[x[i['referenceprel']]]][x[i['libminparametre']].strip()] += 1
    C = defaultdict(set)
    for l in csv.DictReader(f('_COM_UDI_')): C[l['inseecommune']].add(l['cdreseau'])
    out = {}
    for c, N in C.items():
        N = [n for n in N if n in P]
        if not N: continue
        q = sum((Q[n] for n in N), Counter()); out[c] = [*[sum(P[n][i] for n in N) for i in range(3)], q.most_common(5), len(N)]
    return out, der


def collecter(cache=None):
    r = Recolte()
    if not frais(cache, VERSION, JOURS):
        L = {m[1]: x['url'] for x in json.loads(telecharger(API))['resources'] if (m := re.fullmatch(r'dis-(\d{4})\.zip', x['title']))}; X = {}
        for a in sorted(L)[-2:]:
            A, der = annee(zipfile.ZipFile(io.BytesIO(telecharger(L[a], delai=500))))
            if len(A) < MINI: raise ValueError(f'{a} : {len(A)} communes')
            X[a] = {'jusque': der, 'A': A}
        cache = {'version': VERSION, 'le': date.today().isoformat(), 'X': X}
    r.annexes['cache'] = cache; r.notes.append(' ; '.join(f"{a} : {len(x['A'])} communes jusqu'au {x['jusque']}" for a, x in cache['X'].items())); return r
