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

E = 'https://data.economie.gouv.fr/api/explore/v2.1/catalog/datasets'
D = 'https://data.education.gouv.fr/api/explore/v2.1/catalog/datasets'


@essai
def patrimoine():
    import xml.etree.ElementTree as ET
    b = telecharger('https://www.hatvp.fr/livraison/opendata/liste.csv', delai=90).decode('utf-8', 'replace'); L = [l for l in csv.DictReader(io.StringIO(b), delimiter=';') if l['type_mandat'] == 'gouvernement' and l['type_document'] == 'dsp' and l['open_data']]
    T, ex, N = {}, {}, []
    for l in L:
        try: x = ET.fromstring(telecharger('https://www.hatvp.fr/livraison/dossiers/' + l['open_data'], delai=60))
        except Exception as e: N.append(repr(e)[:80]); continue
        for d in x:
            if not d.tag.endswith('Dto'): continue
            for i in d.findall('items/items'):
                for c in i:
                    v = (c.text or '').strip()
                    if re.fullmatch(r'-?[\d.,E]+', v) or c.tag in ('nature', 'droitReel', 'regimeJuridique', 'typeCompte', 'typeBien'): T.setdefault(d.tag, Counter())[c.tag] += 1; ex.setdefault(d.tag + '.' + c.tag, [])[:] = (ex.get(d.tag + '.' + c.tag, []) + [v])[-5:]
    return [len(L), {k: dict(v) for k, v in T.items()}, ex, N]


@essai
def lois():
    out = []
    for u in ('https://barometre.assemblee-nationale.fr/barometre_application_lois_assemblee.csv', 'https://barometre.assemblee-nationale.fr/barometre_application_mesures_assemblee.csv'):
        b = telecharger(u, delai=120).decode('utf-8-sig'); L = list(csv.DictReader(io.StringIO(b), delimiter=';')); out.append([len(L), list(L[0]), L[-2:]])
        for k in ('État', 'Loi sans échéancier', 'Législature', 'Présidence', 'Date prévue'):
            if k in L[0]: out.append([k, Counter(l[k] for l in L).most_common(25)])
        if 'État' in L[0]: out.append([l for l in L if l['État'] not in ('appliqué',)][-6:]); out.append([l for l in L if l['État'] not in ('appliqué',)][2000:2003])
    return out


@essai
def niches():
    r = j(E + '/plf-2024-vm-tome-2_depenses-fiscales/exports/json'); k = list(r[0]); N = [x for x in r if any(isinstance(x.get('empty%d' % i), (int, float)) for i in (4, 5, 6, 7, 8))]
    v = j(E + '/plf-2026-budget-vert/records?select=type_depense,count(*)&group_by=type_depense&limit=20')['results']
    return [len(r), len(N), N[:3], [x for x in r if 'empty2' in x and x['empty2'] is None][:4], v, j(E + '/plf-2026-budget-vert/records?limit=3&where=' + Q('impot_si_depense_fiscale is not null'))]


@essai
def ecoles():
    L = [i for i in (r['dataset_id'] for d in range(0, 400, 100) for r in j(D + '?limit=100&offset=%d&select=dataset_id' % d)['results']) if 'ips' in i and re.search('ecole|college|lycee', i)]
    out = {}
    for i in sorted(set(L)):
        try:
            x = j(D + '/' + i + '/records?limit=1&order_by=rentree_scolaire%20desc'); out[i] = [x['total_count'], x['results']]
        except Exception as e: out[i] = repr(e)[:90]
    out['annuaire'] = j(D + '/fr-en-annuaire-education/records?limit=1')['results']; out['pro'] = j(D + '/fr-en-indicateurs-de-resultat-des-lycees-pro_v2/records?limit=1')['results']
    return out


@essai
def melodi():
    out = {}
    for u in ('DS_FILOSOFI_CC/DS_FILOSOFI_CC_2023_CSV_FR', 'DS_BPE/DS_BPE_2025_CSV_FR'):
        z = zipfile.ZipFile(io.BytesIO(telecharger('https://api.insee.fr/melodi/file/' + u, delai=240))); n = next(i for i in z.namelist() if 'data' in i and 'meta' not in i); C, G = Counter(), []
        for l in io.TextIOWrapper(z.open(n), 'utf-8'):
            p = l.split(';'); C[p[1]] += 1
            if ('MED_SL' in l or 'PR_MD60' in l) and ('FRANCE' in p[1] or '"DEP"' in p[1]) and len(G) < 8 or p[0] == '"75056"' and len(G) < 14: G.append(l.strip())
        out[u] = [C.most_common(20), G]
    b = telecharger('https://data-pipeline-open.s3.sbg.io.cloud.ovh.net/dvf/stats_whole_period.csv', delai=240).decode(); out['dvf'] = [Counter(l.split(',')[3] for l in b.splitlines()[1:] if l.count(',') == 15), [l for l in b.splitlines() if ',nation,' in l and ',departement,' not in l][:3], [l for l in b.splitlines() if l.startswith(('75056', '69123', '67482', '97411'))][:5]]
    d = j('https://www.data.gouv.fr/api/1/datasets/64998de5926530ebcecc7b15/'); out['desc'] = d['description'][:1800]
    return out


@essai
def questions():
    import questions as M
    b = telecharger(M.B.format('17', 'ecrites', 'ecrites'), delai=200); z = zipfile.ZipFile(io.BytesIO(b)); n = [i for i in z.namelist() if i.endswith('.json')]; out = []
    for i in n[:: max(1, len(n) // 4)][:3]: out.append(json.loads(z.read(i)))
    return str(out)[:7000]


def lancer(g):
    t = time.time()
    try: S[g.__name__] = g()
    except Exception as e:
        import traceback; S[g.__name__] = f'{type(e).__name__} {e}' + traceback.format_exc()[-900:]
    print(g.__name__, round(time.time() - t), 's', file=sys.stderr); S[g.__name__ + '_s'] = round(time.time() - t)


with ThreadPoolExecutor(7) as x: list(x.map(lancer, P))
open('sonde.json', 'w').write('{}'); print(json.dumps(S, ensure_ascii=False, indent=1, default=str))
#
