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



EC = 'https://data.economie.gouv.fr/api/explore/v2.1/catalog/datasets'


def ods(base, q, n=40):
    x = j(base + '?limit=%d&where=%s' % (n, Q('search("%s")' % q)))
    return [[d['dataset_id'], d['metas']['default'].get('title'), d['metas']['default'].get('records_count')] for d in x['results']]


def serie(ids, d='1950'):
    b = telecharger('https://bdm.insee.fr/series/sdmx/data/SERIES_BDM/%s?startPeriod=%s' % (ids, d), delai=60).decode()
    return [[m[0], m[1], re.findall(r'TIME_PERIOD="([^"]+)" OBS_VALUE="([^"]+)"', m[2])[:3], len(re.findall('TIME_PERIOD=', m[2])), re.findall(r'TIME_PERIOD="([^"]+)" OBS_VALUE="([^"]+)"', m[2])[-1:]] for m in re.findall(r'<Series IDBANK="([^"]+)".*?TITLE_FR="([^"]+)"[^>]*>(.*?)</Series>', b, re.S)]


def flux(f, motif, n=60):
    b = telecharger('https://bdm.insee.fr/series/sdmx/data/%s?lastNObservations=1' % f, delai=90).decode()
    return [[a, t, o] for a, t, o in re.findall(r'<Series IDBANK="([^"]+)".*?TITLE_FR="([^"]+)"[^>]*>\\s*<Obs TIME_PERIOD="([^"]+)"', b, re.S) if re.search(motif, t, re.I)][:n]


@essai
def recherche():
    return tenter({q: (lambda q=q: [[x[0], x[1], x[2], x[3], x[4][:4]] for x in dg(q, 5)]) for q in ('SRU logement social', 'inventaire SRU', 'aide publique développement', 'Filosofi', 'pollution installations rejets', 'IREP', 'résultats européennes 2024', 'législatives 1958', 'cabinets ministériels', 'eau potable', 'comptes de campagne', 'haut fonctionnaire', 'conventions fiscales', 'Légion d honneur promotions', 'sanctions délais de paiement', 'travail illégal condamnations', 'exportations d armement', 'déclarations domaniales', 'logements ministres', 'marchés publics sans concurrence')})


@essai
def probite():
    B = 'https://data.economie.gouv.fr/api/explore/v2.1/catalog/datasets/'
    f = lambda d: (lambda x: [len(x), x[:3], x[-2:], {k: Counter(str(l.get(k)) for l in x).most_common(14) for k in list(x[0])[:14]}])(j(B + d + '/exports/json'))
    return tenter({'police': lambda: f('ssmsi-afa-atteintes-a-la-probite0'), 'ressort': lambda: f('afa-atteintes-a-la-probite-dans-les-decisions-de-justice-par-ressort-2021-2025'), 'national': lambda: f('atteintes-a-la-probite-dans-les-decisions-de-justice-donnees-nationales-agregees-2021-2025')})


@essai
def budget():
    return tenter({q: (lambda q=q: ods(EC, q)) for q in ('plf 2027', 'dépenses fiscales', 'AFA', 'cabinets', 'contrôle fiscal', 'exécution budget', 'crédit impôt recherche', 'participations de l Etat')})


@essai
def insee():
    return tenter({'chomage': lambda: flux('CHOMAGE-TRIM-NATIONAL', 'ensemble'), 'dette': lambda: flux('DETTE-TRIM-APU-2020', 'point de PIB'), 'prix': lambda: flux('IPC-2025', 'annuel.*ensemble des m|ensemble hors tabac.*annuel', 20), 'pauvrete': lambda: flux('ODD-ERADICATION-PAUVRETE', 'taux de pauvret', 20), 'deficit14': lambda: flux('CNA-2014-DETTE-APU', 'point|%|PIB', 30), 'deficit10': lambda: flux('CNA-2010-DETTE-APU', 'point|%|PIB', 30), 'pib': lambda: flux('CNA-2020-PIB', 'produit int', 20)})


@essai
def ofgl():
    B = 'https://data.ofgl.fr/api/explore/v2.1/catalog/datasets'
    g = lambda d: j(B + '/' + d + '/records?limit=100&group_by=agregat&select=' + Q('agregat,count(*) as n'))['results']
    return tenter({'cat': lambda: [[d['dataset_id'], d['metas']['default'].get('title'), d['metas']['default'].get('records_count')] for d in j(B + '?limit=100')['results']], 'dep': lambda: g('ofgl-base-departements-consolidee'), 'reg': lambda: g('ofgl-base-regions-consolidee'), 'ans': lambda: j(B + '/ofgl-base-departements-consolidee/records?limit=30&group_by=exer&select=' + Q('exer,count(*) as n'))['results']})


def lancer(g):
    t = time.time()
    try: S[g.__name__] = g()
    except Exception as e: S[g.__name__] = f'{type(e).__name__} {e}'
    print(g.__name__, round(time.time() - t), 's', file=sys.stderr)


with ThreadPoolExecutor(7) as x: list(x.map(lancer, P))
open('sonde.json', 'w').write('{}'); print(json.dumps(S, ensure_ascii=False, indent=1))
