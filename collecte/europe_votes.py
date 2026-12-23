"""Votes nominatifs des eurodéputés élus en France sur les textes principaux, depuis 2019. Données HowTheyVote.eu, d'après le Parlement européen."""
import csv, gzip, io, json, os, time
from collections import defaultdict
from datetime import date
from urllib.request import Request, urlopen

from commun import UA, Recolte, propre, telecharger, texte

B = 'https://github.com/HowTheyVote/data/releases/latest/download/'
SOURCE = {'titre': 'Votes par appel nominal au Parlement européen', 'editeur': 'HowTheyVote.eu, d’après le Parlement européen', 'licence': 'ODbL 1.0', 'url': 'https://howtheyvote.eu/', 'frequence': 'hebdomadaire'}
CODES, FRAICHEUR, TITRES = {'FOR': 'p', 'AGAINST': 'c', 'ABSTENTION': 'a', 'DID_NOT_VOTE': 'n'}, 6, 350


def principaux(t):
    """Textes entiers seulement : les votes sur amendements et paragraphes sont écartés."""
    out = []
    for l in csv.DictReader(io.StringIO(t)):
        if l['is_main'] != 'True' or not l['display_title']: continue
        out.append([int(l['id']), l['timestamp'][:10], propre(l['display_title'])[:300], l['reference'], 1 if l['result'] == 'ADOPTED' else 0, int(l['count_for'] or 0), int(l['count_against'] or 0), int(l['count_abstention'] or 0), l['timestamp'][11:16]])
    return sorted(out, key=lambda x: (x[1], x[8], x[0]))


def positions(lignes, rang):
    """Rubans des élus français et décompte par parti national."""
    V, P = defaultdict(dict), defaultdict(lambda: defaultdict(lambda: [0, 0, 0, 0]))
    for l in lignes:
        if ',FRA,' not in l: continue
        c = l.rstrip('\r\n').split(',')
        if (i := rang.get(c[0])) is None: continue
        k = CODES.get(c[2], '.'); V['pe-' + c[1]][i] = k
        if k != '.': P[c[6]][i]['pcan'.index(k)] += 1
    n = len(rang)
    return {m: ''.join(d.get(i, '.') for i in range(n)) for m, d in V.items()}, {p: {i: x for i, x in d.items()} for p, d in P.items()}


def ident(ref):
    """A9-0048/2019 devient A-9-2019-0048, l'identifiant du Parlement européen."""
    import re
    m = re.fullmatch(r'(A|B|RC-B|C)(\d+)-(\d+)/(\d{4})', ref or ''); return f"{'RC' if m[1] == 'RC-B' else m[1]}-{m[2]}-{m[4]}-{m[3]}" if m else None


def titre_fr(ref):
    d = json.loads(telecharger(f'https://data.europarl.europa.eu/api/v2/plenary-documents/{ident(ref)}?format=application%2Fld%2Bjson&language=fr', essais=1, accept='application/ld+json', delai=40))['data'][0]
    t = d.get('title_dcterms') or {}; return propre(t.get('fr') if isinstance(t, dict) else '') or None


def collecter(cache=None):
    r, cache = Recolte(), dict(cache or {}); T = cache.setdefault('titres', {})
    if not cache.get('votes') or (date.today() - date.fromisoformat(cache['le'])).days >= FRAICHEUR:
        L = principaux(gzip.decompress(telecharger(B + 'votes.csv.gz')).decode()); rang = {str(v[0]): i for i, v in enumerate(L)}
        noms = {l['id']: [propre(l['label']), l['short_label']] for l in csv.DictReader(io.StringIO(gzip.decompress(telecharger(B + 'national_parties.csv.gz')).decode())) if l['country_code'] == 'FRA'}
        with urlopen(Request(B + 'member_votes.csv.gz', headers=UA), timeout=300) as h, gzip.open(h, 'rt', encoding='utf-8') as f: V, P = positions(f, rang)
        if len(L) < 1000 or len(V) < 80: raise ValueError(f'Volume anormal : {len(L)} votes, {len(V)} élus')
        cache.update(le=date.today().isoformat(), votes=L, elus=V, partis=P, noms=noms)
    n, fin = 0, time.time() + (900 if os.environ.get('GITHUB_EVENT_NAME') == 'schedule' else 90)
    for v in reversed(cache['votes']):  # titres français officiels, par petits lots
        if n >= TITRES or time.time() > fin: break
        if v[3] in T or not ident(v[3]): continue
        n += 1; time.sleep(.62)
        try: T[v[3]] = titre_fr(v[3])
        except Exception as e: T[v[3]] = None
    r.annexes['cache'] = cache
    r.notes.append(f"{len(cache['votes'])} textes votés depuis {cache['votes'][0][1][:4]}, {len(cache['elus'])} élus en France. {sum(1 for t in T.values() if t)} titres français officiels, les autres restent en anglais.")
    return r
