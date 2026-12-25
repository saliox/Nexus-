"""Rattachement aux fiches des élus : intérêts déclarés, mandats locaux, réserve parlementaire, questions, présence en commission.
Une personne n'est reconnue que par son identifiant, ou par son nom ET sa date de naissance."""
import re
from collections import Counter, defaultdict

from commun import norm, slug
from lisible import lisible
from relier import annexe

# grandes sociétés nommées dans les déclarations -> fiche du registre. Table écrite à la main : jamais de rapprochement sur un nom ressemblant.
SOCIETES = {'siren-395030844': 'sanofi,sanofi aventis', 'siren-542051180': 'total,totalenergies,total energies,totalenergies se', 'siren-775670417': 'lvmh', 'siren-662042449': 'bnp,bnp paribas', 'siren-552120222': 'societe generale',
            'siren-784608416': 'credit agricole sa', 'siren-572093920': 'axa', 'siren-552081317': 'edf,electricite de france', 'siren-542107651': 'engie,gdf suez,gdf', 'siren-380129866': 'orange,france telecom', 'siren-552096281': 'air liquide,l air liquide',
            'siren-403210032': 'veolia,veolia environnement', 'siren-879786085': 'stellantis', 'siren-552100554': 'peugeot,psa,peugeot sa', 'siren-441639465': 'renault', 'siren-552032534': 'danone', 'siren-632012100': 'l oreal,loreal', 'siren-572015246': 'bouygues',
            'siren-552059024': 'thales', 'siren-562082909': 'safran', 'siren-552037806': 'vinci', 'siren-652014051': 'carrefour', 'siren-343134763': 'vivendi', 'siren-542044524': 'natixis', 'siren-493455042': 'bpce', 'siren-602036444': 'accor,accorhotels',
            'siren-552075020': 'kering', 'siren-582041943': 'pernod ricard', 'siren-712042456': 'dassault aviation', 'siren-445074685': 'arkema', 'siren-709802094': 'eiffage', 'siren-554501171': 'casino,casino guichard,casino guichard perrachon', 'siren-323623603': 'atos',
            'siren-562033357': 'scor', 'siren-552030967': 'valeo', 'siren-315065292': 'fdj,francaise des jeux,la francaise des jeux', 'siren-552016628': 'adp,aeroports de paris,groupe adp', 'siren-483385142': 'getlink,eurotunnel', 'siren-421259615': 'legrand',
            'siren-542039532': 'saint gobain,compagnie de saint gobain,st gobain'}


COURTS = {'siren-552096281': 'Air Liquide', 'siren-542051180': 'TotalEnergies', 'siren-775670417': 'LVMH', 'siren-315065292': 'FDJ, Française des jeux', 'siren-632012100': 'L’Oréal', 'siren-552081317': 'EDF', 'siren-542039532': 'Saint-Gobain', 'siren-542107651': 'Engie', 'siren-552016628': 'Aéroports de Paris', 'siren-554501171': 'Casino', 'siren-493455042': 'BPCE', 'siren-483385142': 'Getlink'}


def par_naissance(F):
    """« prénom nom|date de naissance » -> fiche. Une clé portée par deux fiches est écartée."""
    D = defaultdict(set)
    for id, f in F.items():
        if f['t'] == 'personne' and len(str(f.get('naiss') or '')) == 10:
            D[f"{norm(f['n'])}|{f['naiss']}"].add(id)
            if f.get('nom'): D[f"{norm(f['nom'][1] + ' ' + f['nom'][0])}|{f['naiss']}"].add(id); D[f"{norm(f['nom'][1]).split(' ')[0]} {norm(f['nom'][0])}|{f['naiss']}"].add(id)
    return {k: next(iter(v)) for k, v in D.items() if len(v) == 1}


def reconnaitre(N, nom, naiss):
    """Essaie le nom complet, puis le premier prénom et le dernier nom : la date de naissance doit être la même."""
    if not naiss: return None
    k = norm(nom); T = k.split(' ')
    for x in dict.fromkeys([k] + [f"{T[0]} {' '.join(T[j:])}" for j in range(1, len(T))]):
        if i := N.get(f'{x}|{naiss}'): return i


def ranger(P, dossier, ecrire):
    from construire import part
    B = defaultdict(dict)
    for id, x in P.items(): B[part(id)][id] = x
    for p, x in B.items(): ecrire(f'{dossier}/{p}.json', dict(sorted(x.items())))


