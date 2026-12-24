"""Sonde : regarde une source avant d'écrire ou de modifier un collecteur. Ne publie rien."""
import csv, gzip, io, json, re, sys, time, urllib.parse, zipfile
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from urllib.request import Request, urlopen
sys.path.insert(0, 'collecte')
from commun import UA, liste, norm, propre, telecharger, texte
S, P = {}, []
Q = urllib.parse.quote


def essai(g): P.append(g); return g


def j(u, donnees=None, entetes={}):
    with urlopen(Request(u, headers={**UA, **entetes}, data=donnees), timeout=90) as r: b = r.read(); return json.loads(gzip.decompress(b) if b[:2] == b'\x1f\x8b' else b)


def tete(u, n=9000, delai=200):
    b = telecharger(u, delai=delai); return [len(b), texte(b[:n]) if b[:2] != b'PK' else 'zip', b]


def ods(base, ds, **k):
    return j(f'{base}/api/explore/v2.1/catalog/datasets/{ds}/records?' + urllib.parse.urlencode(k))


def tenter(d):
    out = {}
    for k, f in d.items():
        try: out[k] = f()
        except Exception as e: out[k] = repr(e)[:300]
    return out


def ligne_csv(b, sep=',', n=3):
    t = texte(b); L = list(csv.reader(io.StringIO(t), delimiter=sep)); return [len(L), L[:n]]


@essai
def interieur():
    """Tous les jeux électoraux du ministère de l'Intérieur."""
    out = []
    for n in range(1, 12):
        d = j(f'https://www.data.gouv.fr/api/1/datasets/?organization=534fff91a3a7292c64a77f02&page_size=100&page={n}') if n else {}
        out += [[x['id'], x['title'][:110], [[r['id'], r['url'][-90:], r.get('filesize')] for r in x['resources']][:12]] for x in d['data'] if re.search('résident|unicipal|uropé', x['title'])]
        if not d.get('next_page'): break
    return [n, out]


@essai
def organisme():
    d = j('https://www.data.gouv.fr/api/1/datasets/6682d0c255dcda5df20b1d90/'); o = d['organization']; out = [o['id'], o['name']]
    for t in ('présidentielle', 'municipales 2026', 'européennes 2024'):
        x = j(f"https://www.data.gouv.fr/api/1/datasets/?organization={o['id']}&page_size=40&q={Q(t)}"); out.append([[y['id'], y['title'][:110], [[r['url'][-100:], r.get('filesize')] for r in y['resources']][:12]] for y in x['data']])
    return out


@essai
def cada_objets():
    d = j('https://www.data.gouv.fr/api/1/datasets/avis-et-conseils-de-la-cada/'); r = next(r for r in d['resources'] if 'consolid' in r['title']); csv.field_size_limit(10**8); L = list(csv.DictReader(io.StringIO(texte(telecharger(r['url'])))))
    import random; random.seed(3); E = random.sample(L, 14)
    return {'licence': d.get('license'), 'types': Counter(x['Type'] for x in L).most_common(5), 'ans': sorted(Counter(x['Séance'][-4:] for x in L).items()), 'objet_vide': sum(not x['Objet'].strip() for x in L), 'admins': len(Counter(x['Administration'] for x in L)), 'admins3': sum(v > 2 for v in Counter(x['Administration'] for x in L).values()), 'top': Counter(x['Administration'] for x in L).most_common(30), 'sens': Counter(y.split('/')[0].strip() for x in L for y in x['Sens et motivation'].split(', ')).most_common(15), 'theme': Counter(x['Thème et sous thème'].split('/')[0].strip() for x in L).most_common(20), 'ex': [[x['Numéro de dossier'], x['Administration'], x['Séance'], x['Objet'][:300], x['Avis'][:700]] for x in E]}


@essai
def page_cada():
    out = []
    for u in ('https://cada.data.gouv.fr/20230722/', 'https://cada.data.gouv.fr/202307220/', 'https://www.cada.fr/202307220', 'https://www.cada.fr/20230722'):
        try: out.append([u, propre(re.sub('<[^>]+>', ' ', texte(telecharger(u, essais=1, delai=30))))[:200]])
        except Exception as e: out.append([u, repr(e)])
    return out


def lancer(g):
    t = time.time()
    try: S[g.__name__] = g()
    except Exception as e: S[g.__name__] = f'{type(e).__name__} {e}'
    print(g.__name__, round(time.time() - t), 's', file=sys.stderr)


with ThreadPoolExecutor(7) as x: list(x.map(lancer, P))
open('sonde.json', 'w').write('{}'); print(json.dumps(S, ensure_ascii=False, indent=1))
