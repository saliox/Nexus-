"""Noms écrits tout en capitales dans les registres : rendus lisibles, accents compris. Les sigles restent en capitales.

La casse et les accents ne sont pas devinés : ils viennent des mots déjà écrits normalement dans les autres données du site.
Le nom du registre ne sert à l'identification qu'avant ce passage, qui ne change aucun identifiant."""
import re
import unicodedata
from collections import Counter, defaultdict

PETITS = set('de des du et la les le l d en pour par sur aux au a à ou un une dans sous sans avec chez entre'.split())
FORMES = {'gmbh': 'GmbH', 'ltd': 'Ltd', 'inc': 'Inc', 'llc': 'LLC', 'plc': 'plc', 'cie': 'Cie', 'ets': 'Ets', 'ste': 'Sté', 'soc': 'Soc.', 'assoc': 'Assoc.', 'fed': 'Féd.', 'dep': 'dép.', 'nat': 'nat.', 'ctre': 'Centre'}
SIGLES = set('sa sas sasu sarl snc eurl sci scop scic gie epic epa semop spl sem sca selarl ag bv nv spa ab ong pme tpe eti chu chru cci epci'.split())
ANGLAIS = set('of and the for with in'.split())
MOT = re.compile(r"[^\W_]+")
nu = lambda s: ''.join(c for c in unicodedata.normalize('NFD', s.lower()) if unicodedata.category(c) != 'Mn')


def apprendre(textes):
    """Compte chaque forme d'un mot dans des textes en casse normale."""
    V = defaultdict(Counter)
    for t in textes:
        if not t or t == t.upper(): continue
        for m in MOT.findall(t):
            if len(m) > 1 and not m.isdigit(): V[nu(m)][m if m == m.upper() else m.lower()] += 1
    D = {}
    for k, c in V.items():
        haut = sum(n for m, n in c.items() if m == m.upper()); n = sum(c.values())
        if haut * 2 > n: D[k] = None if n > 1 else ''  # sigle
        else: D[k] = max(((n, m) for m, n in c.items() if m != m.upper()))[1]
    return D


def lisible(nom, D):
    if len(nom) < 4 or nom != nom.upper() or not re.search(r'[^\W\d_]{3}', nom): return nom
    nom = re.sub(r'\bCTRE NAT\b', 'CENTRE NATIONAL', nom); nom = re.sub(r"\b([LD]) (?=[AEIOUYHÀÂÉÈÊÎÔ]\w)", r"\1'", nom)
    mots = MOT.findall(nom); anglais = len(mots) > 2 and any(nu(m) in ('of', 'and', 'the') for m in mots[1:])
    def un(m):
        x = m.group(0); k = nu(x); apres, avant = nom[m.end():m.end() + 1], nom[max(0, m.start() - 1):m.start()]
        if any(c.isdigit() for c in x) or apres == '.' and len(x) == 1 or avant == '.' and len(x) == 1: return x
        if k == 's' and avant in ("'", '’'): return 's'
        if k == 'a' and m.start() and apres == ' ' and avant == ' ': return 'à'
        if k in PETITS and (m.start() or apres in ("'", '’')) and not (len(mots) == 1): return x.lower() if m.start() else x
        if not m.start() and k in ('le', 'la', 'les', 'un', 'une', 'des', 'du') and len(mots) > 1: return x[0] + x[1:].lower()
        if anglais and k in ANGLAIS: return k if m.start() else k.capitalize()
        if k in SIGLES: return x
        if k in FORMES: return FORMES[k]
        if len(x) < 3: return x
        v = D.get(k, '')
        if v is None: return x
        if not v and (len(x) < 4 or not re.search('[AEIOUYÀÂÉÈÊÎÔÛ]', x)): return x
        w = k if anglais else v or x.lower()  # « AMERICAN CHAMBER OF COMMERCE » ne prend pas les accents du français
        return w[0].upper() + w[1:]
    return MOT.sub(un, nom)


def appliquer(F, D):
    n = 0
    for f in F.values():
        if f['t'] in ('decision', 'sondage'): continue
        for cle in ('n',):
            x = lisible(f[cle], D)
            if x != f[cle]: f[cle] = x; n += 1
        if f.get('al'): f['al'] = [a for a in dict.fromkeys(lisible(a, D) for a in f['al']) if a != f['n']]
    return n


def ministre(s):
    """« Ministre, Ministère de la santé » : la même chose dite une seule fois."""
    s = re.sub(r"^(Garde des sceaux, ministre de la justice), Minist.*$", r'\1', s)
    if m := re.match(r"^((?:Ministre|Secrétaire d['’][ÉE]tat)[^,]*), (?:Ministère|Secrétariat d['’][ÉE]tat)[^,]* auprès .*?, (chargée? .*)$", s): return f'{m[1]}, {m[2]}'
    if m := re.match(r'^(Ministre déléguée?), Ministère délégué (auprès .*)$', s): return f'{m[1]} {m[2]}'
    if m := re.match(r"^(Ministre(?: d['’][ÉE]tat)?), Ministère (d.*)$", s): return f'{m[1]} {m[2]}' if m[1] == 'Ministre' else f'{m[1]}, ministre {m[2]}'
    return s
