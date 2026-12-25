"""Rattachements du lot 4 : amendements et leur origine déclarée, Conseil constitutionnel, aides à la presse, subventions de l'État, cabinets de conseil.
Règle commune : un nom n'est rattaché que s'il est unique ou s'il porte un numéro officiel. Sinon il reste écrit tel quel, sans lien."""
import json, re
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

from associations import PROGRAMMES
from commun import norm, propre, slug
from relier import annexe
from relier_elus import ranger

EXCLUS = {'seance publique', 'action publique', 'service public', 'interet general'}  # noms du répertoire qui sont aussi des mots courants
TABLE = Path(__file__).resolve().parents[1] / 'redaction' / 'origines.json'
MOTS_ORG = 'association|fédération|syndicat|collectif|union|fondation|réseau|ligue|ordre|chambres?|conseil|confédération|coalition|ong|société|universités?|ville|région|métropole|comité|coopérative|mutuelle|institut|centre|groupement|mouvement|observatoire|alliance|coordination|intersyndicale|plateforme|agence|coalition|think tank|école|filière|cabinet|caisse|haut conseil|laboratoires?'
ARTICLE = re.compile(r"^(?:l['’]|la |le |les |des |du |de la |de l['’]|de |d['’]|avec |notamment |une? |plusieurs )+", re.I)
RENVOI = re.compile(r"^(?:propositions?|collaborations?|concours|travaux|demandes?|recommandations?|suggestions?|échanges?|plaidoyer|soutien|aide|appui) (?:portées? par |formulées? par |de la |de l['’]|des |du |de |d['’]|avec )+", re.I)
DECOUPE = re.compile(rf"(?:, | et (?:avec )?| ainsi que )(?=(?:l['’]|la |le |les |du |des |de la |de l['’])?(?:[A-ZÉ][\wÀ-ÿ]|(?:{MOTS_ORG})\b))")
VRAI_NOM = re.compile(rf"^(?:[A-ZÉÈ][^ ]+|(?:{MOTS_ORG})\b)", re.I)


def etiquettes(bout):
    """Noms écrits par le député quand l'organisation n'est ni dans la table ni au répertoire. Une personne citée par son nom n'est pas reprise."""
    out = []
    for x in DECOUPE.split(bout):
        x = propre(ARTICLE.sub('', RENVOI.sub('', ARTICLE.sub('', x.replace('’', "'"))))).strip(' ,;:.«»"\'')
        x = re.sub(r"^(?:délégué|présidente?|direct(?:eur|rice)|secrétaire)[^']*? (?:de la |de l'|du |des )", '', x, flags=re.I)
        x = re.split(r", (?=[a-zé])|\. | : | - |\*", x)[0].strip(' «»"')
        if re.match(r"[A-ZÉ][a-zà-ÿ]+(?:-[A-ZÉ][a-zà-ÿ]+)? [A-ZÉ][\w-]+$", x) and re.search(r"(?:délégué|président|directeur|directrice|porte-parole|secrétaire|avocat|sénat|député|maire|professeur|docteur)", bout, re.I): continue
        if not re.match(rf"(?:[A-ZÉÈ]|(?:{MOTS_ORG})\b)", x) or not (re.match(rf"(?:{MOTS_ORG})\b.*[A-ZÉ]", x[:1].lower() + x[1:]) or re.search(r"\b[A-Z]{3,}|\b(?:France|National|Français)", x)): continue
        if re.search(r'\b(?:crédits?|qui|leurs?|programme|budget|amendement|rapport|dispositif|taxe|loi|cette|ces)\b', x): continue
        if 3 <= len(x) <= 110: out.append(x[:1].upper() + x[1:])
    return out


