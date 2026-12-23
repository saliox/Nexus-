"""Rattachements des sources ajoutées au lot 3 : votes du Sénat, 49.3, voyages et cadeaux, décisions de l'Arcom, temps de parole, calendrier des votes."""
import re
from collections import Counter, defaultdict
from datetime import date, timedelta

from commun import norm, slug, titre_nom

annexe = lambda rec, nom, cle='cache': (rec.get(nom) or {'annexes': {}})['annexes'].get(cle) or {}


# ---------- calendrier des votes ----------
def calendrier(V, rec):
    """{législature: [marque de chaque scrutin]} : 1 séance ouverte à 21 h ou plus tard, 2 dernier ou avant-dernier jour de séance avant dix jours sans séance."""
    A, out = annexe(rec, 'agenda'), {}
    for leg, S in A.items():
        x = V.get(leg)
        if not x or not x.get('seances'): continue
        J = sorted({d[:10] for d in S.values()} | {s[1] for s in x['scrutins']}); fin = set()
        for i, j in enumerate(J[:-1]):
            if (date.fromisoformat(J[i + 1]) - date.fromisoformat(j)).days >= 10: fin.add(j); fin |= {J[i - 1]} if i and (date.fromisoformat(j) - date.fromisoformat(J[i - 1])).days <= 3 else set()
        out[leg] = [(1 if (S.get(q) or '')[11:13] >= '21' else 0) | (2 if s[1] in fin else 0) for q, s in zip(x['seances'], x['scrutins'])]
    return out


# ---------- Sénat ----------
def votes_senat(F, alias, rec, ecrire):
    C = annexe(rec, 'senat_votes'); S = C.get('scrutins')
    if not S: return 0
    T = {f'{an}-{n}': (t, ok) for an, L in C['titres'].items() for n, t, ok in L}
    L = sorted((k for k in S if k in T and S[k][0]), key=lambda k: (S[k][0], int(k.split('-')[1]))); n = 0
    G = {norm(f['n']).removeprefix('groupe ').removeprefix('du ').removeprefix('des '): i for i, f in F.items() if i.startswith('senat-groupe-')}; inconnus, D = Counter(), defaultdict(dict)
    for i, k in enumerate(L):
        for nom, *v in S[k][2]:
            c = re.sub(r'^groupe (?:du |des |de l |de la )?', '', norm(nom)); g = G.get(c)
            if not g:  # nom abrégé sur une page, complet sur l'autre
                P = [x for y, x in G.items() if len(c) > 5 and (y.startswith(c) or c.startswith(y))]; g = P[0] if len(P) == 1 else None
            if g: D[g][i] = [*v, 0]
            else: inconnus[nom] += 1
    for id in {m for k in L for m in S[k][1]}:
        if (i := alias.get(id, id)) in F: F[i]['vse'] = 1; n += 1; ecrire(f'votes/senat/{slug(i)}.json', ''.join(S[k][1].get(id, '.') for k in L))
    for g in D: F[g]['gse'] = 1
    ecrire('votes/senat.json', {'votes': [[k, S[k][0], T[k][0][:1].upper() + T[k][0][1:], T[k][1], f"https://www.senat.fr/scrutin-public/{k.split('-')[0]}/scr{k}.html"] for k in L], 'groupes': D})
    print('votes du Sénat :', len(L), 'textes,', n, 'sénateurs ; groupes non reconnus :', dict(inconnus.most_common(12)))
    return n


# ---------- article 49, alinéa 3 ----------
# étiquette du Premier ministre le jour de l'engagement, table écrite à la main ; fiche du parti qui porte aujourd'hui l'histoire de cette formation
PM = {'debre': ('UNR', None), 'pompidou': ('UNR', None), 'barre': ('sans étiquette', None), 'mauroy': ('Parti socialiste', 'parti socialiste'), 'fabius': ('Parti socialiste', 'parti socialiste'), 'chirac': ('RPR', 'les republicains'), 'rocard': ('Parti socialiste', 'parti socialiste'), 'cresson': ('Parti socialiste', 'parti socialiste'),
      'beregovoy': ('Parti socialiste', 'parti socialiste'), 'balladur': ('RPR', 'les republicains'), 'juppe': ('RPR', 'les republicains'), 'raffarin': ('UMP', 'les republicains'), 'villepin': ('UMP', 'les republicains'), 'valls': ('Parti socialiste', 'parti socialiste'), 'philippe': ('sans étiquette, majorité La République en marche', 'renaissance'),
      'borne': ('Renaissance', 'renaissance'), 'barnier': ('Les Républicains', 'les republicains'), 'bayrou': ('MoDem', 'mouvement democrate'), 'lecornu': ('Renaissance', 'renaissance')}


