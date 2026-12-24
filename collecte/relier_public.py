"""Rattache aux fiches : comptes des entreprises, index d'égalité, argent des laboratoires, rappels de produits, refus de documents (CADA), commissions d'enquête, présidentielles depuis 1965, municipales de 2026."""
import re
from collections import Counter, defaultdict
from statistics import median

from commun import norm, slug
from relier import annexe

pct = lambda a, b: round(a / b * 100, 2) if b else None


# ---------- entreprises ----------
def sans_erreur(L):
    """Écarte une année isolée dont le chiffre d'affaires est au moins quatre fois plus grand ou plus petit que celui des deux années les plus proches, elles-mêmes stables : c'est un zéro de trop ou de moins dans la source.
    Un changement qui dure (fusion, scission) est gardé. Deux années seules et incompatibles sont écartées toutes les deux, comme tout montant au-dessus de 300 milliards."""
    V = [l for l in L if l[1]]; mal = {l[0] for l in V if l[1] > 3e11}; W = [l for l in V if l[0] not in mal]
    if len(W) == 2 and max(W[0][1], W[1][1]) > 20 * min(W[0][1], W[1][1]) and max(W[0][1], W[1][1]) > 1e8: mal |= {l[0] for l in W}
    for l in W if len(W) > 2 else []:
        av, ap = [x for x in W if x[0] < l[0]], [x for x in W if x[0] > l[0]]; a, b = (max(av)[1], min(ap)[1]) if av and ap else [x[1] for x in sorted((x for x in W if x is not l), key=lambda x: abs(x[0] - l[0]))[:2]]
        if max(a, b) < 2 * min(a, b) and (l[1] > 4 * max(a, b) or l[1] * 4 < min(a, b)): mal.add(l[0])
    L = [list(l[:4]) for l in L if l[0] not in mal]
    # résultat : au-delà de 35 % du chiffre d'affaires et très loin des autres années, il n'est pas repris et la fiche le dit (faute de saisie ou année exceptionnelle, on ne peut pas trancher)
    B = {l[0]: abs(l[2]) for l in L if l[2]}
    for l in L:
        if not l[2] or not l[1] or abs(l[2]) < .35 * l[1] or abs(l[2]) < 1e8: continue
        autres = [v for a, v in B.items() if a != l[0]]; k = 3.5 if l[3] == 'K' else 10
        if (abs(l[2]) > k * median(autres)) if autres else (l[3] == 'K' and abs(l[2]) > l[1]): l[2] = None; l.append(1)
    return L, len(mal) + sum(len(l) > 4 for l in L)


def entreprises(F, R, rec, ecrire):
    A, E = annexe(rec, 'finances').get('A') or {}, annexe(rec, 'egapro').get('A') or {}; n = Counter()
    for id, f in F.items():
        s = id[6:] if id.startswith('siren-') else None
        if s in A:
            L, k = sans_erreur(A[s]); n['années écartées'] += k
            if L: f['bil'] = L; n['comptes'] += 1
        if s in E: f['ega'] = E[s][:8]; n['égalité'] += 1
    sanctions = {i for r in R if r[1] == 'sanction' for i in (r[0], r[2])}
    T = []
    for id, f in F.items():
        b = f.get('bil')
        if not b or f['t'] != 'representant': continue
        x = next((l for l in b if l[1]), b[0]); benef = next((l for l in b if l[2] is not None and l[0] >= x[0] - 2), None); e = f.get('exercices') or []
        T.append([id, f['n'], x[0], x[1], benef and benef[2], benef and benef[0], (f.get('ega') or [[None, None]])[0][1], (f.get('ade') or [0, 0])[1], sum(y[1] for y in f.get('sub') or []), f.get('nact') or 0, next((y[3] for y in e if y[3] is not None), None), f['id'] in sanctions])
    ecrire('entreprises.json', sorted(T, key=lambda x: -(x[3] or 0))); print('entreprises :', dict(n), len(T), 'dans la page')