def reunir(noms):
    """{nom écrit: nom retenu} : même nom à la casse et aux apostrophes près, et sigle rapproché de son nom complet quand un député a écrit les deux ensemble."""
    G, S = defaultdict(Counter), defaultdict(Counter)
    for n, c in noms.items():
        m = re.fullmatch(r"(.{8,}?) \(([A-Z][\w&'-]{1,14})\)", n) or None
        if m: S[norm(m[2])][norm(m[1])] += c; n2 = m[1]
        elif m := re.fullmatch(r"([A-Z][\w&-]{1,14}) \((.{8,}?)\)", n): S[norm(m[1])][norm(m[2])] += c; n2 = m[2][:1].upper() + m[2][1:]
        else: n2 = n
        G[norm(n2)][n2] += c
    vers = {k: v.most_common(1)[0][0] for k, v in S.items() if len(v) == 1}; out = {}
    for n in noms:
        m = re.fullmatch(r"(.{8,}?) \([A-Z][\w&'-]{1,14}\)", n); m2 = re.fullmatch(r"[A-Z][\w&-]{1,14} \((.{8,}?)\)", n)
        k = norm(m[1] if m else m2[1] if m2 else re.sub(r'^(?:Association|Fédération nationale|Réseau) (?=[A-Z]{3,}\b)', '', n)); k = vers.get(k, k)
        if k not in G: k = norm(n)
        nom = max(G[k].items(), key=lambda x: (x[1], x[0]))[0]; sig = next((s for s, v in vers.items() if v == k), None)
        out[n] = f'{nom} ({sig.upper()})' if sig and len(nom) + len(sig) < 90 else nom
    return out


# ---------- amendements ----------
MUETS = {'R', 'A discuter', 'À discuter', 'En traitement', 'Discuté', '', None}  # l'Assemblée n'a pas publié de résultat


def lien_amendement(uid, code, organe, numero):
    leg = (re.search(r'R5L(\d+)', uid) or ['', '17'])[1]
    return f"{leg}/amendements/{code}/{organe}/{re.sub(r'^(?:I{1,3}|IV)-', '', numero)}" if code and organe and numero else None


def lecteur(F, nommer):
    """Reconnaît les organisations dans un bout de phrase : d'abord la table tenue à la main, puis les noms exacts et uniques du répertoire."""
    table = [(n, re.compile(m), i if i in F else None) for n, m, i in json.loads(TABLE.read_text(encoding='utf-8'))['organisations']]
    N = defaultdict(set)
    for id, f in F.items():
        if f['t'] == 'representant':
            for a in [f['n'], *(f.get('al') or [])]:
                a = norm(a)
                if len(a) >= 12 and ' ' in a and a not in EXCLUS: N[a].add(id)
    uniques, pris = {a: next(iter(i)) for a, i in N.items() if len(i) == 1}, {i for _, _, i in table if i}
    tetes = defaultdict(list)
    for a in uniques: tetes[a.split(' ', 1)[0]].append(a)
    def lire(bouts):
        t = norm(' , '.join(bouts)); T, reste = {}, t
        for n, m, i in table:
            if m.search(t): T[n] = i; reste = m.sub(' | ', reste)
        mots = reste.split()  # ce que la table a déjà reconnu ne sert pas deux fois : une fédération locale porte souvent le nom de la nationale
        for k, w in enumerate(mots):
            for a in tetes.get(w, ()):
                if ' '.join(mots[k:k + a.count(' ') + 1]) == a and uniques[a] not in pris: T.setdefault(nommer(F[uniques[a]]['n']), uniques[a])
        if T: return T
        return {e: None for b in bouts[:2] for e in etiquettes(b)}
    return lire


