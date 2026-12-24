"""Amendements du Sénat depuis juin 2022 : même lecture que pour l'Assemblée, mêmes règles. Base Ameli, un fichier SQL de 1,2 Go lu ligne par ligne, sans base de données."""
import io, re, tempfile, zipfile
from collections import Counter, defaultdict
from datetime import date
from hashlib import blake2b

from amendements import net, origine
from commun import Recolte, norm, propre, telecharger

URL = 'https://data.senat.fr/data/ameli/ameli.zip'
SOURCE = {'titre': 'Amendements déposés au Sénat (base Ameli)', 'editeur': 'Sénat', 'licence': 'Licence Ouverte', 'url': 'https://data.senat.fr/ameli/', 'frequence': 'hebdomadaire'}
DEBUT, FRAICHEUR, VERSION = '2022-06-22', 6, 2
ATTENDU = {'amd': 'id subid sorid irrid txtid num dis obj datdep', 'amdsen': 'amdid senid rng grpid', 'sen_ameli': 'entid mat', 'grppol_ameli': 'entid lilcou', 'ses': 'id ann', 'txt_ameli': 'id natid sesinsid sesdepid num inl', 'sor': 'id lib', 'sub': 'id lic', 'nat': 'id lib'}
ECHAP = {'n': '\n', 'r': '\r', 't': '\t', 'b': '\b', 'f': '\f', 'v': '\v'}
champ = lambda s: None if s == '\\N' else re.sub(r'\\(.)', lambda m: ECHAP.get(m[1], m[1]), s) if '\\' in s else s


# même groupe, nom changé en cours de période
NOMS = {'Union Centriste et Indépendants': 'Union Centriste', 'Communiste républicain citoyen et écologiste': 'Communiste Républicain Citoyen et Écologiste - Kanaky', "Réunion administrative des Sénateurs ne figurant sur la liste d'aucun groupe": 'Non inscrits'}


def resultat(s):
    s = re.sub(r' - vote unique$', '', propre(s) or ''); return 'Adopté' if s.startswith('Adopté') else s or None


def lignes(f):
    """(table, {colonne: valeur}) pour chaque ligne utile d'un export PostgreSQL."""
    table = pos = None; vues = set()
    for l in io.TextIOWrapper(f, 'cp1252', 'replace', newline='\n'):
        if table is None:
            if not l.startswith('COPY '): continue
            m = re.match(r'COPY (?:\w+\.)?(\w+) \(([^)]*)\)', l); table = m[1]
            if table in ATTENDU:
                cols = [c.strip(' "') for c in m[2].split(',')]
                if manque := set(ATTENDU[table].split()) - set(cols): raise ValueError(f'Colonnes disparues dans {table} : {sorted(manque)}')
                pos = {c: cols.index(c) for c in ATTENDU[table].split()}; vues.add(table)
            else: pos = None
        elif l.startswith('\\.'): table = pos = None
        elif pos:
            v = l.rstrip('\n').split('\t')
            if table == 'amd' and not (v[pos['datdep']][:2] == '20' and v[pos['datdep']] >= DEBUT): continue  # sans date de dépôt : jamais déposé
            yield table, {c: champ(v[i]) for c, i in pos.items()}
    if manque := set(ATTENDU) - vues: raise ValueError(f'Tables disparues : {sorted(manque)}')


def adresse(num, ses, texte):
    """L'adresse publique, sans son début. La commission et la séance ont chacune leur dossier."""
    if not (num and ses and texte): return None
    n, texte = re.sub(r'\s*rect\..*$', '', num.strip()).replace(' ', '_'), texte.split()[0]
    return f"s/{'commissions/' if n.startswith('COM') else ''}{ses}-{int(ses) + 1}/{texte}/Amdt_{n}.html" if re.fullmatch(r'[\w-]+', n) and re.fullmatch(r'[\w-]+', texte) else None


