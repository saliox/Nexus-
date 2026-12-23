"""Contours des départements, simplifiés et projetés pour une petite carte. Outre-mer et petite couronne en encarts."""
import json, math

from commun import Recolte, telecharger, texte

B = 'https://etalab-datasets.geo.data.gouv.fr/contours-administratifs/'
ADRESSES = [B + a + '/geojson/departements-1000m.geojson' for a in ('latest', '2025', '2024', '2023')]
SOURCE = {'titre': 'Contours administratifs', 'editeur': 'Etalab, d’après l’IGN', 'licence': 'Licence Ouverte 2.0', 'url': 'https://www.data.gouv.fr/datasets/contours-administratifs', 'frequence': 'annuelle'}
OUTREMER = ['971', '972', '973', '974', '976']
COURONNE = ['75', '92', '93', '94']


def simplifier(P, tol):
    """Douglas-Peucker, sans récursion."""
    if len(P) < 4: return P
    garde, pile = {0, len(P) - 1}, [(0, len(P) - 1)]
    while pile:
        a, b = pile.pop(); (x0, y0), (x1, y1) = P[a], P[b]; d, m = 0, None; L = math.hypot(x1 - x0, y1 - y0)
        for i in range(a + 1, b):
            x, y = P[i]; q = abs((x1 - x0) * (y0 - y) - (x0 - x) * (y1 - y0)) / L if L else math.hypot(x - x0, y - y0)
            if q > d: d, m = q, i
        if d > tol: garde.add(m); pile += [(a, m), (m, b)]
    return [P[i] for i in sorted(garde)]


def aire(P): return abs(sum(P[i][0] * P[i - 1][1] - P[i - 1][0] * P[i][1] for i in range(len(P)))) / 2


def centre(P):
    s = cx = cy = 0
    for i in range(len(P)):
        (x0, y0), (x1, y1) = P[i - 1], P[i]; k = x0 * y1 - x1 * y0; s += k; cx += (x0 + x1) * k; cy += (y0 + y1) * k
    return (cx / (3 * s), cy / (3 * s)) if s else P[0]


def tracer(A, tol, petit):
    A = sorted((simplifier(p, tol) for p in A), key=aire, reverse=True)
    A = [p for i, p in enumerate(A) if len(p) > 3 and (i == 0 or aire(p) > petit)]
    c = centre(A[0])
    return ''.join('M' + 'L'.join(f'{x:.1f} {y:.1f}'.replace('.0', '') for x, y in p[:-1]) + 'Z' for p in A), round(c[0]), round(c[1])


def dessiner(geo):
    G = {}
    for f in geo['features']:
        g = f['geometry']; G[str(f['properties'].get('code'))] = [f['properties'].get('nom'), [p[0] for p in ([g['coordinates']] if g['type'] == 'Polygon' else g['coordinates'])]]
    if len(G) < 96: raise ValueError(f'Volume anormal : {len(G)} départements')
    k = math.cos(math.radians(46.5)); metro = {c: [n, [[((x + 5.2) * k, 51.15 - y) for x, y in p] for p in A]] for c, (n, A) in G.items() if c not in OUTREMER and len(c) < 3}
    X = [x for _, A in metro.values() for p in A for x, _ in p]; Y = [y for _, A in metro.values() for p in A for _, y in p]; e = 1000 / (max(X) - min(X)); x0, y0 = min(X), min(Y)
    out = [[c, n, *tracer([[((x - x0) * e, (y - y0) * e) for x, y in p] for p in A], .9, 14)] for c, (n, A) in sorted(metro.items())]
    def encart(codes, cases, bx, by, cote, tol):  # chaque encart est agrandi pour tenir dans son carré
        for i, groupe in enumerate(cases):
            A = [p for c in groupe if c in codes for p in codes[c][1]]
            if not A: continue
            X, Y = [x for p in A for x, _ in p], [y for p in A for _, y in p]; e = cote / max(max(X) - min(X), max(Y) - min(Y)); ox, oy = bx(i) + (cote - (max(X) - min(X)) * e) / 2, by(i) + (cote - (max(Y) - min(Y)) * e) / 2
            for c in groupe:
                if c in codes: yield [c, codes[c][0], *tracer([[((x - min(X)) * e + ox, (y - min(Y)) * e + oy) for x, y in p] for p in codes[c][1]], tol, 8)]
    mer = {c: [n, [[(x * math.cos(math.radians(y)), -y) for x, y in p] for p in A]] for c, (n, A) in G.items() if c in OUTREMER}
    out = [d for d in out if d[0] not in COURONNE] + [d + [1] for d in out if d[0] in COURONNE]
    out += [d + [2] for d in encart({c: metro[c] for c in COURONNE if c in metro}, [COURONNE], lambda i: 40, lambda i: 20, 190, .6)]
    out += [d + [3] for d in encart(mer, [[c] for c in OUTREMER], lambda i: 5 + (i % 2) * 118, lambda i: 590 + (i // 2) * 122, 92, .5)]
    return out


def collecter(geo=None):
    r = Recolte()
    if geo is None:
        for u in ADRESSES:
            try: geo = json.loads(texte(telecharger(u, essais=2))); break
            except Exception as e: print('contours', u.split('/')[4], type(e).__name__)
        else: raise ValueError('Contours introuvables')
    r.annexes['carte'] = dessiner(geo)
    return r