def amendements(F, alias, rec, nommer, ecrire):
    C, H = dict(annexe(rec, 'amendements')), annexe(rec, 'amendements_senat').get('X')
    if H: C['S'] = H  # « S » pour le Sénat, sinon le numéro de la législature
    if not C: return
    lire, P, O, ids, D, G, nb, titres, comptes = lecteur(F, nommer), defaultdict(list), defaultdict(list), {}, defaultdict(lambda: [0, 0, 0]), defaultdict(lambda: [0, 0, 0]), 0, [], {}
    elu = lambda leg, a: (lambda i: alias.get(i, i))(('senat-' if leg == 'S' else 'an-') + a)
    groupe = lambda leg, g: g if leg == 'S' else F.get('an-' + (g or ''), {}).get('n')
    rang, brut, connus = {}, [], {x[0] for x in json.loads(TABLE.read_text(encoding='utf-8'))['organisations']}
    for k, X in sorted(C.items(), reverse=True):
        leg = k[:2]; comptes[leg] = [X['n'], len(X['origines'])]
        for a, v in X['deputes'].items():
            id = elu(leg, a)
            if id in F: D[id] = [x + y for x, y in zip(D[id], v)]
        for uid, quand, qui, grp, doss, art, sort, *u, phrase, bouts in X['origines']:
            id = elu(leg, qui)
            if id not in F or not (T := lire(bouts)): continue
            brut.append((quand, id, groupe(leg, grp) or 'Groupe non indiqué', doss, art, sort, u[0] if leg == 'S' else lien_amendement(uid, *u), phrase, T, X['dossiers']))
    inconnus = Counter(n for b in brut for n, i in b[8].items() if n not in connus and not i); nom_de = reunir(inconnus)
    if brut:
        for quand, id, g, doss, art, sort, u, phrase, T, dossiers in brut:
            T = {nom_de.get(n, n) if not i else n: i for n, i in T.items()}
            nb += 1
            t = dossiers.get(doss) or 'Texte non précisé'
            if t not in rang: rang[t] = len(titres); titres.append(t)
            l = [quand, id, g, rang[t], art, 'Résultat non publié' if sort in MUETS else sort, u, phrase, sorted(T, key=norm)]
            P[id].append(l); G[g][0] += 1; G[g][1] += sort == 'Adopté'
            for n, i in T.items(): O[n].append(l); ids[n] = i
    if not nb: return
    fam = lambda L: [len(L), sum(l[5] == 'Adopté' for l in L), len({l[1] for l in L}), Counter(l[2] for l in L).most_common()]
    orgs = sorted(([n, ids[n], *fam(L)] for n, L in O.items()), key=lambda x: (-x[2], norm(x[0]))); cle = {}
    for x in orgs:
        if x[2] < 5 and not x[1]: continue
        cle[x[0]] = slug(x[0])[:60]
    ecrire('amendements.json', {'n': comptes, 'reconnus': nb, 'orgs': [[cle.get(x[0]), *x] for x in orgs if x[0] in cle], 'autres': len(orgs) - len(cle), 'groupes': sorted(([g, *v[:2]] for g, v in G.items()), key=lambda x: norm(x[0]))})
    noms = lambda L: {l[1]: F[l[1]]['n'] for l in L}
    for n, c in cle.items():
        L = sorted(O[n], key=lambda l: (l[0], l[6] or ''), reverse=True); T = sorted({l[3] for l in L}); r = {t: i for i, t in enumerate(T)}
        ecrire(f'amendements/o-{c}.json', {'n': n, 'id': ids[n], 'textes': [titres[t] for t in T], 'elus': noms(L), 'L': [[*l[:3], r[l[3]], *l[4:]] for l in L]})
        if ids[n]: F[ids[n]]['amo'] = [c, n, *fam(O[n])[:3], fam(O[n])[3][:8]]
    for id, v in D.items():
        F[id]['amd'] = [*v[:2], len(P.get(id, [])), Counter(n for l in P.get(id, []) for n in l[8]).most_common(6)]
    ranger({id: [[l[0], titres[l[3]], *l[4:]] for l in sorted(L, key=lambda l: (l[0], l[6] or ''), reverse=True)] for id, L in P.items()}, 'amendements', ecrire)
    I = []
    for k, X in sorted(C.items(), reverse=True):
        for h, n, gr, tete, sorts, elus in X['identiques']:
            (doss, art, u, quand) = tete if k == 'S' else (*tete[1:3], lien_amendement(tete[0], *tete[3:6]), tete[6]); E = [i for a in elus if (i := elu(k[:2], a)) in F]
            I.append([X['dossiers'].get(doss) or 'Texte non précisé', art, quand, u, n, [[groupe(k[:2], g) or 'Autre groupe', c] for g, c in gr if g], [s for s in Counter({k: sum(n for x, n in sorts if ('Résultat non publié' if x in MUETS else x) == k) for k in sorted({'Résultat non publié' if x in MUETS else x for x, _ in sorts})}).most_common()], sorted(([i, F[i]['n']] for i in E), key=lambda x: norm(x[1])), k[:2]])
    ecrire('amendements-identiques.json', sorted(I, key=lambda x: (-len(x[5]), -x[4], x[2]))[:300])
    print('amendements :', comptes, '; origine reconnue', nb, 'pour', len(P), 'élus et', len(orgs), 'organisations, dont', sum(1 for x in orgs if x[1]), 'du répertoire'); print('  ', [(x[0], x[2]) for x in orgs[:25]]); print('   sans fiche :', [(x[0], x[2]) for x in orgs if not x[1]][:60])


