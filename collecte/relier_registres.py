"""Rattache aux fiches : résultats électoraux, propositions et rapports, déports, pétitions, aides de l'ADEME, lobbying à Bruxelles, médias de chaque propriétaire."""
import re
from collections import defaultdict
from urllib.parse import urlsplit

from commun import norm
from relier import annexe

FORMES = re.compile(r'\b(sa|sas|sasu|sarl|sca|snc|se|scs|gie|france|groupe|group|societe|ste|association|asbl)\b')
SERVICES = {'Secretariat-General': 'Secrétariat général', 'Energy': 'Énergie', 'Climate Action': 'Climat', 'Trade': 'Commerce', 'Trade and Economic Security': 'Commerce et sécurité économique', 'Environment': 'Environnement', 'Competition': 'Concurrence', 'Mobility and Transport': 'Transports', 'Agriculture and Rural Development': 'Agriculture',
            'Health and Food Safety': 'Santé et sécurité alimentaire', 'Internal Market, Industry, Entrepreneurship and SMEs': 'Marché intérieur, industrie et PME', 'Communications Networks, Content and Technology': 'Numérique et technologies', 'Financial Stability, Financial Services and Capital Markets Union': 'Services financiers',
            'Defence Industry and Space': 'Défense et espace', 'Maritime Affairs and Fisheries': 'Mer et pêche', 'Research and Innovation': 'Recherche et innovation', 'Justice and Consumers': 'Justice et consommateurs', 'Taxation and Customs Union': 'Fiscalité et douanes', 'Economic and Financial Affairs': 'Affaires économiques et financières',
            'Employment, Social Affairs and Inclusion': 'Emploi et affaires sociales', 'Migration and Home Affairs': 'Migration et affaires intérieures', 'International Partnerships': 'Partenariats internationaux', 'Middle East, North Africa, Gulf': 'Moyen-Orient, Afrique du Nord et Golfe', 'Regional and Urban Policy': 'Régions et villes',
            'Education, Youth, Sport and Culture': 'Éducation, jeunesse, sport et culture', 'Enlargement and Eastern Neighbourhood': 'Élargissement et voisinage oriental', 'Budget': 'Budget', 'Joint Research Centre': 'Centre commun de recherche', 'Health Emergency Preparedness and Response Authority': 'Urgences sanitaires', 'Legal Service': 'Service juridique',
            'Structural Reform Support': 'Appui aux réformes', 'Neighbourhood and Enlargement Negotiations': 'Voisinage et élargissement', 'Civil Protection and Humanitarian Aid Operations': 'Protection civile et aide humanitaire'}
TITRE = re.compile(r'^Cabinet of (?:the )?(?:Executive Vice-President|First Vice-President|Vice-President|High Representative(?: and |/)?(?:Vice-President)?|Commissioner|President) (.+)$')
service = lambda s: f'Cabinet de {m[1]}' if (m := TITRE.match(s or '')) else SERVICES.get(s, s) or 'Service non précisé'
nu = lambda s: re.sub(' +', ' ', FORMES.sub('', re.sub(r'\bs a( s| r l)?\b', 'sa', norm(s)))).strip()  # « S.A. », « S.A.S. » et « S.A.R.L. » compris
dep_nu = lambda s: ' '.join(sorted(set(norm(s).split()) - {'la', 'et'}))  # « La Réunion » et « Réunion », « Saint-Martin/Saint-Barthélemy » et l'inverse
pct = lambda a, b: round(a / b * 100, 1) if b else None