def lire(f):
    A, S, T = {}, {}, defaultdict(dict)
    for t, x in lignes(f):
        if t == 'amd':
            ex, d = net(x['obj'] or ''), norm(net(x['dis'] or ''))
            A[x['id']] = [x['subid'], x['sorid'], x['txtid'], x['num'], x['datdep'][:10], blake2b(d.encode(), digest_size=8).hexdigest() if len(d) > 220 else None, origine(ex) if re.search(r'avec|par |propos|inspir|demande|suggest', ex, re.I) else [], bool(x['irrid'])]
        elif t == 'amdsen':
            if x['amdid'] in A and (x['amdid'] not in S or int(x['rng'] or 0) < S[x['amdid']][0]): S[x['amdid']] = (int(x['rng'] or 0), x['senid'], x['grpid'])
        else: T[t][x['entid' if 'entid' in x else 'id']] = x
    G = {k: (lambda n: n[:1].upper() + n[1:])(re.sub(r'^groupe (?:du |des |de la )?', '', propre(g['lilcou']), flags=re.I)) for k, g in T['grppol_ameli'].items()}
    groupe = lambda g: 'Sénat : ' + NOMS.get(G[g], G[g]) if G.get(g) else None
    D, L, I, dos = defaultdict(lambda: [0, 0, 0]), [], defaultdict(list), {}
    for id, (sub, sor, txt, num, quand, h, O, irr) in A.items():
        if id not in S: continue  # amendement du gouvernement ou d'une commission
        qui = (T['sen_ameli'].get(S[id][1]) or {}).get('mat')
        if not qui: continue
        g, x = groupe(S[id][2]), T['txt_ameli'].get(txt) or {}; ses = (T['ses'].get(x.get('sesinsid') or x.get('sesdepid')) or {}).get('ann'); sort = resultat((T['sor'].get(sor) or {}).get('lib')) or ('Irrecevable' if irr else None)
        art, u = propre((T['sub'].get(sub) or {}).get('lic'))[:40], adresse(num, ses, x.get('num')); d = D[qui]; d[0] += 1; d[1] += sort == 'Adopté'
        nat = propre((T['nat'].get(x.get('natid')) or {}).get('lib')); titre = re.sub(r'^(Projet|Proposition) de loi (?=pro(?:jet|position) de )', '', propre(f"{nat} {propre(x.get('inl'))}"), flags=re.I)[:200] if x else ''
        if h: I[h].append([qui, g, sort, txt, art, u, quand])
        if O: d[2] += 1; L.append([id, quand, qui, g, txt, art, sort, u, O[0][0], [o[1] for o in O]]); dos[txt] = titre
        T['titres'][txt] = titre
    R = []
    for h, X in I.items():
        G = Counter({x[0]: x[1] for x in X}.values())
        if len([g for g in G if g]) >= 3: X.sort(key=lambda x: x[6]); R.append([h, len({x[0] for x in X}), G.most_common(), X[0][3:], Counter(x[2] for x in X).most_common(6), sorted({x[0] for x in X})])
    R.sort(key=lambda s: (-len(s[2]), -s[1])); R = R[:400]
    for s in R: dos[s[3][0]] = T['titres'][s[3][0]]
    return {'n': len(A), 'deputes': dict(sorted(D.items())), 'origines': sorted(L, key=lambda l: (l[1], l[0])), 'identiques': R, 'dossiers': dos}


def collecter(cache=None):
    r = Recolte()
    if not cache or cache.get('version') != VERSION or (date.today() - date.fromisoformat(cache['le'])).days >= FRAICHEUR:
        with tempfile.TemporaryFile() as f:
            f.write(telecharger(URL, delai=400, essais=3)); f.seek(0); z = zipfile.ZipFile(f)
            with z.open(next(i for i in z.infolist() if i.filename.endswith('.sql'))) as g: X = lire(g)
        if X['n'] < 30000 or len(X['deputes']) < 300: raise ValueError(f"Volume anormal : {X['n']} amendements, {len(X['deputes'])} sénateurs")
        cache = {'version': VERSION, 'le': date.today().isoformat(), 'X': X}
    r.annexes['cache'] = cache; X = cache['X']
    r.notes.append(f"{X['n']} amendements lus depuis le 22 juin 2022, dont {len(X['origines'])} qui nomment leur origine")
    return r