# enseignes et marques de distributeur : rattachées à la main à la société qui les exploite
ENSEIGNES = {'auchan': 'siren-410409460', 'carrefour': 'siren-652014051', 'casino': 'siren-554501171', 'monoprix': 'siren-552018020', 'lidl': 'siren-343262622', 'picard': 'siren-784939688', 'cora': 'siren-786920306', 'biocoop': 'siren-382891752', 'decathlon': 'siren-500569405',
             'netto': 'siren-722064102', 'marque repere': 'siren-642007991', 'eco plus': 'siren-642007991', 'bio village': 'siren-642007991'}


def rappels(F, rec, ecrire, part):
    X = annexe(rec, 'rappels', 'rappels')
    if not X: return
    majus = lambda s: ' '.join(w[:1].upper() + w[1:] for w in s.split(' ')); M, G, S = [], defaultdict(list), defaultdict(dict)
    for k, (nom, L) in X['M'].items():
        id = next((ENSEIGNES[e] for e in sorted(ENSEIGNES, key=len, reverse=True) if k == e or k.startswith(e + ' ')), None); id = id if id in F else None
        if id: G[id] += L
        M.append(['Sans marque' if k == 'sans marque' else majus(nom), len(L), L[0][0], Counter(l[3] for l in L).most_common(1)[0][0], id, k]); S[part(k)][k] = L[:60]
    for id, L in G.items(): L.sort(reverse=True); F[id]['rap'] = [len(L), Counter(l[3] for l in L).most_common(4), L[:5]]
    for p, D in S.items(): ecrire(f'rappels/{p}.json', D)
    ecrire('rappels.json', {k: X[k] for k in ('n', 'ans', 'cats', 'risques')} | {'M': sorted(M, key=lambda m: (-m[1], m[5]))}); print('rappels :', X['n'], 'dont rattachés', {F[i]['n']: len(L) for i, L in G.items()})


# ---------- argent des laboratoires ----------
def laboratoires(F, rec, nommer, ecrire):
    from sante import CATS
    C = annexe(rec, 'sante')
    if not C: return
    noms = {k: e[0] for k, e in C['E'].items()}; fid = lambda s: f'siren-{s}' if s and f'siren-{s}' in F else None; nom = lambda s, n: F[fid(s)]['n'] if fid(s) else nommer(n); V, recu = defaultdict(list), defaultdict(list)
    for c, n, s, nb, verse, conv, gros, P in C['B']:
        for k, a, v, w in P: V[k].append([nom(s, n), fid(s), c, v, w])
        if fid(s): recu[fid(s)].append([c, nb, verse, conv, [[nom(k if k.isdigit() else None, noms.get(k, k.removeprefix('n:'))), fid(k), v, w] for k, a, v, w in P]])
    L = []
    for k, (n, s, D) in C['E'].items():
        t = [sum(x[j] for x in D.values()) for j in range(3)]; V[k].sort(key=lambda x: -(x[3] + x[4])); cats = sorted(([c, x[1], x[2]] for c, x in D.items() if c in CATS), key=lambda x: -(x[1] + x[2]))
        if fid(s): F[fid(s)]['lab'] = [*t, cats, V[k][:10]]
        L.append([nom(s, n), fid(s), *t, *[D.get(c, [0, 0, 0])[1] for c in ('PRE', 'AUS', 'FON', 'PRS')]])
    for id, R in recu.items(): F[id]['rsa'] = sorted(R, key=lambda x: -(x[2] + x[3]))
    B = []
    for c in ('PRE', 'AUS', 'FON', 'APS', 'PMO'):
        for c_, n, s, nb, verse, conv, gros, P in sorted((b for b in C['B'] if b[0] == c), key=lambda b: -(b[4] or b[5]))[:400]: B.append([c, nom(s, n), fid(s), nb, verse, conv, [[nom(k if k.isdigit() else None, noms.get(k, k.removeprefix('n:'))), fid(k), v or w] for k, a, v, w in P[:4]]])
    ecrire('laboratoires.json', {'T': [[c, CATS[c], *C['T'][c][:3]] for c in CATS if c in C['T']], 'L': sorted(L, key=lambda x: -x[3])[:900], 'B': B}); print('laboratoires :', len(L), 'dont', sum(1 for x in L if x[1]), 'avec une fiche ;', len(recu), 'bénéficiaires avec une fiche')


