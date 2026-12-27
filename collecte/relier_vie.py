"""Assemble les données de la vie locale, du gouvernement, des lois et de la Cour européenne pour les pages du site."""
import re
from collections import Counter, defaultdict
from datetime import date, timedelta

from commun import norm
from relier import annexe

dep = lambda c: (c[:3] if c.startswith('97') or c.startswith('98') else c[:2]).lower()
# les écoles de Paris, Lyon et Marseille sont rangées par arrondissement
ville = lambda c: '75056' if '75101' <= c <= '75120' else '69123' if '69381' <= c <= '69389' else '13055' if '13201' <= c <= '13216' else c


# ---------- communes : habitants, niveau de vie, services, prix, écoles ----------
def vie(rec, ecrire):
    V, E, P = annexe(rec, 'vie_locale') or {}, annexe(rec, 'ecoles') or {}, annexe(rec, 'pauvrete') or {'L': {}, 'ans': []}
    if not V: return
    L, X, D = V['L'], defaultdict(list), defaultdict(dict)
    for c, T in E.get('X', {}).items(): X[ville(c)] += T
    for T in X.values(): T.sort(key=lambda t: (t[0], norm(t[1])))
    for g, v in L.items():
        if g.startswith('com:'): D[dep(g[4:])][g[4:]] = [v[0], v[1], v[2], v[3], v[4], X.get(g[4:], []), *([P['L'][g]] if g in P['L'] else [])]
    for d, x in D.items(): ecrire(f'communes/vie/{d}.json', x)
    ecrire('communes-vie.json', {'services': V['services'], 'ans': V['ans'], 'france': L.get('fr'), 'deps': {g[4:]: v for g, v in L.items() if g.startswith('dep:')}, 'ecoles': {k: E.get(k) for k in ('ans', 'ips', 'n')} if E else None, 'pauvrete': {'ans': P['ans'], 'fr': P['L'].get('fr'), 'deps': {g[4:]: v for g, v in P['L'].items() if g.startswith('dep:')}} if P['ans'] else None})
    print('vie locale :', sum(map(len, D.values())), 'communes,', sum(map(len, X.values())), 'écoles, collèges et lycées')


