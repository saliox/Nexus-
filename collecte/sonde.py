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


@essai
def jeux():
    return tenter({'route': lambda: rs('53698f4ca3a729239d2036df', '(carac|usager).*20(0[5-9]|1\d|2\d)'), 'fibre': lambda: rs('547d8d7ac751df405d090fcb'), 'mci': lambda: rs('5e836644ca07c8558d91a6fc', 'commune|comm'), 'artif': lambda: rs('6a01b9280dd2d45907e5fc61'), 'ope10': lambda: rs('6aff8f9f691a726ea34282ce'), 'mef10': lambda: rs('67884f043b74bb8c78133b70'), 'int10': lambda: rs('615bff9d37ed2400bdee8aa1'), 'cult10': lambda: rs('5ed720621bca55ea7d179ef6'), 'edu10': lambda: rs('5f0d2ddd9878699fefd05ffd'),
      'dix': lambda: [[d['title'], (d.get('organization') or {}).get('name'), d['last_update'][:10], d['id']] for q in ('dix plus hautes rémunérations', 'dix rémunérations les plus élevées', '10 plus hautes rémunérations') for d in (j('https://www.data.gouv.fr/api/1/datasets/?page_size=20&q=' + Q(q)).get('data') or [])],
      'has': lambda: [[d['title'], d['last_update'][:10], d['id']] for d in j('https://www.data.gouv.fr/api/1/datasets/?page_size=60&organization=534fff7ba3a7292c64a77e15')['data']],
      'lovac': lambda: csvt('https://static.data.gouv.fr/resources/logements-vacants-du-parc-prive-en-france-et-par-commune-departement-region/20260625-163627/lovac-opendata-communes26.csv', 900),
      'ehpad': lambda: rs('5fc113baffccb502d3fe204e'), 'finess': lambda: rs('53699569a3a729239d2046eb')})


@essai
def prison():
    import importlib.util, sys
    b = telecharger('https://www.justice.gouv.fr/sites/default/files/2026-11/statistique_etablissements_personnes_ecrouees_01112026.xlsx', delai=90)
    sys.path.insert(0, 'collecte')
    from tableur import Classeur
    w = Classeur(b); return {n: [[str(c)[:40] for c in l[:16]] for l in list(w.lignes(n))[:14]] for n in w.noms()}


@essai
def carbu():
    B = 'https://data.economie.gouv.fr/api/explore/v2.1/catalog/datasets/'
    return tenter({'flux': lambda: j(B + 'prix-des-carburants-en-france-flux-instantane-v2/records?limit=2'), 'exp': lambda: csvt(B + 'prix-des-carburants-en-france-flux-instantane-v2/exports/csv?limit=3', 2500), 'quot': lambda: j(B + 'prix-carburants-quotidien/records?limit=2'), 'hist': lambda: [[d['dataset_id'], d['metas']['default']['title'], d['metas']['default'].get('modified')] for d in j(B + '?limit=60&where=' + Q('search("carburants")'))['results']]})


@essai
def hygiene():
    B = 'https://dgal.opendatasoft.com/api/explore/v2.1/catalog/datasets/export_alimconfiance/'
    return tenter({'r': lambda: j(B + 'records?limit=2'), 'act': lambda: j(B + 'records?select=app_libelle_activite_etablissement,count(*)&group_by=app_libelle_activite_etablissement&limit=60'), 'dates': lambda: j(B + 'records?select=min(date_inspection),max(date_inspection),count(*)&limit=1'), 'types': lambda: j(B + 'records?select=synthese_eval_sanit,count(*)&group_by=synthese_eval_sanit&limit=20')})


@essai
def trains():
    B = 'https://ressources.data.sncf.com/api/explore/v2.1/catalog/datasets/'
    return {k: j(B + k + '/records?limit=2&order_by=' + Q('date desc')) for k in ('regularite-mensuelle-ter', 'regularite-mensuelle-intercites', 'regularite-mensuelle-tgv-aqst', 'ponctualite-mensuelle-transilien', 'reglarite-mensuelle-tgv-nationale')}


@essai
def euro():
    B = 'https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/'
    def dim(k, q=''):
        x = j(B + k + '?format=JSON&lang=FR&geo=FR&sinceTimePeriod=2024' + q); return [x['label'], x.get('updated'), x['id'], x['size'], {d: list(x['dimension'][d]['category']['label'].items())[:26] for d in x['id'] if d not in ('citizen', 'c_birth')}]
    return tenter({k: (lambda k=k: dim(k)) for k in ('migr_resfirst', 'migr_asyappctza', 'migr_asydcfsta', 'migr_eiord', 'migr_eirtn', 'migr_acq', 'migr_pop3ctb', 'migr_pop1ctz', 'migr_imm1ctz', 'hsw_n2_02', 'hsw_n2_01')})


@essai
def articles():
    N = {'cnews': 'https://www.franceinfo.fr/economie/medias/la-chaine-cnews-ecope-de-deux-amendes-d-un-total-de-650-000-euros-pour-des-sequences-sur-la-guerre-en-ukraine-et-sur-gaza_8328966.html'}
    U = []
    for r, m in (('politique/elections/municipales/', "annul|Conseil d'|tribunal|ingérence|fraude|irrégul"), ('economie/medias/', 'Fedorova|CNews.*amende|amendes'), ('societe/justice/', 'maire|député|sénat|ministre|président|parti|condamn')):
        for p in ('', '2.html', '3.html'):
            try: x = texte(telecharger('https://www.franceinfo.fr/' + r + p, essais=1, delai=50))
            except Exception: break
            for u, y in re.findall(r'(?s)<a\b[^>]*href="([^"]+_\d{6,8}\.html)"[^>]*>(.*?)</a>', x):
                y = propre(html.unescape(re.sub('<[^>]+>', ' ', y))); u = urllib.parse.urljoin('https://www.franceinfo.fr/', u)
                if len(y) > 25 and re.search(m, y, re.I) and u not in [z[0] for z in U]: U.append([u, y[:170]])
            time.sleep(1.3)
    o = {}
    for u, y in [z for z in U if re.search("municipales|Fedorova|CNews", z[1])][:22]:
        try: o[u] = art(u, 5000)
        except Exception as e: o[u] = repr(e)[:80]
        time.sleep(1.3)
    return {'liste': U, 'lus': o}


@essai
def club():
    U = ['https://www.leclubdesjuristes.com/en-bref/violences-policieres-de-noisiel-ouverture-du-proces-de-trois-policiers-19071/', 'https://www.franceinfo.fr/faits-divers/police/violences-policieres/', 'https://www.mediacites.fr/', 'https://splann.org/', 'https://disclose.ngo/fr/articles']
    return {u: art(u, 5000) for u in U[:1]}


def lancer(g):
    t = time.time()
    try: S[g.__name__] = g()
    except Exception as e:
        import traceback; S[g.__name__] = f'{type(e).__name__} {e}' + traceback.format_exc()[-900:]
    print(g.__name__, round(time.time() - t), 's', file=sys.stderr); S[g.__name__ + '_s'] = round(time.time() - t)


with ThreadPoolExecutor(7) as x: list(x.map(lancer, P))
open('sonde.json', 'w').write('{}'); print(json.dumps(S, ensure_ascii=False, indent=1, default=str))
#
# envoi 104 1798268189