def elections(F, rec, ecrire):
    """Résultat de l'élection de chaque député : même nom, même circonscription, mandat commencé cette année-là."""
    C = annexe(rec, 'elections'); X, S = C.get('X') or {}, C.get('S') or {}
    if not X: return
    P = defaultdict(list)
    for id, f in F.items():
        if f['t'] == 'personne': P[norm(f['n'])].append(id)
    # qui a tenu quel siège, et à partir de quelle année : un nom ne suffit jamais
    sieges = defaultdict(set)
    for id, f in F.items():
        for m in f.get('mandats', []) if f['t'] == 'personne' else []:
            if m[0].startswith('Député') and m[2] and (c := re.match(r'(.+), (\d+)(?:re|e) circ', m[1] or '')): sieges[dep_nu(c[1]), int(c[2]), m[2][:4]].add(id)
    colle = lambda s: norm(s).replace(' ', '')
    T, perdus = [], []
    for an, D in sorted(X.items(), reverse=True):
        for cle, un in D['1'].items():
            dep, num = cle.split('|'); num = int(num); deux = D['2'].get(cle); fin = deux or un; el = fin[3][0]; nom = f'{el[2]} {el[1]}'
            c = [i for i in sieges[dep_nu(dep), num, an] if colle(F[i]['n']) == colle(nom)] or [i for i in sieges[dep_nu(dep), num, an] if len(set(norm(F[i]['n']).split()) & set(norm(nom).split())) > 1]  # nom d'usage plus court ou plus long, même siège
            id = c[0] if len(c) == 1 else None
            if not id: perdus.append(f'{an} {nom} ({cle})')
            rang = next(k for k, x in enumerate(un[3], 1) if x[1] == el[1] and x[2] == el[2]) if any(x[1] == el[1] and x[2] == el[2] for x in un[3]) else None; t1 = next((x for x in un[3] if x[1] == el[1] and x[2] == el[2]), None)
            autres = [[x[0], f'{x[2]} {x[1]}', x[3], pct(x[3], fin[2])] for x in fin[3][1:4]]
            if id: F[id].setdefault('sco', []).append([an, el[0], 2 if deux else 1, el[3], pct(el[3], fin[2]), pct(el[3], fin[0]), round(100 - fin[1] / fin[0] * 100, 1), autres, t1 and pct(t1[3], un[2]), rang, len(un[3])])
            second = fin[3][1][3] if len(fin[3]) > 1 else 0
            T.append([id, F[id]['n'] if id else nom, dep, num, el[0], int(an), 2 if deux else 1, pct(el[3], fin[2]), el[3] - second, pct(el[3], fin[0]), round(100 - fin[1] / fin[0] * 100, 1), autres[0][:2] + autres[0][3:] if autres else None])
    for dep, t in S.items():
        for tour, (ins, vot, exp, L) in sorted(t.items()):
            for x in L:
                if not x[4]: continue
                c = [i for i in P.get(norm(f'{x[2]} {x[1]}'), []) if any(m[0].startswith('Sénat') and (m[2] or '')[:4] == '2026' for m in F[i].get('mandats', []))]
                if len(c) == 1: F[c[0]].setdefault('sco', []).insert(0, ['2026', x[0], int(tour), x[3], pct(x[3], exp), None, None, [], None, None, 0])
                else: perdus.append(f'sénatoriales {x[2]} {x[1]} ({dep})')
    ecrire('legislatives.json', T)
    print(f'élections : {sum(1 for t in T if t[0])} résultats rattachés sur {len(T)} ; sans fiche : {perdus[:12]} ({len(perdus)})')


def initiatives(F, alias, rec, ecrire, part):
    X, D = annexe(rec, 'initiatives'), {}
    for k, x in sorted(X.items(), reverse=True):
        for a, (P, cos, R) in x['D'].items():
            id = alias.get('an-' + a, 'an-' + a)
            if id not in F: continue
            d = D.setdefault(id, [[], 0, []]); d[0] += [[*p, int(k[:2])] for p in P]; d[1] += cos; d[2] += [[*p, int(k[:2])] for p in R]
    fichiers = defaultdict(dict)
    for id, (P, cos, R) in D.items():
        F[id]['ini'] = [len(P), sum(p[3] for p in P), cos, len(R)]
        if P or R: fichiers[part(id)][id] = [P, R]
    for p, x in fichiers.items(): ecrire(f'initiatives/{p}.json', dict(sorted(x.items())))
    if D: print('propositions et rapports :', len(D), 'députés')


def deports(F, alias, rec, ecrire):
    L = []
    for a, V in (annexe(rec, 'assemblee', 'deports') or {}).items():
        id = alias.get(a, a)
        if id in F: F[id]['dep'] = V; L += [[v[0], id, F[id]['n'], *v[1:]] for v in V]
    if L: ecrire('deports.json', sorted(L, reverse=True)); print('déports :', len(L))


def ademe(F, rec, nommer, ecrire):
    X = annexe(rec, 'ademe', 'ademe')
    if not X: return
    L = []
    for s, (n, total, D) in X['A'].items():
        if (id := 'siren-' + s) in F: F[id]['ade'] = [n, total, D]; L.append([id, nommer(F[id]['n']), total, n, (D[0][2] or '').strip(' .') or None, D[0][1], F[id].get('nact') or 0])
    ecrire('ademe.json', {'n': X['n'], 'total': X['total'], 'ans': X['ans'], 'fiches': len(L), 'L': sorted(L, key=lambda x: (-x[2], x[1]))[:400]}); print(f"aides de l'ADEME : {len(L)} organisations sur {len(X['A'])}")