# ---------- gouvernement : patrimoine déclaré et réponses aux députés ----------
def mediane(L): L = sorted(L); return L[len(L) // 2] if L else None


def reponses(rec, auj):
    """Questions écrites de la législature en cours : [ministère, posées, répondues, délai médian, sans réponse depuis plus de deux mois]"""
    T, limite = defaultdict(lambda: [0, 0, [], 0]), (date.fromisoformat(auj) - timedelta(days=61)).isoformat()
    for k, C in (annexe(rec, 'questions') or {}).items():
        if not k.startswith('17ecrites'): continue
        for L in C.values():
            for q in L:
                if len(q) < 11 or not q[2] or q[10]: continue
                x = T[q[5] or 'Non indiqué']; x[0] += 1
                if q[6]: x[1] += 1; x[2] += [(date.fromisoformat(q[9]) - date.fromisoformat(q[2])).days] if q[9] else []
                elif q[2] < limite: x[3] += 1
    return sorted(([m, n, r, mediane(d), a] for m, (n, r, d, a) in T.items() if n >= 60), key=lambda x: norm(x[0]))


def ministres(F, rec, auj, ecrire):
    P, A = annexe(rec, 'patrimoine', 'ministres') or [], defaultdict(list)
    for id, f in F.items():
        if f['t'] == 'personne' and f.get('actif') and re.match('Premier|Ministre|Garde des sceaux|Secrétaire d', f.get('s', '')): A[norm(f['n'])].append(id)
    par_nom = {norm(p['nom']): p for p in P}; L = []
    for n, ids in sorted(A.items(), key=lambda x: norm(F[x[1][0]]['n'].split(' ', 1)[-1])):
        if len(ids) > 1: continue
        id, p = ids[0], par_nom.get(n)
        if p and p['etat'] == 'publie': F[id]['pat'] = [p['T'], p['le'], p['page'], p['modif']]
        L.append([id, F[id]['n'], p['qualite'] if p else F[id]['s'], p['T'] if p and p['etat'] == 'publie' else None, p.get('le') if p else None, p['page'] if p else None])
    ecrire('ministres.json', {'L': L, 'rep': reponses(rec, auj)}); print('gouvernement :', len(L), 'membres,', sum(bool(x[3]) for x in L), 'patrimoines publiés')


# ---------- lois et textes d'application ----------
def application(rec, ecrire):
    L = annexe(rec, 'application_lois', 'lois') or []
    if not L: return
    ecrire('application-lois.json', [x[:9] + [len(x[9])] for x in L if x[1] >= '2012-06-20'])
    n = 0
    for x in L:
        if x[9] and x[1] >= '2012-06-20': ecrire(f'application/{x[0]}.json', x[9]); n += 1
    print('application des lois :', len(L), 'lois,', n, 'avec des mesures en attente')


def niches(rec, ecrire):
    if N := annexe(rec, 'niches'): ecrire('niches.json', {'ans': N['ans'], 'L': N['L']})


def europe_juge(rec, ecrire):
    if C := annexe(rec, 'cedh'): ecrire('cedh.json', C['A'])


# ---------- portrait des élus nationaux ----------
METIERS = [('Retraités', r'retrait|honoraire'), ('Ouvriers et employés', r'ouvrier|employe|agent de service|secretaire|menuisier|familiale|salariee'), ('Professions intermédiaires', r'intermediaire|infirmi|technicien|educatrice|contremaitre|guide|intervenant|formateur|formatrice|photographe'),
           ('Agriculteurs', r'agricul|exploitant'), ('Chefs d’entreprise, commerçants, artisans', r"chef(?:fe)? d.entreprise|industriel|commercant|artisan|dirigeant d"), ('Enseignants et chercheurs', r'profess(?:eur|ion scient)|enseign|proviseur|d.ecole|educationn?|personnel de direction'),
           ('Professions libérales', r'avocat|liberale|notaire|medecin|pharmac|veterinaire|architecte|expert.comptable|osteopathe'), ('Permanents et collaborateurs politiques', r'parlementaire|permanent politique|collaboratrice politique|agent contractuel au parlement|^ministre$'),
           ('Fonctionnaires', r'fonction publique|fonctionnaire|territorial|magistrat|inspect|policier|pompier|chambre regionale|ville de paris|bibliothecaire|navigation aerienne'), ('Journalistes et artistes', r'journaliste|information|arts'),
           ('Cadres et ingénieurs', r'cadre|ingenieur|consultant|juriste|direct|economiste|projet|analyste|conseill|communication|charge|responsable|delegue|gestionnaire|comptable|coordonn'), ('Sans profession ou non déclarée', r'sans (?:profession|activite)|etudiant|^$')]
CHAMBRES = [('Assemblée nationale', lambda t: t.startswith('Député') and 'europ' not in t), ('Sénat', lambda t: t.startswith('Sénat')), ('Parlement européen', lambda t: t.startswith('Membre du Parlement'))]
NATIONAL = re.compile(r'Député|Sénat|Membre du Parlement')


def metier(p):
    n = norm(p or ''); return next((k for k, m in METIERS if re.search(m, n)), 'Autres')


def annees(M, auj):
    """Années passées au Parlement : les périodes qui se chevauchent ne comptent qu'une fois."""
    P, total, fin = sorted((m[2], m[3] or auj) for m in M if NATIONAL.match(m[0]) and m[2]), 0, ''
    for a, b in P:
        a = max(a, fin)
        if b > a: total += (date.fromisoformat(b) - date.fromisoformat(a)).days; fin = b
    return round(total / 365.25, 1), P[0][0][:4] if P else None


def portrait(F, auj, ecrire):
    out, an = [], int(auj[:4])
    for nom, test in CHAMBRES:
        L = [(id, f) for id, f in F.items() if f['t'] == 'personne' and f.get('actif') and not re.match('Premier|Ministre|Garde des', f.get('s', '')) and any(test(m[0]) and not m[3] for m in f.get('mandats', []))]
        ages = [an - int(f['naiss']) for _, f in L if f.get('naiss')]; G = defaultdict(list); anc = []
        for id, f in L:
            G[f.get('fac') or 'Sans groupe'].append(f); t, d = annees(f['mandats'], auj); anc.append([t, id, f['n'], d])
        moy = lambda X: round(sum(X) / len(X), 1) if X else None
        genre = nom != 'Parlement européen'  # le Parlement européen ne publie pas cette information
        tranches = [sum(a <= x < b for x in ages) for a, b in ((18, 30), (30, 40), (40, 50), (50, 60), (60, 70), (70, 120))]
        out.append({'nom': nom, 'n': len(L), 'femmes': sum(bool(f.get('fem')) for _, f in L) if genre else None, 'age': moy(ages), 'tranches': tranches, 'metiers': Counter(metier(f.get('prof')) for _, f in L).most_common() if genre else [],
                    'groupes': sorted(([g, len(X), sum(bool(f.get('fem')) for f in X), moy([an - int(f['naiss']) for f in X if f.get('naiss')])] for g, X in G.items()), key=lambda x: norm(x[0])), 'anciens': [[i, n, t, d] for t, i, n, d in sorted(anc, key=lambda x: (-x[0], norm(x[2])))[:15]],
                    'mediane': mediane([a[0] for a in anc]), 'nouveaux': sum(a[0] < 3 for a in anc)})
    ecrire('portrait.json', out); print('portrait :', [(x['nom'], x['n'], x['femmes'], x['age']) for x in out])


# ---------- quoi de neuf ----------
def nouveau(F, rec, V, tab, frise, auj, ecrire):
    """Quinze derniers jours, sans tri éditorial : tout ce qui est daté dans les registres suivis."""
    d0 = (date.fromisoformat(auj) - timedelta(days=15)).isoformat(); dans = lambda d: d0 <= (d or '')[:10] <= auj
    frise = [[*e[:2], F.get(e[4][8:], {}).get('n') or e[2], *e[3:]] if e[1] == 'affaire' else e for e in frise]  # le titre entier : « Toulon » seul ne dit rien
    lois = [[x[0], x[1], x[2]] for x in annexe(rec, 'application_lois', 'recentes') or [] if dans(x[1])]
    X = {'du': d0, 'au': auj, 'affaires': [e for e in frise if e[1] == 'affaire' and dans(e[0])], 'sanctions': [e for e in frise if e[1] in ('sanction', 'convention') and dans(e[0])], 'votes': [e for e in frise if e[1] == 'loi' and dans(e[0])], 'lois': lois,
         'sondages': [[l[0], l[1], l[3], l[4], l[5]] for l in tab['lignes'] if l[2] == 'Présidentielle' and dans(l[1])], 'cedh': [a for a in (annexe(rec, 'cedh') or {'A': []})['A'] if dans(a[0])],
         'censure': [[s[0], s[1], s[2][:260], s[3], s[4]] for s in V.get('17', {'scrutins': []})['scrutins'] if dans(s[1]) and 'motion de censure' in s[2]], 'venir': sorted((e for e in frise if e[0] > auj), key=lambda e: (e[0] + '-12-31'[len(e[0]) - 4:] if len(e[0]) < 10 else e[0], e))[:12]}
    ecrire('nouveau.json', X); print('quoi de neuf :', {k: len(v) for k, v in X.items() if isinstance(v, list)})
