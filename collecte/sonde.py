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

PAGES = ['https://la1ere.franceinfo.fr/reunion/emplois-fictifs-didier-robert-condamne-a-deux-ans-de-prison-avec-sursis-et-sept-ans-d-ineligibilite-1768238.html', 'https://www.linfo.re/la-reunion/faits-divers/justice-didier-robert-condamne-a-2-ans-de-prison-avec-sursis-et-7-ans-d-ineligibilite', 'https://www.koafe.info/index.php/2026/12/17/emplois-fictifs-a-la-region-didier-robert-condamne-a-sept-ans-dineligibilite/',
    'https://www.francemag.fr/article/4401/sebastien-delogu-condamne-deux-ans-de-prison-avec-sursis-et-un-an-d-ineligibilite-pour-le-depute-lfi', 'https://entrevue.fr/politique/sebastien-delogu-condamne-a-deux-ans-de-prison-avec-sursis-et-un-an/', 'https://jss.fr/post/etampes-franck-marlin-et-son-adjoint-relaxes-au-benefice-du-doute', 'https://kohenavocats.com/franck-marlin-etampes-detournement-fonds-publics-ineligibilite-jugement-17-novembre/',
    'https://kohenavocats.com/damien-abad-mis-en-examen-tentative-viol-president-agglomeration-instruction-2026/', 'https://www.universalis.fr/evenement/14-novembre-2001-relaxe-de-robert-hue-dans-l-affaire-du-financement-du-p-c-f/', 'https://france3-regions.franceinfo.fr/hauts-de-france/2015/06/12/carlton-dsk-le-jugement-pour-les-13-prevenus-745601.html', 'https://www.france24.com/fr/20150612-affaire-proces-carlton-lille-dsk-relaxe-accusation-proxenetisme-aggrave', 'https://jss.fr/post/tag/franck-marlin']


@essai
def pages():
    with ThreadPoolExecutor(5) as X: return dict(X.map(lambda h: (h, lu(h)), PAGES))


def fichiers(i): return [[r['title'], r['format'], r['url']] for r in j(f'https://www.data.gouv.fr/api/1/datasets/{i}/')['resources']]


@essai
def votes():
    out = {}
    for i, m in (('62581fdf02e05e365ea227a1', r'subcom.*txt'), ('626a86215fb310e32b48b137', r'subcom.*txt'), ('6682d0c255dcda5df20b1d90', r'communes?\.csv'), ('668b4092826ddcf70e9e62cd', r'communes?\.csv')):
        L = fichiers(i); out[i] = [x[0] for x in L]; u = next((x[2] for x in L if re.search(m, x[0])), None)
        if u: b = telecharger(u, delai=200); t = b.decode('latin-1' if b'\xe9' in b[:4000] else 'utf-8', 'replace').split('\n'); out[i] = [u, t[0][:900], t[1][:900], next((l[:1500] for l in t if 'Falaise' in l), ''), len(t)]
    return out


@essai
def europeennes():
    x = j('https://www.data.gouv.fr/api/1/datasets/?page_size=20&organization=534fff91a3a7292c64a77f02&q=' + Q('élections européennes')); return [[d['title'], d['id'], [r['title'] for r in d['resources']][:9]] for d in x['data']]


@essai
def depenses():
    x = j('https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/gov_10a_exp?format=JSON&lang=fr&geo=FR&sector=S13&na_item=TE&unit=MIO_EUR&sinceTimePeriod=2024'); return [x['label'], x['id'], x['size'], x['dimension']['cofog99']['category']['label'], x['dimension']['time']['category']['index'], x['value']]


@essai
def prisons():
    return tenter({'ej': lambda: liens('https://www.justice.gouv.fr/documentation/etudes-et-statistiques', 'écrou|détenu|prison'), 'dg': lambda: dg('écrou', 5), 'dg2': lambda: dg('population détenue', 5)})


def lancer(g):
    t = time.time()
    try: S[g.__name__] = g()
    except Exception as e: S[g.__name__] = f'{type(e).__name__} {e}'
    print(g.__name__, round(time.time() - t), 's', file=sys.stderr)


with ThreadPoolExecutor(7) as x: list(x.map(lancer, P))
open('sonde.json', 'w').write('{}'); print(json.dumps(S, ensure_ascii=False, indent=1, default=str))
