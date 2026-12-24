"""Délinquance enregistrée par la police et la gendarmerie, commune par commune et par département. Un nombre que la source cache reste caché."""
import csv, gzip, io, json, re
from collections import defaultdict
from datetime import date

from commun import Recolte, frais, telecharger

API = 'https://www.data.gouv.fr/api/1/datasets/621df2954fa5a3b5a023e23c/'
SOURCE = {'titre': 'Délinquance enregistrée par la police et la gendarmerie', 'editeur': 'Service statistique ministériel de la sécurité intérieure', 'licence': 'Licence Ouverte 2.0', 'url': 'https://www.data.gouv.fr/datasets/621df2954fa5a3b5a023e23c', 'frequence': 'deux fois par an'}
VERSION, JOURS, MINI = 1, 20, 30000


def nombre(s):
    try: return float(s.replace(',', '.'))
    except (ValueError, AttributeError): return None


def communes(flux):
    """({code: {rang de l'indicateur: [[année, nombre], …]}}, indicateurs, années). « ndiff » : la source ne publie pas le nombre, on ne l'estime pas."""
    R = csv.reader(flux, delimiter=';'); T = [c.strip('\ufeff" ') for c in next(R)]; code = next(i for i, c in enumerate(T) if c.startswith('CODGEO')); an, ind, nb, dif = (T.index(c) for c in ('annee', 'indicateur', 'nombre', 'est_diffuse')); I, A, ans = {}, defaultdict(dict), set()
    for l in R:
        a = l[an][-4:]; ans.add(a)
        if l[dif] != 'diff' or (v := nombre(l[nb])) is None: continue
        A[l[code]].setdefault(I.setdefault(l[ind], len(I)), []).append([int(a), int(v)])
    return A, list(I), sorted(ans)


def departements(t):
    """{département: {indicateur: {année: [nombre, taux pour mille]}}}"""
    R = csv.DictReader(io.StringIO(t.lstrip('\ufeff')), delimiter=';'); D = defaultdict(lambda: defaultdict(dict))
    for l in R:
        if (v := nombre(l['nombre'])) is not None: D[l['Code_departement']][l['indicateur']][l['annee'][-4:]] = [int(v), round(nombre(l['taux_pour_mille']) or 0, 3), int(nombre(l['insee_pop']) or 0)]
    return {d: dict(x) for d, x in D.items()}


def collecter(cache=None):
    r = Recolte()
    if not frais(cache, VERSION, JOURS):
        fichiers = json.loads(telecharger(API))['resources']; u = lambda m: next(x['url'] for x in fichiers if re.search(m, x['url']))
        A, I, ans = communes(io.TextIOWrapper(gzip.GzipFile(fileobj=io.BytesIO(telecharger(u(r'/donnee-(?!dep|reg)[^/]*\.csv\.gz$'), delai=400))), encoding='utf-8')); der = ans[-3:]
        if len(A) < MINI or len(I) < 10: raise ValueError(f'{len(A)} communes, {len(I)} indicateurs')
        X = {c: L for c, x in A.items() if (L := [[i, *[dict(v).get(int(a)) for a in der]] for i, v in sorted(x.items()) if dict(v).get(int(der[-1])) is not None])}
        D = departements(telecharger(u(r'/donnee-dep[^/]*\.csv$')).decode('utf-8-sig')); cache = {'version': VERSION, 'le': date.today().isoformat(), 'ans': der, 'I': I, 'A': X, 'D': D}
    r.annexes['cache'] = cache; r.notes.append(f"{len(cache['A'])} communes, {len(cache['I'])} indicateurs, {cache['ans'][0]}-{cache['ans'][-1]}"); return r
