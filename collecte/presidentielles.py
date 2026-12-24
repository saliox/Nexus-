"""Élections présidentielles au suffrage universel depuis 1965, par département. Scrutins passés : lus une fois, puis gardés."""
import csv, io, json, re, zipfile
from collections import defaultdict

from commun import Recolte, norm, propre, telecharger, texte, titre_nom

SOURCE = {'titre': 'Résultats des élections présidentielles depuis 1965', 'editeur': 'Sciences Po (Centre de données socio-politiques) et ministère de l’Intérieur', 'licence': 'ODbL et Licence Ouverte', 'url': 'https://www.data.gouv.fr/datasets/elections-presidentielles-1965-2012-1', 'frequence': 'à chaque élection'}
VERSION = 2
# fautes de saisie du fichier de Sciences Po : un chiffre en trop (la somme retombe alors sur les suffrages exprimés), et une ligne tronquée qu'on ne peut pas réparer
CORRIGES, ECARTES = {('1969', '1', '27', '1'): ('223111', '22311')}, {('1969', '1', '27', '3')}
SCPO = 'https://www.data.gouv.fr/api/1/datasets/elections-presidentielles-1965-2012-1/'
MI = {('2017', 1): ('5901a718c751df3f49b29ff8', r'\.txt$'), ('2017', 2): ('5914141088ee386741d8d6f1', r'\.txt$'), ('2022', 1): ('62581fdf02e05e365ea227a1', r'niveau-dpt-t1.*\.txt$'), ('2022', 2): ('626a86215fb310e32b48b137', r'niveau-dpt-t2.*\.txt$')}
OM = {'ZA': '971', 'ZB': '972', 'ZC': '973', 'ZD': '974', 'ZM': '976', 'ZS': '975', 'ZN': '988', 'ZP': '987', 'ZW': '986', 'ZX': '977', 'ZZ': 'ZZ'}
ent = lambda s: int(re.sub(r'\D', '', s or '') or 0)


def code(c):
    c = c.strip().upper(); return OM.get(c, c.zfill(2) if c.isdigit() and len(c) < 3 else c)


def scpo(t, an='', tour=''):
    """[noms, {département: [inscrits, votants, exprimés, voix…]}]"""
    L = list(csv.reader(io.StringIO(t))); T = [propre(x) for x in L[0]]; k = T.index('Blancs et nuls') + 1 if 'Blancs et nuls' in T else T.index('Exprimés') + 1; i = [T.index(c) for c in ('Inscrits', 'Votants', 'Exprimés')]
    D = defaultdict(lambda: [0] * (3 + len(T) - k)); noms = {}
    for l in L[1:]:
        if len(l) < len(T) or not l[0].strip(): continue
        c = code(l[0]); noms[c] = titre_nom(propre(l[1])); cle = (an, tour, c, l[2].strip())
        if cle in ECARTES: continue
        if cle in CORRIGES: l = [CORRIGES[cle][1] if x == CORRIGES[cle][0] else x for x in l]
        v, e = sum(ent(x) for x in l[k:len(T)]), ent(l[i[2]])
        if abs(v - e) > max(100, .02 * e): raise ValueError(f'Présidentielle {cle} : {v} voix pour {e} suffrages exprimés')
        for j, a in enumerate(i + list(range(k, len(T)))): D[c][j] += ent(l[a])
    return [[re.sub(r' \(.*', '', x) for x in T[k:]], dict(D), noms]


def interieur(t):
    """Fichiers du ministère : un bloc de colonnes par candidat, répété sans être nommé."""
    L = [l for l in csv.reader(io.StringIO(t), delimiter=';') if any(l)]; T = [propre(x) for x in L[0]]; ix = lambda c: T.index(c); d = next(k for k, c in enumerate(T) if norm(c) == 'code du departement'); i = [ix(c) for c in ('Inscrits', 'Votants', 'Exprimés')]
    b = next(k for k, c in enumerate(T) if c.startswith('N°Pan') or c == 'Sexe'); bloc = T[b:]; pas = next((j for j, c in enumerate(bloc) if j and c == bloc[0]), len(bloc)); no, pr, vo = (bloc.index(c) for c in ('Nom', 'Prénom', 'Voix')); C, D, noms = [], defaultdict(dict), {}
    for l in L[1:]:
        c = code(l[d]); noms[c] = propre(l[d + 1]); t3 = D[c].setdefault('t', [0, 0, 0])
        for j, a in enumerate(i): t3[j] += ent(l[a])
        for j in range(b, len(l) - vo, pas):
            n = f'{propre(l[j + pr])} {titre_nom(propre(l[j + no]))}'
            if not l[j + no].strip(): continue
            if n not in C: C.append(n)
            D[c][n] = D[c].get(n, 0) + ent(l[j + vo])
    return [C, {c: x['t'] + [x.get(n, 0) for n in C] for c, x in D.items()}, noms]


def collecter(cache=None):
    r = Recolte()
    if not cache or cache.get('version') != VERSION:
        X = {}
        for f in json.loads(texte(telecharger(SCPO)))['resources']:
            if m := re.search(r'presi(\d{4})t(\d)_circ\.csv$', f['url']): X.setdefault(m[1], {})[m[2]] = scpo(texte(telecharger(f['url'])), m[1], m[2])
        for (an, tour), (id, motif) in MI.items():
            u = next(f['url'] for f in json.loads(texte(telecharger(f'https://www.data.gouv.fr/api/1/datasets/{id}/')))['resources'] if re.search(motif, f['url'])); X.setdefault(an, {})[str(tour)] = interieur(texte(telecharger(u)))
        if sorted(X) != ['1965', '1969', '1974', '1981', '1988', '1995', '2002', '2007', '2012', '2017', '2022'] or any(len(t) != 2 for t in X.values()): raise ValueError(f'Élections manquantes : { {k: len(v) for k, v in X.items()} }')
        cache = {'version': VERSION, 'X': X}
    r.annexes['cache'] = cache; r.notes.append(f"{len(cache['X'])} élections, de {min(cache['X'])} à {max(cache['X'])}"); return r