# ---------- Conseil constitutionnel ----------
UTILES = re.compile(r'in[ée]ligibilit|annulation|d[ée]ch[ée]ance|incompatibilit', re.I)
def lieu(titre):
    """« A.N., Vienne (1ère circ.) » → ('vienne', '1')"""
    m = re.search(r'(?:A\.? ?N\.?|S[ée]nat|SEN)[.,]* ?,? ?([^(,]+)(?:\((\d+))?', titre)
    return (norm(m[1]), m[2]) if m else (None, None)


def meme_siege(f, dep, circ, quand, genre):
    """La personne a eu un mandat ou un compte de campagne au même endroit, à la même période."""
    an = int(quand[:4]); mot = 'Député' if genre == 'AN' else 'Sén'
    for m in f.get('mandats', []):
        if not m[0].startswith(mot) or not m[1]: continue
        a = [propre(x) for x in m[1].split(',')]; c = (re.search(r'\d+', a[1]) or [None])[0] if len(a) > 1 else None
        if norm(a[0]) == dep and (not circ or not c or c == circ): return True
    for c in f.get('camp', []):
        if genre == 'AN' and c[1] == 'Législatives' or genre == 'SEN' and c[1] == 'Sénatoriales':
            n = re.search(r'\d+', c[2].replace('01', '1')); ans = [int(x) for x in re.findall(r'\d{4}', c[0])]
            if norm(c[2]).startswith(dep) and (not circ or not n or n[0].lstrip('0') == circ) and any(0 <= an - x <= 3 for x in ans): return True
    return False


def siege_garde(f, quand):
    """Un élu déclaré inéligible perd son siège. S'il l'a gardé, la décision vise quelqu'un d'autre du même nom : en 2022, deux Sandrine Rousseau étaient candidates dans la 9e circonscription de Paris."""
    j = date.fromisoformat(quand)
    return any(re.match('Député|Sén', m[0]) and m[2] and m[2] <= quand and (not m[3] or (date.fromisoformat(m[3]) - j).days > 45) for m in f.get('mandats', []))