def art49(F, R, rec, ecrire):
    """[gouvernement, texte, date, motions déposées, voix requises et obtenues, censuré, fiche du gouvernement, étiquette, fiche du parti, fiche du Premier ministre]"""
    L = annexe(rec, 'art49', 'art49')
    if not L: return
    gouv = sorted(((f['debut'], i) for i, f in F.items() if i.startswith('gouv-') and f.get('debut')), reverse=True); partis = {norm(f['n']): i for i, f in F.items() if f['t'] == 'parti' and i.startswith('an-')}
    chef = {r[2]: r[0] for r in R if r[1] == 'gouvernement' and re.match(r'premi[eè]re? ministre\b(?!,? charg)', (r[5] or '').lower()) and 'aupr' not in (r[5] or '')}
    partis.setdefault('renaissance', partis.get('la republique en marche')); out = []
    for nom, texte, d, n, voix, ok in L:
        cle = next((k for k in PM if k in norm(nom).split()), None); et, parti = PM.get(cle, ('étiquette non renseignée', None))
        g = next((i for deb, i in gouv if deb <= d and cle and cle in norm(F[i]['n']).split()), None); p = partis.get(parti) if parti else None
        x = [nom, texte, d, n, voix, ok, g, et, p, chef.get(g)]; out.append(x)
        for i in dict.fromkeys(filter(None, (g, p, chef.get(g)))): F[i].setdefault('a49', []).append(len(out) - 1)
    ecrire('art49.json', out); print('49.3 :', len(out), '; sans gouvernement reconnu :', {x[0] for x in out if not x[6]}, '; sans chef :', {x[0] for x in out if not x[9]})


# ---------- voyages, cadeaux, invitations ----------
PAYS = {'etats unis d amerique': 'États-Unis', 'usa': 'États-Unis', 'etats unis': 'États-Unis', 'royaume uni': 'Royaume-Uni', 'angleterre': 'Royaume-Uni', 'grande bretagne': 'Royaume-Uni', 'emirats arabes unis': 'Émirats arabes unis', 'eau': 'Émirats arabes unis', 'arabie saoudite': 'Arabie saoudite', 'coree du sud': 'Corée du Sud', 'republique de coree': 'Corée du Sud', 'taiwan': 'Taïwan', 'republique de chine': 'Taïwan', 'chine': 'Chine',
        'egypte': 'Égypte', 'israel': 'Israël', 'territoires palestiniens': 'Palestine', 'palestine': 'Palestine', 'cisjordanie': 'Palestine', 'republique tcheque': 'Tchéquie', 'tchequie': 'Tchéquie', 'irak': 'Irak', 'kurdistan': 'Irak', 'kurdistan irakien': 'Irak', 'haut karabagh': 'Haut-Karabagh', 'haut karabakh': 'Haut-Karabagh', 'france': 'France', 'monaco': 'Monaco', 'nederland': 'Pays-Bas', 'hollande': 'Pays-Bas', 'cote d ivoire': 'Côte d’Ivoire', 'republique democratique du congo': 'République démocratique du Congo'}
VILLES = {'paris': 'France', 'versailles': 'France', 'cannes': 'France', 'marseille': 'France', 'lyon': 'France', 'bordeaux': 'France', 'nice': 'France', 'strasbourg': 'France', 'lille': 'France', 'toulouse': 'France', 'bruxelles': 'Belgique', 'londres': 'Royaume-Uni', 'berlin': 'Allemagne', 'rome': 'Italie', 'madrid': 'Espagne', 'jerusalem': 'Jérusalem', 'tel aviv': 'Israël', 'new york': 'États-Unis', 'washington': 'États-Unis', 'doha': 'Qatar', 'dubai': 'Émirats arabes unis', 'taipei': 'Taïwan', 'kiev': 'Ukraine', 'kyiv': 'Ukraine', 'geneve': 'Suisse'}


def pays(lieu):
    """Pays écrit par le déclarant. Rien n'est deviné au-delà de quelques villes sans ambiguïté."""
    m = re.search(r'\(([^)]+)\)', lieu); x = m[1] if m else re.split(r'\s+[-–]\s+|\s*:\s*', lieu)[0] if re.search(r'\s[-–]\s|:', lieu) else lieu
    n = norm(x)
    if n in PAYS: return PAYS[n]
    if n in VILLES: return VILLES[n]
    if m and (v := VILLES.get(norm(lieu.split('(')[0]))): return v
    if ',' in x and (n := norm(x.split(',')[-1])) in PAYS: return PAYS[n]
    return titre_nom(x.strip()) if x.strip() and len(x) < 40 and not re.search(r'\d', x) else None


