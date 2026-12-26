"""Prix des carburants, station par station, déclarés chaque jour par les stations-service. Ni enseigne ni gérant : la source ne les donne pas."""
import csv, io
from collections import defaultdict
from datetime import date, datetime, timedelta
from urllib.parse import quote

from commun import Recolte, propre, telecharger

B = 'https://data.economie.gouv.fr/api/explore/v2.1/catalog/datasets/prix-carburants-quotidien/exports/csv?delimiter=%3B&select='
CHAMPS = 'cp,adresse,ville,prix_nom,prix_valeur,prix_maj,com_arm_code'
SOURCE = {'titre': 'Prix des carburants, flux quotidien', 'editeur': 'Ministère de l’Économie', 'licence': 'Licence Ouverte 2.0', 'url': 'https://www.prix-carburants.gouv.fr/', 'frequence': 'quotidienne'}
NOMS = {'Gazole': 0, 'E10': 1, 'SP98': 2, 'E85': 3, 'GPLc': 4, 'SP95': 5}
FRAIS = 10  # jours : un prix plus ancien n'est plus montré
BORNES = (.4, 4)  # euros le litre : en dehors, c'est une faute de frappe


def lire(t, jour):
    """{code commune: [[adresse, [prix par carburant], date du plus récent]]}, la moins chère d'abord."""
    S = defaultdict(dict); limite = (date.fromisoformat(jour) - timedelta(days=FRAIS)).isoformat()
    for l in csv.DictReader(io.StringIO(t), delimiter=';'):
        n, c, maj = NOMS.get(l['prix_nom']), l['com_arm_code'], (l['prix_maj'] or '')[:10]
        if n is None or not c or maj < limite: continue
        v = float(l['prix_valeur'] or 0)
        if not BORNES[0] < v < BORNES[1]: continue
        s = S[c.zfill(5)].setdefault((propre(l['adresse'])[:70], l['cp']), [[None] * 6, ''])
        s[0][n], s[1] = v, max(s[1], maj)
    cle = lambda x: (min((v for v in x[1][:3] if v), default=9), x[0])
    return {c: sorted(([a, p, m] for (a, _), (p, m) in L.items()), key=cle) for c, L in sorted(S.items())}


def moyennes(C):
    T = defaultdict(lambda: [[0, 0] for _ in range(6)])
    for c, L in C.items():
        d = c[:3] if c.startswith(('97', '98')) else c[:2]
        for _, P, _ in L:
            for i, v in enumerate(P):
                if v:
                    for k in (d.lower(), 'fr') if not c.startswith(('97', '98')) else (d,): T[k][i][0] += v; T[k][i][1] += 1
    return {k: [round(s / n, 3) if n else None for s, n in v] for k, v in sorted(T.items())}


def collecter():
    r, j = Recolte(), date.today().isoformat()
    C = lire(telecharger(B + quote(CHAMPS), delai=200).decode('utf-8-sig'), j); n = sum(map(len, C.values()))
    if n < 6000: raise ValueError(f'{n} stations seulement')
    M = moyennes(C); r.annexes = {'C': C, 'M': M, 'n': n, 'le': j}
    r.notes.append(f"{n} stations avec un prix de moins de {FRAIS} jours, dans {len(C)} communes. Moyenne : gazole {M['fr'][0]} €, sans-plomb E10 {M['fr'][1]} €"); return r
