"""Présidentielles depuis 2002 et européennes récentes, commune par commune, à partir des résultats par bureau de vote. Scrutins passés : le fichier (2,4 Go) est lu au fil de l'eau, une seule fois."""
import re, time
from collections import defaultdict
from datetime import date
from urllib.request import Request, urlopen

from commun import UA, Recolte, propre, titre_nom

URL = 'https://data-pipeline-open.s3.sbg.io.cloud.ovh.net/elections/candidats_results.csv'
SOURCE = {'titre': 'Données des élections agrégées, par bureau de vote', 'editeur': 'Ministère de l’Intérieur et data.gouv.fr', 'licence': 'Licence Ouverte 2.0', 'url': 'https://www.data.gouv.fr/datasets/6481e741d4cf002ec0efec9d/', 'frequence': 'après chaque scrutin'}
VERSION, MINI = 2, 30000


ACCENTS = {'Francois': 'François', 'Melenchon': 'Mélenchon', 'Segolene': 'Ségolène', 'Megret': 'Mégret', 'Chevenement': 'Chevènement', 'Besancenot': 'Besancenot', 'Helene': 'Hélène', 'Gerard': 'Gérard', 'Bove': 'Bové', 'Noel': 'Noël', 'Mamere': 'Mamère', 'Frederic': 'Frédéric', 'Philippe': 'Philippe', 'Francois-Xavier': 'François-Xavier'}
# nom court des principales listes européennes, telles qu'elles étaient présentées aux électeurs
LISTES = {'2019': {'PRENEZ LE POUVOIR': 'Rassemblement national', 'RENAISSANCE': 'Renaissance (LREM, MoDem)', 'EUROPE ÉCOLOGIE': 'Europe Écologie Les Verts', 'UNION DROITE-CENTRE': 'Les Républicains', 'LA FRANCE INSOUMISE': 'La France insoumise', 'ENVIE D\'EUROPE': 'Parti socialiste, Place publique'},
          '2024': {'La FRANCE REVIENT': 'Rassemblement national', "BESOIN D'EUROPE": 'Renaissance (Besoin d’Europe)', 'REVEIL EUR': 'Parti socialiste, Place publique', 'LFI - UP': 'La France insoumise', "LA DROITE POUR FAIRE ENTENDRE LA VOIX DE LA FRANCE EN EUROPE": 'Les Républicains', 'EUROPE ÉCOLOGIE': 'Les Écologistes', 'LA FRANCE FIERE': 'Reconquête'}}


def liste(an, x):
    """Parti qui a conduit la liste : intitulé exact, sinon même début (l'intitulé est parfois suivi des noms des têtes de liste)."""
    L = LISTES.get(an, {}); return L.get(x) or next((v for k, v in L.items() if len(k) > 12 and x.upper().startswith(k.upper())), x)
def voulu(k): return ('_pres_' in k and k[:4] < '2022') or k in ('2019_euro_t1', '2024_euro_t1')
def nom(prenom, n): return re.sub(r'\b(le|la|de) (?=[A-ZÉ])', lambda m: m[1].capitalize() + ' ' if m[1] != 'de' else 'de ', ' '.join(ACCENTS.get(x, x) for x in f'{propre(prenom).title()} {titre_nom(propre(n))}'.split()))


def lire(flux):
    """{scrutin: {commune: {candidat ou liste: voix}}}"""
    T, V, garde = flux.readline().decode('utf-8-sig').strip().split(';'), {}, {}; i = {k: T.index(k) for k in ('id_election', 'code_commune', 'voix', 'nom', 'prenom', 'libelle_abrege_liste', 'nom_tete_liste', 'nuance')}; ie, ic, iv, no, pr, la, te, nu = i.values()
    for l in flux:
        k = l[:l.find(b';')]
        if k not in garde: garde[k] = voulu(k.decode())
        if not garde[k]: continue
        c = l.decode('utf-8', 'replace').rstrip('\r\n').split(';'); s = k.decode(); n = nom(c[pr], c[no]) if '_pres_' in s else liste(s[:4], propre(c[la] or c[te] or c[nu]))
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