def cadeaux(F, A, alias, rec, trouver, ecrire):
    """[personne, nom, date, type, objet, lieu, pays, dates, payeur, valeur, chambre, groupe, adresse]"""
    L, out, perdus = annexe(rec, 'cadeaux', 'cadeaux'), [], Counter()
    for q, d, genre, objet, lieu, dates, payeur, valeur, url in L or []:
        an = q.startswith('an-PA'); id = alias.get(q, q) if an else trouver(A, F, q, d, lambda f: any(m[0].startswith('Sénat') for m in f.get('mandats', [])))
        if id not in F: id = None
        if not id: perdus[q] += 1
        if an and not id: continue
        out.append([id, F[id]['n'] if id else q, d, genre, objet, lieu, pays(lieu) if lieu else None, dates, payeur, valeur, 'Assemblée' if an else 'Sénat', (F[id].get('fac') or '') if id else '', url])
    out.sort(key=lambda x: (x[2] or '', x[1]), reverse=True)
    for i, x in enumerate(out):
        if x[0]: F[x[0]].setdefault('cad', []).append([x[2], x[3], x[4], x[5], x[7], x[8], x[9], x[12]])
    if L: ecrire('cadeaux.json', out); print('cadeaux et voyages :', len(out), '; pays :', Counter(x[6] for x in out if x[3] == 'Voyage').most_common(60), '; non rattachés :', perdus.most_common(10))


# ---------- médias ----------
AILLEURS = {'franceinfo': 'france info', 'franceinfo tv': 'france info', 'france info tv': 'france info', 'canal': 'canal', 'lcp': 'la chaine parlementaire', 'lcp an': 'la chaine parlementaire', 'lcp ps': 'la chaine parlementaire', 'radio nova': 'nova', 'ici': 'france bleu', 'bfmtv': 'bfm tv'}


def medias(F, rec, ecrire):
    """Décisions de l'Arcom et temps de parole rattachés aux fiches des médias, par le nom de l'antenne."""
    M = {norm(f['n']): i for i, f in F.items() if f['t'] == 'media'}

    def fiche(nom, genre='Télévision ou radio'):
        n = norm(nom); i = M.get(n) or M.get(AILLEURS.get(n, ''))
        if not i: i = M[n] = 'media-' + slug(nom); F.setdefault(i, {'id': i, 't': 'media', 'n': nom, 's': genre, 'liens': []})
        return i
    D, P = annexe(rec, 'arcom', 'arcom'), annexe(rec, 'parole', 'parole'); L = []
    for d, genre, antenne, titre, url, plu in D or []:
        i = fiche(antenne); L.append([i, F[i]['n'], d, genre, titre[:330], url, plu]); F[i].setdefault('arc', []).append([d, genre, titre[:330], url, plu])
    if D: ecrire('arcom.json', L)
    if P:
        for k, (nom, genre, ans) in P['antennes'].items(): F[fiche(nom, genre)]['par'] = k
        ecrire('parole.json', P)
    print('Arcom :', Counter((x[1], x[3]) for x in L).most_common(40), '; antennes mesurées :', [v[0] for v in (P or {'antennes': {}})['antennes'].values()])


# ---------- sondages : ce qui change d'une vague à l'autre ----------
def vagues(tab):
    """Noms ajoutés ou retirés par rapport au sondage précédent du même institut, pour le même commanditaire, sur le même sujet."""
    avant, n = {}, 0
    for l in sorted(tab['lignes'], key=lambda t: (t[1], int(t[0]))):
        noms = {h for q in l[7] for h in q}
        if len(noms) < 5 or 'pr' not in norm(l[2])[:2]: l.append(None); continue
        cle = (l[3], norm(l[4] or '')); p = avant.get(cle); l.append(None)
        if p and l[3] and l[4] and (date.fromisoformat((l[1] + '-01')[:10]) - date.fromisoformat((p[1] + '-01')[:10])).days <= 200:
            plus, moins = sorted(noms - p[2]), sorted(p[2] - noms); l[-1] = [p[0], plus, moins, len(p[3]), len(l[7])]; n += bool(plus or moins)
        avant[cle] = (l[0], l[1], noms, l[7])
    print('sondages dont la liste de noms change :', n)
