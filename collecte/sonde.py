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


def essayer(nom, *args):
    import importlib; t = time.time(); m = importlib.import_module(nom); r = m.collecter(*args); return r.notes, round(time.time() - t), r.annexes


def tete(u, n=700, delai=60):
    from urllib.request import Request, urlopen
    with urlopen(Request(u, headers=UA), timeout=delai) as r: return [r.status, r.headers.get('Content-Type'), r.headers.get('Content-Length'), texte(r.read(n))]


@essai
def argent_ue():
    out = {}
    for a in (2024, 2025): out[str(a)] = tenter({str(a): lambda: tete(f'https://ec.europa.eu/budget/financial-transparency-system/download/{a}_FTS_dataset_en.xlsx', 60)})
    out['page'] = tenter({'p': lambda: re.findall(r'href="([^"]*(?:FTS|download)[^"]*)"', texte(telecharger('https://ec.europa.eu/budget/financial-transparency-system/analysis.html', essais=1, delai=40)))[:20]})
    out['cordis'] = tenter({'c': lambda: tete('https://cordis.europa.eu/data/cordis-HORIZONprojects-csv.zip', 60)})
    out['tam'] = tenter({'t': lambda: tete('https://webgate.ec.europa.eu/competition/transparency/public?lang=fr', 1500)})
    return out


@essai
def economie():
    out = {}
    for q in ('depenses fiscales', 'plf 2027', 'plf 2026 depenses', 'budget general mission', 'niches', 'comptes communes', 'ofgl'):
        out[q] = tenter({q: lambda: [[d['dataset_id'], d['metas']['default']['title'], d['metas']['default']['records_count'], d['metas']['default']['modified'][:10]] for d in json.loads(telecharger('https://data.economie.gouv.fr/api/explore/v2.1/catalog/datasets?limit=14&where=' + urllib.parse.quote(f'search("{q}")'), essais=2, delai=40))['results']]})[q]
    out['ofgl'] = tenter({'o': lambda: [[d['dataset_id'], d['metas']['default']['title'], d['metas']['default']['records_count']] for d in json.loads(telecharger('https://data.ofgl.fr/api/explore/v2.1/catalog/datasets?limit=40', essais=2, delai=40))['results']]})
    return out


@essai
def ges():
    return {q: tenter({q: lambda: [[d['id'], d.get('title'), d.get('count'), (d.get('updatedAt') or '')[:10], [c['key'] for c in d.get('schema', [])][:40]] for d in json.loads(telecharger('https://data.ademe.fr/data-fair/api/v1/datasets?size=8&select=id,title,count,updatedAt,schema&q=' + urllib.parse.quote(q), essais=2, delai=40))['results']]})[q] for q in ('bilan ges', 'emissions gaz effet de serre entreprises')}


@essai
def cour_comptes():
    out = {}
    for u in ('https://www.ccomptes.fr/fr/publications', 'https://www.ccomptes.fr/fr/rechercher-publications', 'https://www.ccomptes.fr/fr/publications?f%5B0%5D=institution%3A98', 'https://www.ccomptes.fr/sitemap.xml'):
        out[u] = tenter({u: lambda: tete(u, 1500)})[u]
    out['data.gouv'] = tenter({'d': lambda: [[d['title'], d['page'], [[r['title'], r['format'], r['url']] for r in d['resources'][:3]]] for d in json.loads(telecharger('https://www.data.gouv.fr/api/1/datasets/?q=cour%20des%20comptes%20rapports%20publications&page_size=12', essais=2, delai=40))['data']]})
    return out


@essai
def senat_questions():
    return {u: tenter({u: lambda: tete(u, 900)})[u] for u in ('https://data.senat.fr/data/questions/questions.csv', 'https://data.senat.fr/data/questions/questions.zip', 'https://data.senat.fr/les-questions/', 'https://data.senat.fr/data/questions/questions_theme.csv')}


@essai
def jeux():
    out = {}
    for q in ('elections europeennes resultats departement', 'operations cofinancees fonds europeens 2021-2027 beneficiaires', 'dons partis politiques prets', 'cabinets ministeriels', 'hautes remunerations', 'logement social communes SRU', 'ruptures de stock medicaments', 'exportations armement', 'delits environnement controles', 'jaune budgetaire subventions operateurs etat', 'niches fiscales', 'participations de l etat entreprises', 'sanctions administratives travail detache', 'controle nitrates pesticides eau potable'):
        out[q] = tenter({q: lambda: [[d['title'][:110], d['id'], (d.get('organization') or {}).get('name'), (d.get('last_update') or '')[:10], len(d['resources'])] for d in json.loads(telecharger('https://www.data.gouv.fr/api/1/datasets/?page_size=7&q=' + urllib.parse.quote(q), essais=2, delai=40))['data']]})[q]
    return out


def lancer(g):
    t = time.time()
    try: S[g.__name__] = g()
    except Exception as e: S[g.__name__] = f'{type(e).__name__} {e}'
    print(g.__name__, round(time.time() - t), 's', file=sys.stderr)


with ThreadPoolExecutor(7) as x: list(x.map(lancer, P))
open('sonde.json', 'w').write('{}'); print(json.dumps(S, ensure_ascii=False, indent=1))
