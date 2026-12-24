"""Votes par parti à l'Assemblée depuis 2012. Un parti n'est pas un groupe : la correspondance est écrite à la main ici, la même pour tous."""
import re
from collections import Counter

from commun import norm

# nom affiché, fiche, débuts des noms de ses groupes. Les groupes sans parti unique (LIOT, Libertés et Territoires, Agir ensemble) restent dans la page par groupe.
PARTIS = [
    ('modem', 'MoDem', ('an-rattachement-mouvement-democrate',), ('mouvement democrate', 'democrate', 'les democrates')),
    ('ecologistes', 'Les Écologistes', ('an-rattachement-les-ecologistes', 'an-rattachement-les-ecologistes-eelv', 'an-rattachement-europe-ecologie-les-verts'), ('ecologiste',)),
    ('horizons', 'Horizons', ('an-rattachement-horizons',), ('horizons',)),
    ('lfi', 'La France insoumise', ('an-rattachement-la-france-insoumise',), ('la france insoumise',)),
    ('lr', 'Les Républicains', ('an-rattachement-les-republicains',), ('les republicains', 'droite republicaine', 'union pour un mouvement populaire', 'rassemblement union pour un mouvement populaire')),
    ('pcf', 'Parti communiste', ('an-rattachement-parti-communiste-francais',), ('gauche democrate et republicaine',)),
    ('ps', 'Parti socialiste', ('an-rattachement-parti-socialiste',), ('socialiste', 'nouvelle gauche')),
    ('rn', 'Rassemblement national', ('an-rattachement-rassemblement-national',), ('rassemblement national',)),
    ('renaissance', 'Renaissance', ('cnccfp-renaissance', 'an-rattachement-la-republique-en-marche'), ('renaissance', 'la republique en marche', 'ensemble pour la republique')),
    ('udi', 'UDI', ('cnccfp-union-des-democrates-et-independants',), ('union des democrates et independants', 'les constructifs', 'udi')),
    ('udr', 'UDR', ('an-rattachement-udr-union-des-droites-pour-la-republique',), ('udr', 'union des droites pour la republique')),
]
# partis dont les députés siégeaient sans groupe : position majoritaire de ceux qui lui étaient rattachés ce jour-là, s'ils sont au moins cinq
SANS_GROUPE = {'rn': ('an-rattachement-rassemblement-national', 'an-rattachement-front-national')}
MINIMUM = 5


def majorite(C):
    """Position arrivée en tête, ou rien en cas d'égalité ou sans vote."""
    L = C.most_common(2); return L[0][0] if L and L[0][1] and (len(L) == 1 or L[0][1] > L[1][1]) else '.'


def rubans(F, R, V):
    """{législature: [[année, premier scrutin], …], {parti: une lettre par scrutin}, {parti: noms des groupes}, {parti: députés sans groupe comptés}}. « - » : motion de censure, jamais comptée."""
    out = {}
    for leg, X in sorted(V.items(), reverse=True):
        if not X.get('groupes'): continue
        S = X['scrutins']; ans, P, noms, seuls = [], {}, {}, {}
        for i, s in enumerate(S):
            if not ans or ans[-1][0] != s[1][:4]: ans.append([s[1][:4], i])
        exclus = {i for i, s in enumerate(S) if 'motion de censure' in s[2].lower()}; presents = Counter(g[0] for L in X['groupes'] for g in L if g[1] in ('p', 'c', 'a'))
        for cle, _, _, debuts in PARTIS:
            G = {g for g in presents if g in F and norm(F[g]['n']).removeprefix('groupe ').startswith(debuts)}
            if G:
                t = ''.join('-' if i in exclus else (max((g for g in L if g[0] in G and g[1] in ('p', 'c', 'a')), key=lambda g: g[2], default=('', '.'))[1]) for i, L in enumerate(X['groupes']))
                noms[cle] = [F[g]['n'] for g, _ in presents.most_common() if g in G]
            elif cle in SANS_GROUPE:
                D = {}
                for r in R:
                    if r[1] == 'rattachement' and r[2] in SANS_GROUPE[cle] and r[0] in X['votes']: D.setdefault(r[0], []).append((r[3] or '', r[4] or '9999'))
                if len(D) < MINIMUM: continue
                debut = min(a for L in D.values() for a, _ in L)  # avant la première déclaration de la législature, on prend la première connue
                pos = []
                for i, s in enumerate(S):
                    d = max(s[1], debut); C = Counter(X['votes'][e][i].lower() for e, L in D.items() if i < len(X['votes'][e]) and any(a <= d <= b for a, b in L)); pos.append('-' if i in exclus else majorite(Counter({k: C[k] for k in 'pca' if C[k]})))
                t = ''.join(pos); seuls[cle] = len(D)
            else: continue
            if sum(c in 'pca' for c in t) >= 50: P[cle] = t
        out[leg] = {'ans': ans, 'P': P, 'g': {k: v for k, v in noms.items() if k in P}, 's': {k: v for k, v in seuls.items() if k in P}}
    return out


def partis(F, R, V, ecrire):
    L = rubans(F, R, V)
    if not L: return
    vus = {k for x in L.values() for k in x['P']}
    ecrire('votes/partis.json', {'noms': [[k, n, next((f for f in ids if f in F), 0)] for k, n, ids, _ in PARTIS if k in vus], 'L': L})
    for k, _, ids, _ in PARTIS:
        for i in ids:
            if k in vus and i in F: F[i]['vpa'] = k
    print('votes par parti :', {leg: {k: sum(c in 'pca' for c in t) for k, t in x['P'].items()} for leg, x in L.items()})