# ---------- documents refusés ----------
def refus(F, rec, ecrire, part):
    C = annexe(rec, 'cada')
    if not C: return
    P = defaultdict(list); T, S, n = [], defaultdict(dict), 0
    for id, f in F.items():
        if f['t'] in ('institution', 'organisation', 'representant'): P[norm(f['n'])].append(id)
    for k, (nom, D, L) in C['A'].items():
        t = sum(D.values()); v = [D.get(x, 0) for x in 'fpdoi']; ids = P.get(k) or P.get(norm(re.sub(r'\(.*?\)', '', nom))) or []
        if len(ids) == 1 and t > 1: F[ids[0]]['rfs'] = [t, *v, k]; n += 1
        if t > 1: T.append([nom[:1].upper() + nom[1:], *v, L[0][0][:4], k]); S[part(k)][k] = L
    for p, D in S.items(): ecrire(f'cada/{p}.json', D)
    ecrire('cada.json', {'n': C['n'], 'admins': len(C['A']), 'ans': C['ans'], 'themes': C['themes'], 'A': sorted(T, key=lambda x: (-sum(x[1:6]), x[7]))}); print('CADA :', C['n'], 'avis,', len(T), 'administrations listées,', n, 'reliées à une fiche')


# ---------- commissions d'enquête ----------
def enquetes(F, alias, rec, ecrire):
    C = annexe(rec, 'enquetes')
    if not C: return
    personne = lambda i: [f'an-{i}' if f'an-{i}' in F else alias.get(f'an-{i}'), F[f'an-{i}']['n'] if f'an-{i}' in F else F.get(alias.get(f'an-{i}'), {}).get('n')]; L, faits = [], set()
    for leg, D in C['an'].items():
        for d, uid, titre, rap, org in D:
            id = f'an-{org[0]}' if org and f'an-{org[0]}' in F else None; url = f'https://www.assemblee-nationale.fr/dyn/docs/{uid}.raw'
            if id: F[id]['rpt'] = [d, url]; faits.add(id)
            t = re.sub(r"^rapport (?:d.enqu[êe]te |fait au nom de la )?(?:de la )?(?:commission d.enqu[êe]te )?(?:charg[ée]e? (?:de |d.))?", '', F[id]['n'] if id else titre, flags=re.I); L.append(['a', d, t, url, id, [p for p in map(personne, rap) if p[1]]])
    for id, f in F.items():
        if f.get('s', '').startswith('Commission d’enquête de l’Assemblée nationale') and id not in faits: L.append(['a', f.get('fin') or f.get('debut') or '', f['n'], None, id, []])
    # rapporteur au Sénat : relié seulement si un seul élu de ce nom siégeait au Sénat à la date du rapport
    S = defaultdict(list)
    for id, f in F.items():
        for m in f.get('mandats') or []:
            if m[0] in ('Sénateur', 'Sénatrice'): S[norm(f['n'])].append((id, m[2] or '', m[3] or '9999'))
    def rapporteurs(x, d):
        N = [n for n in (re.sub(r'^(?:MM?\.|Mmes?) ', '', n).strip() for n in re.split(r', | et ', x or '')) if ' ' in n]; ids = [{i for i, a, b in S.get(norm(n), []) if d and a <= d <= b} for n in N]
        return [[next(iter(i)) if len(i) == 1 else None, n] for n, i in zip(N, ids)]
    for d, t, u, rap in C['senat']: L.append(['s', d or '', t, u, None, rapporteurs(rap, d)])
    net = lambda t: (lambda x: x[:1].upper() + x[1:])(re.sub(r"^(?:(?:Commission )?d.enqu[êe]te (?:parlementaire )?)?(?:(?:relatives? (?:à|aux|au)|relative|sur|portant sur|visant [àa]|concernant|charg[ée]e d.examiner|charg[ée]e de) )?", '', t, flags=re.I).strip(' :-"«»'))
    for x in L: x[2] = net(x[2])
    ecrire('enquetes.json', sorted(L, key=lambda x: x[1], reverse=True)); print("commissions d'enquête :", Counter(x[0] for x in L), sum(1 for x in L if x[4]), 'avec une fiche')