def interets(F, R, rec, dico, ecrire):
    D = annexe(rec, 'interets', 'interets')
    if not D: return
    N, P, T = par_naissance(F), {}, defaultdict(list); noms = {n: s for s, L in SOCIETES.items() if s in F for n in L.split(',')}
    formes = re.compile(r'\b(sa|se|sas|nv|actions?|action|titres?|parts?|groupe)\b')
    for d in D.values():
        id = reconnaitre(N, d['prenom'] + ' ' + d['nom'], d['naiss'])
        if not id or (id in P and P[id]['depot'] >= d['depot']): continue
        P[id] = {k: d[k] for k in ('depot', 'type', 'organe', 'pf', 'dir', 'pro', 'cons', 'man', 'ben')}
    for d in P.values():
        for c in ('pf', 'dir', 'pro', 'cons', 'man', 'ben'):
            for x in d[c]:
                x[0] = lisible(x[0], dico)
                if c not in ('pf', 'man') and x[1]: x[1] = lisible(x[1], dico)
    for id, d in P.items():
        F[id]['itv'] = [d['depot'], len(d['pf']), len([x for x in d['dir'] if not x[3]]), len(d['pro']) + len(d['cons'])]
        for n, v, *_ in d['pf']:
            s = noms.get(norm(n)) or noms.get(re.sub(' +', ' ', formes.sub('', norm(n))).strip())
            if s: R.append([id, 'detient', s, d['depot'], None, f'{v} € déclarés' if v else 'montant non précisé', None]); T[s].append([id, F[id]['n'], v, d['depot']])
    ranger(P, 'interets', ecrire)
    ecrire('interets.json', {'elus': sorted(([id, F[id]['n'], *F[id]['itv']] for id in P), key=lambda x: norm(x[1])), 'societes': sorted(([s, COURTS.get(s) or lisible(F[s]['n'], dico), len({x[0] for x in L}), sorted(L, key=lambda x: norm(x[1]))] for s, L in T.items()), key=lambda x: (-x[2], x[1]))})
    print('intérêts déclarés rattachés :', len(P), 'personnes sur', len(D), '; actions dans', len(T), 'grandes sociétés')


def locaux(F, rec, dico, ecrire):
    E = annexe(rec, 'elus_locaux', 'elus'); deps = annexe(rec, 'elus_locaux', 'deps')
    if not E: return
    N, B, n, H = par_naissance(F), defaultdict(lambda: {'maires': [], 'dep': [], 'epci': [], 'reg': []}), 0, {}
    for k, d in annexe(rec, 'interets', 'interets').items(): H[k] = [d['depot'], [[lisible(x[0], dico), x[1]] for x in d['pf'][:12]], [[lisible(x[0], dico), lisible(x[1], dico)] for x in d['dir'] if not x[3]][:12]]  # déclaration d'un élu local sans fiche
    for g, L in E.items():
        for terr, lieu, nom, naiss, fct, deb in L:
            id = reconnaitre(N, nom, naiss); titre = {'maires': 'Maire', 'dep': 'Conseil départemental', 'reg': 'Conseil régional', 'epci': fct, 'ass': 'Assemblée territoriale'}[g]
            if id:
                n += 1; x = [titre if g in ('maires', 'epci') else f'{fct or "Membre"}, {titre.lower()}', lieu if g in ('maires', 'epci') else deps.get(terr, terr), deb]
                if x not in F[id].setdefault('loc', []): F[id]['loc'].append(x)
            if g == 'ass': continue
            T = norm(nom).split(' '); h = None if id else H.get(f'{norm(nom)}|{naiss}') or H.get(f"{T[0]} {' '.join(T[2:])}|{naiss}")
            B[terr if g != 'reg' else 'reg-' + slug(terr)][g].append([lieu, nom, fct if g != 'maires' else '', deb, id or 0] + ([h] if h else []))
    for t, x in B.items(): ecrire(f'locaux/{slug(t)}.json', {g: sorted(L, key=lambda y: (g != 'maires' and not y[2], norm(y[0]), norm(y[1]))) for g, L in x.items() if L})
    # index de recherche : chaque élu est rangé sous les deux premières lettres de sa commune et de son nom, dans de petits fichiers
    I, creux = defaultdict(set), set('saint sainte de du des la le les sur sous en et'.split())
    for t, x in B.items():
        for g, L in x.items():
            for y in L:
                l = (y[0] or ('' if g != 'reg' else t.removeprefix('reg-').replace('-', ' ').title()), y[1], {'maires': 'Maire', 'epci': y[2] or 'Président', 'dep': y[2] or 'Conseiller départemental', 'reg': y[2] or 'Conseiller régional'}[g], t, y[4])
                for w in set(norm(f'{l[0]} {l[1]}').split(' ')) - creux:
                    if len(w) > 1: I[w[:2]].add(l)
    for k, L in I.items(): ecrire(f'locaux/noms/{k}.json', sorted(L, key=lambda y: tuple(map(str, y))))
    regs = sorted({t for t, *_ in E.get('reg', [])}); ecrire('locaux.json', {'deps': [[k, v, len(B[k]['maires'])] for k, v in deps.items() if k in B], 'regs': [[f'reg-{slug(t)}', t] for t in regs], 'n': {g: len(L) for g, L in E.items()}})
    print('élus locaux :', {g: len(L) for g, L in E.items()}, '; mandats rattachés à une fiche :', n)


