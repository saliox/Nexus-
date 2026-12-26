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
def ods(base, q, n=8):
    x = j('https://%s/api/explore/v2.1/catalog/datasets?limit=%d&where=%s' % (base, n, Q('search("%s")' % q))); return [[d['dataset_id'], d['metas']['default'].get('title'), d['metas']['default'].get('modified', '')[:10], d['metas']['default'].get('records_count'), [f['name'] for f in d['fields']][:30]] for d in x['results']]
def rec(base, ds, n=2, plus=''):
    return j('https://%s/api/explore/v2.1/catalog/datasets/%s/records?limit=%d%s' % (base, ds, n, plus))['results']



def art(h, n=6500):
    time.sleep(1.25 if 'franceinfo' in h else .4)
    try:
        b = telecharger(h, essais=1, delai=60)
        if b[:4] == b'%PDF' or b'%PDF' in b[:20]: return lu(h)
        if b[:2] == b'\x1f\x8b': b = gzip.decompress(b)
        t = re.sub(r'(?s)<(script|style|nav|footer|aside|svg)\b.*?</\1>', ' ', texte(b)); i = t.find('<h1'); t = t[max(i, 0):]; x = ' | '.join(x for x in (propre(html.unescape(re.sub('<[^>]+>', ' ', x))) for x in re.findall(r'(?s)<(?:p|h1|h2|li|time)\b[^>]*>(.*?)</(?:p|h1|h2|li|time)>', t)) if len(x) > 9)
        d = re.search(r'"datePublished"\s*:\s*"([^"]+)', texte(b)); x = x.split('Vous pouvez désormais privilégier')[0]; return (d.group(1) if d else '?') + ' ' + x[:n]
    except Exception as e: return repr(e)[:120]



def rs(i, m=None):
    d = j('https://www.data.gouv.fr/api/1/datasets/%s/' % i); return [d['title'], d['last_update'][:10], [[r['title'][:110], r['url'], (r.get('created_at') or '')[:10], (r.get('description') or '')[:140]] for r in d['resources'] if not m or re.search(m, r['title'] + r['url'], re.I)][:40]]


def csvt(u, n=1500, lu_=9000):
    with urlopen(Request(u, headers=UA), timeout=60) as r: b = r.read(lu_)
    if b[:2] == b'\x1f\x8b':
        import zlib; b = zlib.decompressobj(31).decompress(b)
    return b[:n].decode('utf-8', 'replace')



def mod(n):
    import importlib, sys
    sys.path.insert(0, 'collecte'); return importlib.import_module(n)


@essai
def entetes():
    B = 'https://static.data.gouv.fr/resources/'
    return tenter({'arcep': lambda: csvt('https://data.arcep.fr/fixe/maconnexioninternet/statistiques/last/commune/commune_techno.csv', 900), 'arcep2': lambda: csvt('https://data.arcep.fr/fixe/maconnexioninternet/statistiques/last/commune/commune.csv', 600), 'arcep3': lambda: csvt('https://data.arcep.fr/fixe/maconnexioninternet/statistiques/last/commune/commune_debit_filaire.csv', 600),
      'finess': lambda: csvt(B + 'finess-extraction-du-fichier-des-etablissements/20260512-091308/etalab-cs1100502-stock-20260512-0339.csv', 1300), 'lovac': lambda: [csvt([x for x in rs('61816c6e23197bb34835228e')[2] if x[0].startswith('Lovac_opendata_Communes')][0][1], 700), [x[:2] for x in rs('61816c6e23197bb34835228e')[2]]], 'conso': lambda: csvt(B + 'consommation-despaces-naturels-agricoles-et-forestiers-du-1er-janvier-2011-au-1er-janvier-2025/20260724-142909/conso-com.csv', 4200, 12000)[1500:],
      'interieur10': lambda: csvt(B + 'dix-plus-hautes-remunerations-brutes-du-ministere-de-linterieur/20240717-115926/dgafp-l2019-828-art-37-somme-des-10-plus-hautes-remunerations-2018-2023-pour-publication.csv', 900), 'ope': lambda: csvt('https://data.economie.gouv.fr/api/explore/v2.1/catalog/datasets/plf-2027-pap-operateurs-les-10-plus-hautes-remunerations/exports/csv?use_labels=true', 3000)[-900:]})


@essai
def essais_():
    def un(n, f):
        d = time.time(); r = mod(n).collecter() if n == 'carburants' else mod(n).collecter(None); return [r.notes, round(time.time() - d), f(r)]
    return tenter({'carburants': lambda: un('carburants', lambda r: [r.annexes['M']['fr'], r.annexes['M'].get('14'), r.annexes['C'].get('14258'), r.annexes['C'].get('61006')]), 'hygiene': lambda: un('hygiene', lambda r: [r.annexes['cache']['F'], r.annexes['cache']['C'].get('14258'), list(r.annexes['cache']['K'].items())[:4], sum(map(len, r.annexes['cache']['K'].values()))]),
      'trains': lambda: un('trains', lambda r: [r.annexes['cache']['ter'][0]['Normandie'], r.annexes['cache']['ter'][1], r.annexes['cache']['tgv'][0][''], r.annexes['cache']['ic'][0][''], list(r.annexes['cache']['tgv'][0])[:12], list(r.annexes['cache']['idf'].items())[:2]]), 'immigration': lambda: un('immigration', lambda r: r.annexes['cache']), 'prisons_lieux': lambda: un('prisons_lieux', lambda r: [r.annexes['cache']['L'][:6], r.annexes['cache']['suite'][-3:], [x for x in r.annexes['cache']['L'] if 'ARGENTAN' in x[1] or 'CAEN' in x[1]]]),
      'prix': lambda: un('prix', lambda r: [r.annexes['cache']['mois'], {c: v[:4] + v[-2:] for c, v in r.annexes['cache']['S'].items()}])})


def lancer(g):
    t = time.time()
    try: S[g.__name__] = g()
    except Exception as e:
        import traceback; S[g.__name__] = f'{type(e).__name__} {e}' + traceback.format_exc()[-900:]
    print(g.__name__, round(time.time() - t), 's', file=sys.stderr); S[g.__name__ + '_s'] = round(time.time() - t)


with ThreadPoolExecutor(7) as x: list(x.map(lancer, P))
open('sonde.json', 'w').write('{}'); print(json.dumps(S, ensure_ascii=False, indent=1, default=str))
#
# envoi 107 1798268690