# ---------- présidentielles ----------
NOMS = {'krivine': 'Alain Krivine', 'rocard': 'Michel Rocard', 'duclos': 'Jacques Duclos', 'defferre': 'Gaston Defferre', 'pompidou': 'Georges Pompidou', 'poher': 'Alain Poher', 'ducatel': 'Louis Ducatel', 'mitterrand': 'François Mitterrand', 'lecanuet': 'Jean Lecanuet', 'de gaulle': 'Charles de Gaulle', 'marcilhacy': 'Pierre Marcilhacy',
        'tixier vignancour': 'Jean-Louis Tixier-Vignancour', 'barbu': 'Marcel Barbu', 'laguiller': 'Arlette Laguiller', 'muller': 'Émile Muller', 'dumont': 'René Dumont', 'giscard d estaing': 'Valéry Giscard d’Estaing', 'chaban delmas': 'Jacques Chaban-Delmas', 'renouvin': 'Bertrand Renouvin', 'royer': 'Jean Royer', 'heraud': 'Guy Héraud', 'sebag': 'Jean-Claude Sebag',
        'bouchardeau': 'Huguette Bouchardeau', 'marchais': 'Georges Marchais', 'crepeau': 'Michel Crépeau', 'lalonde': 'Brice Lalonde', 'chirac': 'Jacques Chirac', 'debre': 'Michel Debré', 'garaud': 'Marie-France Garaud', 'boussel': 'Pierre Boussel', 'lajoinie': 'André Lajoinie', 'juquin': 'Pierre Juquin', 'waechter': 'Antoine Waechter', 'barre': 'Raymond Barre',
        'hue': 'Robert Hue', 'jospin': 'Lionel Jospin', 'voynet': 'Dominique Voynet', 'balladur': 'Édouard Balladur', 'de villiers': 'Philippe de Villiers', 'cheminade': 'Jacques Cheminade', 'gluckstein': 'Daniel Gluckstein', 'besancenot': 'Olivier Besancenot', 'taubira': 'Christiane Taubira', 'chevenement': 'Jean-Pierre Chevènement', 'mamere': 'Noël Mamère', 'lepage': 'Corinne Lepage',
        'bayrou': 'François Bayrou', 'madelin': 'Alain Madelin', 'boutin': 'Christine Boutin', 'megret': 'Bruno Mégret', 'saint josse': 'Jean Saint-Josse', 'schivardi': 'Gérard Schivardi', 'bove': 'José Bové', 'buffet': 'Marie-George Buffet', 'royal': 'Ségolène Royal', 'sarkozy': 'Nicolas Sarkozy', 'nihous': 'Frédéric Nihous', 'le pen': 'Jean-Marie Le Pen'}
FICHES = {'Charles de Gaulle': 'min-charles-de-gaulle', 'Valéry Giscard d’Estaing': 'pe-1030'}  # homonyme ou apostrophe différente
JOURS = {'1965': ('1965-12-05', '1965-12-19'), '1969': ('1969-06-01', '1969-06-15'), '1974': ('1974-05-05', '1974-05-19'), '1981': ('1981-04-26', '1981-05-10'), '1988': ('1988-04-24', '1988-05-08'), '1995': ('1995-04-23', '1995-05-07'), '2002': ('2002-04-21', '2002-05-05'), '2007': ('2007-04-22', '2007-05-06'), '2012': ('2012-04-22', '2012-05-06'), '2017': ('2017-04-23', '2017-05-07'), '2022': ('2022-04-10', '2022-04-24')}