def reserve(F, A, trouver, alias, rec, dico, ecrire):
    C = annexe(rec, 'reserve')
    if not C: return
    P, inconnus, vus, an_tot = defaultdict(list), Counter(), {}, defaultdict(lambda: [0, 0])
    def elu(qui, ch, an):  # le Sénat écrit « NOM Prénom » : on essaie aussi en remettant le nom à la fin, et il faut un mandat dans cette assemblée cette année-là
        qui = re.sub(r'^(\S+) \((\w+)\) (.+)$', r'\3 \2 \1', qui); T = qui.split(' '); mandat = lambda f: any(('Sénat' if ch == 'senat' else 'Député') in m[0] and (m[2] or '')[:4] <= str(an) <= (m[3] or '9999')[:4] for m in f.get('mandats', []))
        return next((i for k in range(len(T)) if (i := trouver(A, F, ' '.join(T[k:] + T[:k]), f'{an}-06-30', mandat))), None)
    for L in C.values():
        for ch, an, qui, ben, obj, v, grp in L:
            an_tot[f'{an}-{ch}'][0] += v; an_tot[f'{an}-{ch}'][1] += 1
            if (qui, ch, an) not in vus: vus[qui, ch, an] = alias.get(qui, qui) if qui.startswith('an-PA') else elu(qui, ch, an)
            id = vus[qui, ch, an]
            if id not in F: inconnus[qui] += 1; continue
            P[id].append([an, lisible(ben, dico), lisible(obj, dico), v, ch])
    for id, L in P.items():
        T = defaultdict(lambda: [0, 0])
        for x in L: T[x[0]][0] += x[3]; T[x[0]][1] += 1
        F[id]['res'] = [[a, *t] for a, t in sorted(T.items())]; L.sort(key=lambda x: (-x[0], -x[3]))
    ranger(P, 'reserve', ecrire)
    ecrire('reserve.json', {'annees': [[k, *v] for k, v in sorted(an_tot.items())], 'elus': sorted(([id, F[id]['n'], F[id]['res']] for id in P), key=lambda x: norm(x[1]))})
    print('réserve parlementaire :', len(P), 'élus ;', sum(inconnus.values()), 'lignes sans fiche :', dict(inconnus.most_common(8)))


def questions(F, alias, rec, ecrire):
    C = annexe(rec, 'questions')
    if not C: return
    P, E = defaultdict(list), defaultdict(list)
    for D in C.values():
        for a, L in D.items():
            id = alias.get('an-' + a, 'an-' + a)
            if id not in F: continue
            for q in L:
                P[id].append(q)
                if q[7]: E[q[7]].append((q[2], id, q))
    multi = {e: L for e, L in E.items() if len({x[1] for x in L}) > 1}
    for id, L in P.items():
        L.sort(key=lambda q: (q[2], q[0]), reverse=True); QE = [q for q in L if q[1] == 'QE']
        F[id]['qst'] = [len(QE), len(L) - len(QE), sum(q[6] for q in QE), Counter(q[3] for q in L if q[3]).most_common(5), sum(q[7] in multi for q in QE)]
    ranger({id: [[q[0], q[2], q[4], q[3], q[5], q[6], len({x[1] for x in multi[q[7]]}) if q[7] in multi else 0] for q in L] for id, L in P.items()}, 'questions', ecrire)
    G = sorted(([L[0][2][4], L[0][2][3], len({x[1] for x in L}), min(x[0] for x in L), max(x[0] for x in L), sorted({(x[1], F[x[1]]['n'], x[2][0]) for x in L}, key=lambda y: (norm(y[1]), y[2])), Counter({x[1]: x[2][8] or 'Groupe non indiqué' for x in L}.values()).most_common()] for L in multi.values() if len({x[1] for x in L}) >= 4), key=lambda x: (-x[2], x[4]))
    ecrire('questions-identiques.json', G[:400]); print('questions :', sum(map(len, P.values())), 'pour', len(P), 'députés ;', len(multi), 'textes déposés par plusieurs députés,', len(G), 'par quatre ou plus')


def presences(F, alias, rec):
    C, n = annexe(rec, 'agenda'), 0
    for leg in ('17', '16'):
        for a, v in (C.get('p' + leg) or {'elus': {}})['elus'].items():
            id = alias.get('an-' + a, 'an-' + a)
            if id in F and sum(v) > 4: F[id].setdefault('pre', []).append([leg, *v]); n += 1
    print('présences en commission :', n)


def retirer_particuliers(F, R, rec):
    X = set(annexe(rec, 'particuliers', 'retirees') or []); L = [i for i in X if i in F and F[i]['t'] == 'organisation']
    for i in L: del F[i]
    print('entrepreneurs individuels non publiés :', len(L)); return L
