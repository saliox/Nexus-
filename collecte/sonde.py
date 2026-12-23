"""Sonde : regarde la structure réelle des sources avant d'écrire un collecteur. Lancée à la main, ne publie rien."""
import io, json, re, tarfile, time, urllib.parse, zipfile
from collections import Counter
from urllib.request import Request, urlopen
from commun import UA, telecharger, texte
S = {}


def essai(nom):
    def d(f):
        t = time.time()
        try: S[nom] = f()
        except Exception as x: S[nom] = f'ÉCHEC {type(x).__name__} {x}'
        S[nom + ' (s)'] = round(time.time() - t)
    return d


def gouv(q, n=6):
    d = json.loads(texte(telecharger('https://www.data.gouv.fr/api/1/datasets/?page_size=%d&q=%s' % (n, q))))
    return [[x['title'][:110], x['id'], (x.get('organization') or {}).get('name'), x['last_modified'][:10], [[r['title'][:60], r['format'], r.get('filesize'), r['url'][-110:]] for r in x['resources'][:7]]] for x in d['data']]


@essai('constit')
def _():
    import random, constit as K
    from commun import propre
    from html import unescape
    random.seed(5); b = telecharger(K.B + 'Freemium_constit_global_20261108-140000.tar.gz', delai=400); t = tarfile.open(fileobj=io.BytesIO(b)); X = []; C = Counter()
    for m in t:
        if not m.name.endswith('.xml'): continue
        x = t.extractfile(m).read().decode('utf-8', 'replace'); d = K.lire(x)
        if not d or d[1] not in ('AN', 'SEN', 'D') or not re.search('nélig|chéance|nnulation', d[4]): continue
        C[(d[1], d[4][:30], bool(d[6]), bool(d[7]))] += 1; X.append(d + [K.dispositif(propre(unescape(re.sub(r'<[^>]+>', ' ', x[x.find('<CONTENU'):]))))[:330]])
    muets = [d for d in X if not d[6] and 'nélig' in d[4]]; vus = [d for d in X if re.search('ROUSSEAU|Rousseau|LAUSSUCQ|Laussucq|BAR.GES|Pradi|MARGUERITTE|Polutele|POLUTELE|MARAIS|Vojetta|VOJETTA|DESCROZAILLE|SIMIAN', str(d))]
    return {'compte': [[*k, v] for k, v in C.most_common()], 'muets': random.sample(muets, min(25, len(muets))), 'connus': vus, 'hasard': random.sample(X, 25), 'noms': sorted({d[6] for d in X if d[6] and len(d[6]) > 32})[:40]}


print(json.dumps(S, ensure_ascii=False, indent=1))
