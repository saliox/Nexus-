"""Présidentielles depuis 2002 et européennes récentes, commune par commune, à partir des résultats par bureau de vote. Scrutins passés : le fichier (2,4 Go) est lu au fil de l'eau, une seule fois."""
import time
from collections import defaultdict
from datetime import date
from urllib.request import Request, urlopen

from commun import UA, Recolte, propre, titre_nom

URL = 'https://data-pipeline-open.s3.sbg.io.cloud.ovh.net/elections/candidats_results.csv'
SOURCE = {'titre': 'Données des élections agrégées, par bureau de vote', 'editeur': 'Ministère de l’Intérieur et data.gouv.fr', 'licence': 'Licence Ouverte 2.0', 'url': 'https://www.data.gouv.fr/datasets/6481e741d4cf002ec0efec9d/', 'frequence': 'après chaque scrutin'}
VERSION, MINI = 1, 30000


def voulu(k): return ('_pres_' in k and k[:4] < '2022') or ('_euro_' in k and k[:4] >= '2009')


def lire(flux):
    """{scrutin: {commune: {candidat ou liste: voix}}}"""
    T, V, garde = flux.readline().decode('utf-8-sig').strip().split(';'), {}, {}; i = {k: T.index(k) for k in ('id_election', 'code_commune', 'voix', 'nom', 'prenom', 'libelle_abrege_liste', 'nom_tete_liste', 'nuance')}; ie, ic, iv, no, pr, la, te, nu = i.values()
    for l in flux:
        k = l[:l.find(b';')]
        if k not in garde: garde[k] = voulu(k.decode())
        if not garde[k]: continue
        c = l.decode('utf-8', 'replace').rstrip('\r\n').split(';'); s = k.decode(); n = f'{propre(c[pr]).title()} {titre_nom(propre(c[no]))}'.strip() if '_pres_' in s else propre(c[la] or c[te] or c[nu])
        try: v = int(float(c[iv] or 0))
        except ValueError: continue
        if n: V.setdefault(s, {}).setdefault(c[ic].zfill(5), defaultdict(int))[n] += v
    return V


def collecter(cache=None):
    r = Recolte()
    if not cache or cache.get('version') != VERSION:
        t = time.time()
        with urlopen(Request(URL, headers=UA), timeout=180) as f: V = lire(f)
        X = {}
        for s, C in sorted(V.items()):
            N = sorted({n for x in C.values() for n in x}, key=lambda n: -sum(x.get(n, 0) for x in C.values())); I = {n: i for i, n in enumerate(N)}; tot = sum(sum(x.values()) for x in C.values())
            if len(C) < MINI: r.notes.append(f'{s} écarté : {len(C)} communes'); continue
            X[s] = {'N': N, 'fr': [sum(x.get(n, 0) for x in C.values()) for n in N], 'C': {c: [sum(x.values()), *[[I[n], v] for n, v in sorted(x.items(), key=lambda y: -y[1])[:3]]] for c, x in C.items() if sum(x.values())}}
        if not any('_pres_' in s for s in X): raise ValueError(f'aucune présidentielle : {list(V)}')
        cache = {'version': VERSION, 'le': date.today().isoformat(), 'X': X}; r.notes.append(f'lu en {time.time() - t:.0f} s')
    r.annexes['cache'] = cache; r.notes.append('Scrutins : ' + ', '.join(f"{s} ({len(x['C'])})" for s, x in cache['X'].items())); return r