def constitution(F, A, rec, V, lois, ecrire):
    D = annexe(rec, 'constit', 'decisions')
    if not D: return
    P, tot, vus, annulees = [], defaultdict(Counter), Counter(), []
    for num, nat, quand, titre, so, url, qui, duree in D:
        if nat in ('AN', 'SEN', 'D', 'I'):
            tot[quand[:4]][so.split(' - ')[0]] += 1
            if re.match('annulation', so, re.I): annulees.append((quand, titre, so, url, num))
            if not qui or not UTILES.search(so): continue
            L = A.get(norm(qui), [])
            if len(L) != 1: continue
            f = F[L[0]]; dep, circ = lieu(titre)
            if nat in ('AN', 'SEN') and not (dep and meme_siege(f, dep, circ, quand, nat)): continue
            if not re.match('non', so, re.I) and siege_garde(f, quand): vus['écarté, homonyme'] += 1; print('   homonyme écarté :', f['n'], quand, titre); continue
            f.setdefault('cc', []).append([quand, nat, titre, so, url, duree, num]); P.append([L[0], f['n'], quand, nat, so, duree, url, titre]); vus[so] += 1
    # élection annulée : la décision ne nomme personne dans ce qu'elle décide. L'élu est celui dont le mandat s'arrête à cette date, au même siège, pour ce motif.
    for quand, titre, so, url, num in annulees:
        dep, circ = lieu(titre); j = date.fromisoformat(quand)
        C = {id for id, f in F.items() if f['t'] == 'personne' for m in f.get('mandats', []) if m[3] and re.search('annul', m[4] or '', re.I) and m[1] and norm(m[1].split(',')[0]) == dep and abs((date.fromisoformat(m[3]) - j).days) <= 20}
        id = next(iter(C)) if len(C) == 1 else None
        if id and not any(c[4] == url for c in F[id].get('cc', [])): F[id].setdefault('cc', []).append([quand, 'AN', titre, 'Annulation', url, None, num]); P.append([id, F[id]['n'], quand, 'AN', 'Annulation', None, url, titre]); vus['Annulation'] += 1
    # lois contrôlées, reliées au dernier vote de l'Assemblée quand le titre et la date concordent
    LL = [(norm(re.sub(r'^(?:Projet|Proposition) de ', '', l[1])), l[0], l[4][-1][0], l[4][-1][1]) for l in lois(V) if l[4]]; DC = []
    for num, nat, quand, titre, so, url, qui, duree in D:
        if nat != 'DC' or not re.match(r'Loi|Résolution|Traité|Accord', titre): continue
        t = norm(titre); v = None
        if titre.startswith('Loi') and quand >= '2017':
            C = [x for x in LL if (x[0].startswith(t[:90]) or t.startswith(x[0][:90])) and 0 <= (date.fromisoformat(quand) - date.fromisoformat(x[3])).days <= 150]
            if len(C) == 1: v = f'{C[0][1]}-{C[0][2]}'
        DC.append([num, quand, propre(titre), so, url, v])
    ecrire('constitution.json', {'lois': DC, 'elus': sorted(P, key=lambda x: x[2], reverse=True), 'annees': {a: dict(c) for a, c in sorted(tot.items())}})
    print('Conseil constitutionnel :', len(DC), 'textes, dont', sum(1 for d in DC if d[5]), 'reliés à un vote ;', len(P), 'décisions rattachées à des élus', dict(vus))


# ---------- aides à la presse ----------
def presse(F, rec, nommer, ecrire):
    T = annexe(rec, 'presse', 'aides')
    if not T: return
    cle = lambda s: re.sub(r'^(?:le|la|les|l) ', '', norm(re.sub(r'\([^)]*\)|\.fr\b|\.com\b', '', re.split(r' ?/ | - |, ', s)[0]))); M = defaultdict(list)
    for id, f in F.items():
        if f['t'] == 'media' and re.match('Presse|Site', f.get('s') or ''): M[cle(f['n'])].append(id)  # jamais une radio ou une télévision du même nom
    lignes, n, der = [], 0, max(l[0] for L in T.values() for l in L)
    for nom, L in T.items():
        ids = M.get(cle(nom), []); id = ids[0] if len(ids) == 1 else None; joli = nommer(nom)
        if id: F[id].setdefault('aidp', []).extend(L); n += 1
        lignes.append([id, F[id]['n'] if id else joli, [[l[0], l[1]] for l in L], next((nommer(l[4].upper()) for l in L if l[4]), None), next((l[2] for l in L if l[0] == der), []), next((l[3] for l in L if l[0] == der), None)])
    for f in F.values():
        if 'aidp' in f:
            S = defaultdict(lambda: [0, Counter()])
            for an, v, postes, ex, g in f['aidp']: S[an][0] += v; S[an][1].update(dict(postes))
            f['aidp'] = [[an, v[0], v[1].most_common()] for an, v in sorted(S.items(), reverse=True)]
    val = lambda x: next((v for a, v in x[2] if a == der), 0); G = defaultdict(lambda: [0, 0])
    for x in lignes:
        if val(x): g = G[x[3] or 'Groupe non indiqué']; g[0] += val(x); g[1] += 1
    ans, nt = Counter(), Counter()
    for x in lignes:
        for a, v in x[2]: ans[a] += v; nt[a] += 1
    ecrire('aides-presse.json', {'der': der, 'annees': [[a, v, nt[a]] for a, v in sorted(ans.items())], 'titres': sorted(lignes, key=lambda x: (-val(x), -sum(v for _, v in x[2]), norm(x[1]))), 'groupes': sorted(([g, *v] for g, v in G.items()), key=lambda x: -x[1])[:60]})
    print('aides à la presse :', len(lignes), 'titres,', n, 'rattachés à un média ; dernière année', der)


