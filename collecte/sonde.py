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


def tenter(d):
    out = {}
    for k, f in d.items():
        try: out[k] = f()
        except Exception as e: out[k] = repr(e)[:300]
    return out



def dg(q, n=6):
    """Jeux de data.gouv.fr : titre, producteur, dernière mise à jour, fichiers."""
    x = j('https://www.data.gouv.fr/api/1/datasets/?page_size=%d&q=%s' % (n, Q(q)))
    return [[d['title'], (d.get('organization') or {}).get('name'), d['last_update'][:10], d['id'], [[r['title'][:70], r['format'], (r.get('filesize') or 0) // 1000, r['url'][:170]] for r in (d['resources'] if isinstance(d['resources'], list) else [])[:7]]] for d in x['data']]


def bdm(ids, d='1950'):
    b = telecharger('https://bdm.insee.fr/series/sdmx/data/SERIES_BDM/%s?startPeriod=%s' % (ids, d), delai=60).decode(); return re.sub(r'\s+', ' ', b)[:2600]




import html, subprocess
EC = 'https://data.economie.gouv.fr/api/explore/v2.1/catalog/datasets/'


def lu(h):
    f = '/tmp/%d.pdf' % abs(hash(h))
    try:
        b = telecharger(h, essais=1, delai=60)
        if b[:4] == b'%PDF': open(f, 'wb').write(b); return re.sub(r'\s+', ' ', subprocess.run(['pdftotext', f, '-'], capture_output=True, text=True).stdout)[:12000]
        if b[:2] == b'\x1f\x8b': b = gzip.decompress(b)
        t = re.sub(r'(?s)<(script|style|nav|footer|aside)\b.*?</\1>', ' ', texte(b)); return ' | '.join(x for x in (propre(html.unescape(re.sub('<[^>]+>', ' ', x))) for x in re.findall(r'(?s)<(?:p|h1|h2|li)\b[^>]*>(.*?)</(?:p|h1|h2|li)>', t)) if len(x) > 55)[:6500]
    except Exception as e: return repr(e)[:120]


def liens(h, motif):
    """Résultats de la recherche d'un site : adresse et titre."""
    try: t = texte(telecharger(h, essais=1, delai=40))
    except Exception as e: return repr(e)[:100]
    L = [[u, propre(html.unescape(re.sub('<[^>]+>', ' ', x)))[:140]] for u, x in re.findall(r'(?s)<a\b[^>]*href="([^"]+)"[^>]*>(.*?)</a>', t)]
    return [x for x in L if re.search(motif, x[0] + ' ' + x[1], re.I) and len(x[1]) > 25][:7]

@essai
def pages():
    L = ['https://www.leclubdesjuristes.com/en-bref/eric-ciotti-le-parquet-de-nice-ouvre-une-enquete-pour-detournement-de-fonds-publics-lors-de-sa-campagne-pour-pour-les-legislatives-de-2022-6277/']; return {h: lu(h) for h in L}


@essai
def voisins_():
    import voisins; c = voisins.collecter(None); X = c.annexes['cache']; return [c.notes, {k: [x['an'], x['V'].get('FR'), x['V'].get('DE'), x['V'].get('EU27_2020')] for k, x in X['X'].items()}, [l for l in X['depenses']['L'] if len(l[0]) == 4]]


@essai
def delits():
    import delinquance; c = delinquance.collecter(None); X = c.annexes['cache']; return [c.notes, X['I'], X['ans'], X['A'].get('14258'), X['A'].get('76540'), {k: v.get('2025') for k, v in X['D']['14'].items()}, len(json.dumps(X))]


@essai
def eau_():
    import eau; c = eau.collecter(None); X = c.annexes['cache']; return [c.notes, {a: [x['A'].get('14258'), x['A'].get('76540'), x['A'].get('75056'), sum(v[2] > 0 for v in x['A'].values()), sum(v[1] > 0 for v in x['A'].values()), Counter(p for v in x['A'].values() for p, _ in v[3]).most_common(25)] for a, x in X['X'].items()}, len(json.dumps(X))]


@essai
def votes_():
    import vote_commune; c = vote_commune.collecter(None); X = c.annexes['cache']; return [c.notes, X['N1'], X['N2'], X['P1'].get('14258'), X['P2'].get('14258'), X['G'].get('14258'), X['G'].get('14118'), X['G'].get('97411'), len(json.dumps(X))]


def lancer(g):
    t = time.time()
    try: S[g.__name__] = g()
    except Exception as e:
        import traceback; S[g.__name__] = f'{type(e).__name__} {e}' + traceback.format_exc()[-900:]
    print(g.__name__, round(time.time() - t), 's', file=sys.stderr); S[g.__name__ + '_s'] = round(time.time() - t)


with ThreadPoolExecutor(7) as x: list(x.map(lancer, P))
open('sonde.json', 'w').write('{}'); print(json.dumps(S, ensure_ascii=False, indent=1, default=str))
#