def site(u):
    """Nom de domaine, sans « www ». Une page hébergée chez un tiers ne prouve rien."""
    d = re.sub(r'^(www\d?|fr|en)\.', '', (urlsplit(u if '//' in u else '//' + u).hostname or '').lower()) if u else ''
    return '' if re.search(r'(^|\.)(linkedin|facebook|twitter|x|instagram|youtube|google|wixsite|wordpress|blogspot|github|medium)\.', d) else d


def meme_site(F, L, nom, sigle):
    mots = lambda s: {m for m in nu(s or '').split() if len(m) > 2 and m not in ('des', 'les', 'pour', 'aux', 'sur', 'federation', 'union', 'syndicat', 'national', 'nationale', 'francais', 'francaise', 'groupement', 'entreprises')}
    c = [i for i in L if (mots(nom) | mots(sigle)) & set().union(*(mots(x) for x in [F[i]['n'], *F[i].get('al', [])]))]
    memes = [i for i in c if nu(F[i]['n']) in (nu(nom), nu(sigle or ''))]
    return (memes if len(memes) == 1 else c)[0] if len(memes) == 1 or len(c) == 1 and len(L) == 1 else None


def bruxelles(F, rec, ecrire, nommer=lambda n: n):
    """Le registre européen n'a pas de numéro SIREN. Il faut deux faits concordants et une seule fiche possible : même nom et même ville, ou même site internet officiel et un mot du nom en commun."""
    A = rec.get('bruxelles', {}).get('annexes') or {}
    if not A.get('organisations'): return
    N, W = defaultdict(list), defaultdict(list)
    for id, f in F.items():
        if f['t'] in ('representant', 'organisation') and (d := site(next((l[1] for l in f.get('liens', []) if l[0] == 'Site officiel'), None))): W[d].append(id)
        if f['t'] in ('representant', 'organisation') and f.get('ville') and len(nu(f['n'])) > 2: N[nu(f['n'])].append(id)
    ville = lambda s: re.sub(r' (cedex|la defense|\d+).*$', '', norm(s))
    L = []
    for i, o in A['organisations'].items():
        nom, sigle, cat, v, depuis, cout, an, etp, badges, web = [*o, None][:10]
        c = {x for n in (nom, sigle) if n for x in N.get(nu(n), []) if ville(F[x]['ville']) == ville(v or '')}; id = c.pop() if len(c) == 1 else None; id = id or meme_site(F, W.get(site(web), []), nom, sigle); M = [[d, service(q), t] for d, q, t in A['reunions'].get(i, [])]
        if id: F[id]['bru'] = [i, cat, depuis, cout, an, etp, badges, len(M), M[:8], None if nu(nom) == nu(F[id]['n']) else nommer(nom)]
        L.append([i, nommer(nom), cat, nommer(v or '') or None, cout, an, etp, len(M), id, M[0] if M else None])
    par_nom = {norm(f['n']): id for id, f in F.items() if f['t'] == 'personne'}; com = {}
    for nom, plein in (('Breton', 'thierry breton'), ('Séjourné', 'stephane sejourne')):
        if (id := par_nom.get(plein)) and (T := A['commissaires'].get(nom)): F[id]['com'] = [sum(x[1] for x in T), len(T), T[:20]]; com[id] = [F[id]['n'], sum(x[1] for x in T)]
    ecrire('bruxelles.json', {'totaux': {'inscrits': A['totaux'][0], 'reunions': A['totaux'][1], 'france': len(L), 'reunions_fr': sum(x[7] for x in L)}, 'commissaires': com, 'L': sorted(L, key=lambda x: (-x[7], norm(x[1])))}); print(f"Bruxelles : {len(L)} organisations, {sum(1 for x in L if x[8])} reliées ; commissaires {com}")


def petitions(rec, ecrire):
    if X := annexe(rec, 'petitions', 'petitions'): ecrire('petitions.json', X)


def medias_possedes(F, R):
    """Les médias de chaque propriétaire, directement ou par ses sociétés : calculés ici une fois, au lieu de charger des centaines de fiches dans le navigateur."""
    aval = defaultdict(list)
    for r in R:
        if r[1] == 'propriete': aval[r[0]].append(r[2])
    out = {}
    for id, f in F.items():
        if f['t'] != 'proprietaire': continue
        vus, file, M = {id}, [(id, 0)], set()
        while file:
            x, p = file.pop()
            for y in aval[x]:
                if F[y]['t'] == 'media': M.add(y)
                if y not in vus and p < 5: vus.add(y); file.append((y, p + 1))
        out[id] = sorted(([m, F[m]['n'] + (' (arrêté)' if '(disparu)' in (F[m].get('s') or '') else '')] for m in M), key=lambda m: norm(m[1]))
    return out