# ---------- subventions de l'État et cabinets de conseil ----------
def associations(F, rec, nommer, ecrire):
    X = annexe(rec, 'associations').get('annees')
    if not X: return
    der, n = max(X), 0; prog = lambda L: [[PROGRAMMES.get(k, f'Programme budgétaire {k}'), v] for k, v in L]
    for an in sorted(X, reverse=True):
        for s, (nom, v, P, c) in X[an]['A'].items():
            id = f'siren-{s}'
            if id in F and v > 0: F[id].setdefault('sub', []).append([an, v, prog(P), c]); n += 1
    L = sorted(X[der]['A'].items(), key=lambda x: -x[1][1])[:400]
    ecrire('subventions.json', {'der': der, 'annees': [[a, x['total'], x['n'], len(x['A'])] for a, x in sorted(X.items())], 'L': [[f'siren-{s}' if f'siren-{s}' in F else None, nommer(F[f'siren-{s}']['n']) if f'siren-{s}' in F else nommer(nom), v, prog(P)[:3], [[a, X[a]['A'][s][1]] for a in sorted(X) if s in X[a]['A']], s] for s, (nom, v, P, c) in L if v > 0],
                                'lobby': sorted(([id, nommer(f['n']), f['sub'][0][1], f.get('nact') or 0, f['sub'][0][2][:2]] for id, f in F.items() if f['t'] == 'representant' and f.get('sub') and f['sub'][0][0] == der), key=lambda x: -x[2])[:300]})
    print('subventions de l’État :', {a: len(x['A']) for a, x in X.items()}, 'organismes,', n, 'montants posés sur des fiches')


def conseil(F, rec, nommer, ecrire):
    C = annexe(rec, 'conseil', 'cabinets'); L = []
    for s, (n, g) in C.items():
        f = F.get(f'siren-{s}')
        if not f: continue
        f['cab'] = g; m = f.get('marches') or {}
        L.append([f['id'] if 'id' in f else f'siren-{s}', n, g, m.get('n', 0), m.get('cadres', 0), [[nommer(a[1].upper()), a[2]] for a in m.get('acheteurs', []) if a[1]][:6], m.get('ans', []), (m.get('derniers') or [])[:3], f.get('nact') or 0])
    if L: ecrire('conseil.json', sorted(L, key=lambda x: norm(x[1])))
    print('cabinets de conseil :', len(L), 'dont', sum(1 for x in L if x[3]), 'avec des marchés publics')


# ---------- pouvoirs sans vote ordinaire ----------
def exception(rec, ecrire):
    X = annexe(rec, 'exception', 'exception')
    if not X: return
    A = Counter(o[1][:4] for o in X['ordonnances']); R = Counter(o[1][:4] for o in X['ordonnances'] if o[5])
    ecrire('exception.json', {**X, 'ordonnances': X['ordonnances'][:400], 'n': len(X['ordonnances']), 'annees': [[a, A[a], R[a]] for a in sorted(A)]})
    print('ordonnances :', len(X['ordonnances']), '; dissolutions :', len(X['dissolutions']))
