"""Rattache aux fiches : argent du budget européen, émissions déclarées, opérateurs de l'État, rapports des juridictions financières, budgets des communes, accord entre groupes de l'Assemblée."""
import re
from collections import Counter, defaultdict

from commun import norm
from relier import annexe

PROG = lambda p: re.sub(r'\s*\(\s*NDICI.*$', '', re.sub(r'^[\dO]+(?:\.\w+)*\s*-\s*', '', p)).strip() or 'Not indicated'


def lire_nom(F, id, nom, nommer):
    n = F[id]['n'] if id in F else nom
    return nommer(n) if n.isupper() or id not in F else n


def argent_ue(F, rec, nommer, ecrire):
    A = annexe(rec, 'argent_ue').get('A') or {}
    if not A: return
    S, P = defaultdict(lambda: ['', '', {}, []]), defaultdict(Counter)
    for an, x in sorted(A.items()):
        for p, v in x['P'].items(): P[PROG(p)][an] += v
        for s, (nom, t, v, n, G) in x['S'].items():
            y = S[s]; y[0], y[1] = nom, t; y[2][an] = [v, n]; y[3] += [[g[0], an, g[1], PROG(g[2]), re.sub(r'^\w+ - ', '', g[3])] for g in G]
    L, n = [], 0
    for s, (nom, t, ans, G) in S.items():
        id = f'siren-{s}'; tot = sum(v[0] for v in ans.values()); G.sort(key=lambda g: -g[0])
        if id in F: F[id]['fue'] = [sorted(([a, *v] for a, v in ans.items()), reverse=True), G[:5]]; n += 1
        if tot >= 300_000: L.append([lire_nom(F, id, nom, nommer), id if id in F else 0, 1 if t.startswith('Private') else 0, tot, {a: v[0] for a, v in ans.items()}, G[0][2][:140], G[0][3][:80]])
    # le plan de relance et la réserve Brexit vont à l'État, pas à des organisations : comptés à part, sinon ils écrasent trois années
    etat = lambda x: sum(v for p, v in x['P'].items() if v > 1e8 and re.search(r'Recovery and Resilience|Brexit Adjustment', p))
    ecrire('argent-ue.json', {'ans': {a: [x['tot'] - etat(x), max(0, x['sans'] - etat(x)), x['n'], len(x['S']), etat(x)] for a, x in sorted(A.items())}, 'prog': [[p, dict(c)] for p, c in sorted(P.items(), key=lambda y: -sum(y[1].values())) if not re.search(r'Recovery and Resilience|Brexit Adjustment', p)][:16], 'L': sorted(L, key=lambda l: -l[3])}); print('argent européen :', len(S), 'organisations,', n, 'fiches,', len(L), 'dans la page')


# activités où des millions de tonnes sont plausibles : ailleurs, une valeur aussi haute et isolée est signalée comme douteuse
LOURD = re.compile(r'electri|gaz|ciment|siderurg|acier|raffin|chimi|aerien|maritime|engrais|chaux|verre|dechet|sucre|papier|alumin|energie|petrol|transport|metall|platre|brique|tuile|vapeur|sieges sociaux', re.I)


def bilans(nom, activite, L):
    """Écarte une année cent fois plus haute que les autres : erreur d'unité (kilos au lieu de tonnes). Une valeur isolée et énorme est gardée, avec un signal."""
    tot = lambda l: (l[1] or 0) + (l[2] or 0); B = []
    for l in L:
        autres = [tot(x) for x in L if x is not l]
        if autres and tot(l) > 1e5 and tot(l) > 100 * max(max(autres), 100): continue
        if tot(l) > 4.5e7: continue  # plus d'un dixième des émissions du pays entier : impossible
        B.append([*l[:4], 1 if tot(l) > 1e6 and len(L) < 2 and not LOURD.search(norm(activite) + ' ' + norm(nom)) else 0, l[4]])
    return B


def climat(F, rec, nommer, ecrire):
    X = annexe(rec, 'climat'); L, n, ecarts = [], 0, 0
    for s, (nom, t, act, B0) in (X.get('A') or {}).items():
        if norm(nom) in ('test', '') : continue
        B = bilans(nom, act, B0); ecarts += len(B0) - len(B)
        if not B: continue
        id = f'siren-{s}'
        if id in F: F[id]['ges'] = B; n += 1
        L.append([lire_nom(F, id, nom, nommer), id if id in F else 0, t, act, *B[0][:5], len(B)])
    if L: ecrire('climat.json', {'n': X['n'], 'ecarts': ecarts, 'L': sorted(L, key=lambda l: norm(l[0]))}); print('émissions :', len(L), 'organisations,', n, 'fiches,', ecarts, 'bilans écartés')


def operateurs(F, rec, nommer, ecrire):
    O = annexe(rec, 'operateurs').get('O') or {}; L = []
    for k, (m, sub, rem, dette, s) in O.items():
        id = f'siren-{s}'; id = id if s and id in F else 0; L.append([k, m[0], m[1], sub, [[nommer(x[0]) if x[0].isupper() else x[0], *x[1:]] for x in sorted(rem, key=lambda x: -(x[3] or 0))], dette, id])
        if id: F[id]['ope'] = [sub, rem[0] if len(rem) == 1 else None, dette]
    if L: ecrire('operateurs.json', sorted(L, key=lambda l: -((l[3] or [0, 0])[1]))); print('opérateurs de l’État :', len(L), 'dont', sum(1 for l in L if l[6]), 'avec une fiche')


