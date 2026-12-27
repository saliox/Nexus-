"""Taux de pauvreté des communes avant 2022 (Insee). La méthode a changé ensuite : ces années se comparent entre elles, pas avec les chiffres de 2023."""
import csv, io, re, zipfile
from datetime import date

import xls
from commun import Recolte, frais, telecharger

BASE = 'https://www.insee.fr/fr/statistiques/'
SOURCE = {'titre': 'Revenus et pauvreté des ménages, 2014 à 2021 (Filosofi)', 'editeur': 'Insee', 'licence': 'Licence Ouverte 2.0', 'url': BASE + '7756855?sommaire=7756859', 'frequence': 'série close : la méthode a changé en 2023'}
VERSION, JOURS, MINI = 1, 200, 3000
# une archive par année ; pour 2021, les communes et les territoires plus grands sont dans deux archives
ANNEES = {'2014': ['3126432/filo-revenu-pauvrete-menage-2014.zip'], '2017': ['4507225/base-filosofi-2017_CSV.zip'], '2021': ['7756855/indic-struct-distrib-revenu-2021-COMMUNES_csv.zip', '7756855/indic-struct-distrib-revenu-2021-SUPRA_csv.zip']}
NIVEAU = re.compile(r'^(?:cc_filosofi_\d{4}|FILO\d{4}_DISP_PAUVRES)_(COM|DEP|METRO|METROPOLE)\.csv$', re.I)


def nombre(v):
    if isinstance(v, float): return round(v, 1)
    try: return round(float(str(v).replace(',', '.')), 1)
    except ValueError: return None  # « s » : secret statistique ; « NA » ou vide : non publié


def tableaux(z, an):
    """(niveau, lignes) pour chaque tableau utile de l'archive, qu'elle contienne des CSV ou un classeur."""
    for n in z.namelist():
        court = n.rsplit('/', 1)[-1]
        if m := NIVEAU.match(court):
            with z.open(n) as f: yield m[1].upper(), csv.reader(io.TextIOWrapper(f, 'utf-8-sig', 'replace'), delimiter=';')
        elif court.lower().endswith('.xls'):
            for nom, L in xls.feuilles(z.read(n), lambda x: re.fullmatch(r'COM|DEP|METRO\w*|FR\w*', x, re.I)).items(): yield nom.upper(), ([L[r].get(k, '') for k in range(max(L[r]) + 1)] for r in sorted(L))


def taux(lignes, an):
    """{code: taux de pauvreté} ; les titres au-dessus de l'en-tête sont sautés."""
    T, c = {}, None
    for l in lignes:
        if c is None:
            H = [str(x).strip().upper() for x in l]
            if 'CODGEO' in H and f'TP60{an[2:]}' in H: c = H.index('CODGEO'), H.index(f'TP60{an[2:]}')
            continue
        if len(l) > max(c) and (v := nombre(l[c[1]])) is not None: T[str(l[c[0]]).strip()] = v
    return T


def annee(an, archives):
    X = {}
    for b in archives:
        for niveau, L in tableaux(zipfile.ZipFile(io.BytesIO(b)), an):
            T = taux(L, an)
            if niveau.startswith(('METRO', 'FR')): X |= {'fr': v for v in T.values()}
            else: X |= {'com:' + k.upper() if niveau == 'COM' else 'dep:' + k.lower(): v for k, v in T.items()}
    return X


def collecter(cache=None):
    r = Recolte()
    if not frais(cache, VERSION, JOURS):
        A = {an: annee(an, [telecharger(BASE + 'fichier/' + u, delai=240) for u in U]) for an, U in ANNEES.items()}
        for an, X in A.items():
            n = sum(bool(re.fullmatch(r'com:\d[\dAB]\d{3}', k)) for k in X)
            if n < MINI or not 10 < X.get('fr', 0) < 20: raise ValueError(f'pauvreté {an} : {n} communes, France {X.get("fr")}')
        L = {}
        for i, an in enumerate(A):
            for k, v in A[an].items(): L.setdefault(k, [None] * len(A))[i] = v
        cache = {'version': VERSION, 'le': date.today().isoformat(), 'ans': list(A), 'L': {k: v for k, v in L.items() if sum(x is not None for x in v) > 1}}
    r.annexes['cache'] = cache; r.notes.append(f"Pauvreté avant 2022 : {sum(k.startswith('com:') for k in cache['L'])} communes, années {', '.join(cache['ans'])}"); return r