def presidentielles(F, alias, rec, ecrire):
    X = annexe(rec, 'presidentielles').get('X')
    if not X: return []
    A = defaultdict(list); sans = set(); noms = {}
    for id, f in F.items():
        if f['t'] == 'personne': A[norm(f['n'])].append(id)
    def qui(n):
        k = norm(re.sub(r' ?\w*\)$', '', n)); return NOMS.get(k) or re.sub(r'\bLE PEN\b|\ble Pen\b', 'Le Pen', ' '.join(w if not w.isupper() or len(w) < 3 else '-'.join(y.capitalize() for y in w.split('-')) for w in n.split(' '))).replace('Melenchon', 'Mélenchon')
    def fiche(n):
        if n in FICHES: return FICHES[n]
        c = A.get(norm(n), []); c = [i for i in c if not F[i].get('naiss') or F[i]['naiss'][:4] < '1986'] if len(c) > 1 else c
        if len(c) != 1: sans.add(n)
        return c[0] if len(c) == 1 else None
    out, E = {}, []
    for an, T in sorted(X.items()):
        o = out[an] = {}
        for t, (C, D, deps) in sorted(T.items()):
            C = [qui(n) for n in C]; tot = [sum(v[j] for v in D.values()) for j in range(3 + len(C))]; ordre = sorted(range(len(C)), key=lambda j: -tot[3 + j]); noms.update(deps)
            o[t] = {'jour': JOURS[an][int(t) - 1], 'tot': tot[:3], 'C': [[C[j], fiche(C[j]), tot[3 + j], pct(tot[3 + j], tot[2])] for j in ordre], 'D': {c: [round((1 - v[1] / v[0]) * 100, 1) if v[0] else None, *[round(v[3 + j] / v[2] * 100, 1) if v[2] else 0 for j in ordre]] for c, v in sorted(D.items())}}
        un, deux = o['1']['C'], {c[0]: c for c in o['2']['C']}; gagnant = o['2']['C'][0][0]; E.append([o['2']['jour'], gagnant, o['2']['C'][0][3], an])
        for r, c in enumerate(un, 1):
            if c[1]: F[c[1]].setdefault('pdr', []).insert(0, [an, c[3], r, deux[c[0]][3] if c[0] in deux else None, int(c[0] == gagnant)])
    ecrire('presidentielles.json', out); print('présidentielles :', len(out), 'élections ; candidats sans fiche :', sorted(sans)); return E


# ---------- municipales ----------
def municipales(rec, poser_locaux):
    """Ajoute à chaque commune le résultat de mars 2026 : [tour décisif, nombre de listes au premier tour, abstention, [[tête de liste, liste, nuance, %] …]]"""
    X = annexe(rec, 'municipales').get('X')
    if not X: return
    R, n, seules, tot = defaultdict(dict), 0, 0, 0
    for code, (dep, com, *un) in X['1'].items():
        d = X['2'].get(code); ins, vot, exp, C = d[2:] if d else un; tot += 1; seules += len(un[3]) == 1
        R[dep.zfill(2)][norm(com)] = [2 if d else 1, len(un[3]), round((1 - vot / ins) * 100, 1) if ins else None, [[c[0].strip(), c[1], c[2], round(c[3] / exp * 100, 1) if exp else None] for c in C[:3]]]
    for dep, D in R.items():
        x = poser_locaux(f'locaux/{slug(dep)}.json')
        for m in (x or {}).get('maires', []):
            if v := D.get(norm(m[0])): m += [0] * (6 - len(m)); m.append(v); n += 1
    x = poser_locaux('locaux.json')
    if x: x['mun'] = [tot, seules, len(X['2'])]
    print('municipales :', n, 'communes reliées à leur maire sur', tot, ';', seules, 'avec une seule liste')