# ---------- communes et rapports ----------
COMMUNE = re.compile(r'^(?:commune|ville)s? (?:de la |de l |de |du |des |d )?(.+)$')


def rapports_et_communes(F, rec, fichiers, ecrire):
    """Un rapport est rattaché à une commune par deux faits concordants : le nom exact et le département écrits dans le titre."""
    R = sorted((annexe(rec, 'ccomptes').get('L') or {}).values(), reverse=True)
    if R: ecrire('rapports.json', [[d, a, t, u.removeprefix('/fr/publications/'), th] for d, a, t, u, th in R[:6000]])
    A = annexe(rec, 'communes').get('A') or {}
    if not A: return
    deps = {norm(n): c for c, n in ((x[0], x[1]) for x in (fichiers.get('locaux.json') or {}).get('deps', []))}; ans = sorted(A); der = ans[-1]
    X = annexe(rec, 'municipales').get('X') or {'1': {}}; noms, par_nom, I = {}, {}, defaultdict(list)
    for d, C in A[der].items():
        for c, x in C.items():
            n = X['1'].get(c, [0, 0])[1] or x[0].title(); noms[c] = n; par_nom[d, norm(n)] = c; par_nom.setdefault((d, norm(x[0])), c); k = norm(n).replace(' ', '')[:2] or '0'; I[k].append([n, d, c, x[1]])
    rap = defaultdict(list); sru = annexe(rec, 'logement_social').get('A') or {}
    for d, a, t, u, th in R:
        if not (m := re.match(r'(.+?)\s*\(([^()]+)\)', t)) or not (q := COMMUNE.match(norm(m[1]))): continue
        dep = deps.get(norm(m[2])); c = par_nom.get((dep, q[1])) if dep else None
        if c: rap[c].append([d, t, u.removeprefix('/fr/publications/')])
    for d, C in A[der].items():
        ecrire(f'communes/{d.lower()}.json', {c: [noms[c], x[1], x[2], x[3], x[4], [[a, A[a].get(d, {}).get(c, [0] * 5)[4][-1][0] if A[a].get(d, {}).get(c) else None] for a in ans], rap.get(c, [])[:6], sru.get(c, 0)] for c, x in sorted(C.items())})
    for k, L in I.items(): ecrire(f'communes/noms/{k}.json', sorted(L, key=lambda l: (norm(l[0]), l[2])))
    ecrire('communes.json', {'an': der, 'sru': annexe(rec, 'logement_social').get('an'), 'ans': ans, 'n': len(noms), 'rapports': sum(map(len, rap.values())), 'deps': {x[0].lower(): x[1] for x in (fichiers.get('locaux.json') or {}).get('deps', [])}}); print('budgets de communes :', len(noms), ';', sum(map(len, rap.values())), 'rapports rattachés à', len(rap), 'communes')


# ---------- qui vote comme qui ----------
def accords(F, V, LOIS, ecrire):
    """Part des scrutins où deux groupes de l'Assemblée ont eu la même position majoritaire. Les motions de censure sont exclues : seuls les votes pour y sont comptés."""
    out = {}
    for leg, X in V.items():
        if not X.get('groupes'): continue
        entiers = {v[0] for l in LOIS if str(l[0]) == leg for v in l[4]}; T, E, D, G = defaultdict(lambda: [0, 0]), defaultdict(lambda: [0, 0]), defaultdict(lambda: [[], []]), Counter(); n = ne = 0
        for s, gr in zip(X['scrutins'], X['groupes']):
            if 'motion de censure' in s[2].lower(): continue
            P = [(g[0], g[1]) for g in gr if g[1] in 'pca' and g[1]]; n += 1; e = s[0] in entiers; ne += e
            for i, (a, p) in enumerate(P):
                G[a] += 1
                for b, q in P[i + 1:]:
                    k = (a, b) if a < b else (b, a); T[k][0] += p == q; T[k][1] += 1
                    if e: E[k][0] += p == q; E[k][1] += 1; D[k][p != q].append(s[0])
        ids = sorted((g for g in G if g in F and 'non inscrit' not in norm(F[g]['n']) and G[g] > n * .05), key=lambda g: F[g]['n']); r = {g: i for i, g in enumerate(ids)}
        titres = {s[0]: [s[1], s[2]] for s in X['scrutins']}; M = [[r[a], r[b], *T[a, b], *E.get((a, b), [0, 0]), D[a, b][0][-4:][::-1], D[a, b][1][-4:][::-1]] for a, b in T if a in r and b in r]
        out[leg] = {'g': [[g, F[g]['n']] for g in ids], 'n': n, 'ne': ne, 'M': M, 't': {k: titres[k] for m in M for L in m[6:] for k in L}}
    if out: ecrire('votes/accords.json', out); print('accords entre groupes :', {k: [len(x['g']), x['n']] for k, x in out.items()})
