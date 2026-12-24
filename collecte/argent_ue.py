"""Argent du budget européen versé à des organisations françaises : système de transparence financière de la Commission. Un fichier par an. Les particuliers ne sont pas repris."""
import io, re, zipfile
import xml.etree.ElementTree as ET
from collections import Counter
from datetime import date

from commun import Recolte, frais, propre, telecharger

B = 'https://ec.europa.eu/budget/financial-transparency-system/'
SOURCE = {'titre': 'Système de transparence financière', 'editeur': 'Commission européenne', 'licence': 'CC BY 4.0', 'url': B + 'index.html', 'frequence': 'une fois par an'}
VERSION, JOURS, PREMIERE = 1, 30, 2020
COLS = {'nom': r'^name of beneficiary', 'reg': r'^main registration number', 'tva': r'^vat number', 'pays': r'^beneficiary country', 'eur': r'^beneficiary.s contracted amount', 'objet': r'^subject of grant', 'service': r'^responsible department', 'prog': r'^programme name', 'type': r'^beneficiary type', 'publie': r'^publication date', 'asso': r'^non-governmental'}


def luhn(s):
    """Clé de contrôle d'un numéro SIREN : évite de prendre un autre numéro à neuf chiffres pour un SIREN."""
    t = sum(sum(divmod(int(c) * (1 + i % 2), 10)) for i, c in enumerate(reversed(s))); return t % 10 == 0


def siren(tva, reg):
    for x, m in ((re.sub(r'\W', '', tva or ''), r'FR\w\w(\d{9})'), (re.sub(r'\D', '', reg or ''), r'(\d{9})(?:\d{5})?')):
        if (k := re.fullmatch(m, x)) and luhn(k[1]): return k[1]


def lignes(b):
    """Lit la feuille ligne par ligne : le fichier décompressé dépasse 100 Mo."""
    z = zipfile.ZipFile(io.BytesIO(b)); T = []
    for _, x in ET.iterparse(z.open('xl/sharedStrings.xml')):
        if x.tag.endswith('}si'): T.append(''.join(t.text or '' for t in x.iter() if t.tag.endswith('}t'))); x.clear()
    f = next(n for n in z.namelist() if n.startswith('xl/worksheets/sheet')); racine = None
    for e, x in ET.iterparse(z.open(f), events=('start', 'end')):
        if e == 'start':
            if x.tag.endswith('}sheetData'): racine = x
            continue
        if not x.tag.endswith('}row'): continue
        l, attendu = [], 0
        for c in x:
            r = re.match(r'[A-Z]+', c.get('r') or ''); k = attendu
            if r:
                k = 0
                for o in r[0]: k = k * 26 + ord(o) - 64
                k -= 1
            l += [''] * (k - len(l)); v = next((t for t in c if t.tag.endswith('}v')), None); w = v.text if v is not None else ''.join(t.text or '' for t in c.iter() if t.tag.endswith('}t')); l.append(T[int(w)] if c.get('t') == 's' and w else w or ''); attendu = len(l)
        yield l
        if racine is not None: racine.clear()


def annee(L):
    """{siren: [nom, type, euros, engagements, [[euros, objet, programme, service], …]]}, total français, total sans numéro reconnu, par programme."""
    T = [propre(c) for c in next(L)]; K = {}
    for k, m in COLS.items():
        i = next((i for i, c in enumerate(T) if re.match(m, c, re.I)), None)
        if i is None and k not in ('asso', 'type', 'publie'): raise ValueError(f'colonne absente : {k}')
        K[k] = i
    g = lambda l, k: propre(l[K[k]]) if K[k] is not None and K[k] < len(l) else ''; S, P, tot, sans, n, publie = {}, Counter(), 0, 0, 0, ''
    for l in L:
        if g(l, 'pays') != 'France': continue
        try: v = float(g(l, 'eur').replace(',', ''))
        except ValueError: continue
        if v <= 0: continue
        tot += v; n += 1; P[g(l, 'prog') or 'Not indicated'] += v; publie = publie or g(l, 'publie')
        if re.search(r'natural person|individual', g(l, 'type'), re.I): sans += v; continue
        s = siren(g(l, 'tva'), g(l, 'reg'))
        if not s: sans += v; continue
        x = S.setdefault(s, [g(l, 'nom'), g(l, 'type'), 0, 0, []]); x[2] += v; x[3] += 1; x[4].append([round(v), re.sub(r'^\d{6,}\s*-\s*', '', g(l, 'objet'))[:170], g(l, 'prog')[:110], g(l, 'service')[:90]])
    for x in S.values(): x[2] = round(x[2]); x[4] = sorted(x[4], key=lambda y: -y[0])[:5]
    return {'S': S, 'tot': round(tot), 'sans': round(sans), 'n': n, 'P': {k: round(v) for k, v in P.most_common(40)}, 'publie': publie}


def collecter(cache=None):
    r = Recolte(); ici = date.today().year
    A = cache['A'] if cache and cache.get('version') == VERSION else {}
    if not (cache and frais(cache, VERSION, JOURS)):
        for an in range(PREMIERE, ici):
            if str(an) in A and an < ici - 2: continue  # les anciennes années ne changent presque plus
            try: A[str(an)] = annee(lignes(telecharger(f'{B}download/{an}_FTS_dataset_en.xlsx', delai=180)))
            except Exception as e:
                r.notes.append(f'{an} : {type(e).__name__} {e}'[:120])
        if len(A) < 2: raise ValueError(f'{len(A)} années lues')
        cache = {'version': VERSION, 'le': date.today().isoformat(), 'A': A}
    r.annexes['cache'] = cache; r.notes.append(' ; '.join(f"{a} : {len(x['S'])} organisations" for a, x in sorted(cache['A'].items()))); return r
