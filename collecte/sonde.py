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


@essai
def recherche():
    return tenter({q: (lambda q=q: dg(q)) for q in ('élections européennes résultats 2024 communes', 'élections européennes 2019 résultats', 'logements sociaux SRU inventaire communes carencées', 'atteintes à la probité', 'aide publique au développement projets', 'dépenses fiscales PLF 2027', 'cabinets ministériels effectifs', 'revenus des communes Filosofi 2022', 'registre des émissions polluantes installations', 'élections législatives résultats candidats 1958', 'légion d honneur', 'délits routiers excès de vitesse radars', 'jurys nominations autorités administratives indépendantes', 'dons partis politiques', 'fraude fiscale statistiques', 'rémunérations élus indemnités', 'qualité de l eau potable résultats 2025', 'condamnations infractions justice')})


@essai
def insee():
    return tenter({'dette': lambda: bdm('010777608'), 'chomage': lambda: bdm('001688526', '1975'), 'recherche': lambda: re.findall(r'IDBANK="(\\d+)"[^>]*TITLE_FR="([^"]+)"', telecharger('https://bdm.insee.fr/series/sdmx/data/CNA-2020-FINANCES-PUBLIQUES?lastNObservations=1', delai=90).decode())[:60]
        , 'flux': lambda: [x for x in re.findall(r'<str:Dataflow id="([^"]+)".*?<com:Name xml:lang="fr">([^<]+)', telecharger('https://bdm.insee.fr/series/sdmx/dataflow/FR1/all', delai=60).decode(), re.S) if re.search(r'finances|dette|deficit|ch[oô]mage|prix à la conso|smic|pauvre|PIB|administrations publiques', x[1], re.I)][:60]})


@essai
def budget():
    C = 'https://data.economie.gouv.fr/api/explore/v2.1/catalog/datasets?limit=60&select=dataset_id,metas&where='
    f = lambda q: [[d['dataset_id'], d['metas']['default']['title'], d['metas']['default'].get('records_count'), (d['metas']['default'].get('modified') or '')[:10]] for d in j(C + Q(q))['results']]
    return tenter({'plf27': lambda: f('search("plf 2027")'), 'fiscales': lambda: f('search("dépenses fiscales")'), 'exec': lambda: f('search("situation mensuelle budgétaire")'), 'mission': lambda: f('search("budget de l etat mission")')})


@essai
def ofgl():
    C = 'https://data.ofgl.fr/api/explore/v2.1/catalog/datasets?limit=100&select=dataset_id,metas'
    return tenter({'cat': lambda: [[d['dataset_id'], d['metas']['default']['title'], d['metas']['default'].get('records_count')] for d in j(C)['results']],
        'reg': lambda: j('https://data.ofgl.fr/api/explore/v2.1/catalog/datasets/ofgl-base-regions-consolidee/records?limit=3&order_by=exer%20desc'), 'dep': lambda: j('https://data.ofgl.fr/api/explore/v2.1/catalog/datasets/ofgl-base-departements-consolidee/records?limit=2&order_by=exer%20desc')})


@essai
def parlement():
    return tenter({'reunions': lambda: texte(telecharger('https://www.europarl.europa.eu/meps/fr/search-meetings?countryCode=FR', delai=60).decode('utf-8', 'replace'))[:1500],
        'csv': lambda: telecharger('https://www.europarl.europa.eu/meps/fr/search-meetings/download/csv?countryCode=FR', delai=90)[:1500].decode('utf-8', 'replace'),
        'api': lambda: json.dumps(j('https://data.europarl.europa.eu/api/v2/meetings?limit=2&format=application%2Fld%2Bjson'))[:900]})


def lancer(g):
    t = time.time()
    try: S[g.__name__] = g()
    except Exception as e: S[g.__name__] = f'{type(e).__name__} {e}'
    print(g.__name__, round(time.time() - t), 's', file=sys.stderr)


with ThreadPoolExecutor(7) as x: list(x.map(lancer, P))
open('sonde.json', 'w').write('{}'); print(json.dumps(S, ensure_ascii=False, indent=1))
