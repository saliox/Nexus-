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
M = 'https://api.insee.fr/melodi/file/'


def ech(base, id, n=2, **k):
    r = j(base + '/' + id + '/records?limit=%d' % n + ''.join('&%s=%s' % (a, Q(b)) for a, b in k.items())); return [r['total_count'], r['results']]


@essai
def leximpact():
    x = j('https://www.data.gouv.fr/api/1/datasets/?q=application+des+lois&page_size=3'); out = []
    for d in x['data']:
        R = d['resources'] if isinstance(d['resources'], list) else j('https://www.data.gouv.fr/api/1/datasets/%s/' % d['id'])['resources']
        out.append([d['title'], d['id'], d['description'][:1800], [[r['title'], r['format'], r.get('filesize'), r['url'], r.get('last_modified', '')[:10]] for r in R][:12]])
    for t, _, _, R in out:
        for r in R:
            if r[1] in ('csv', 'json') and 'lex' in (t + r[3]).lower() or 'arom' in t:
                try: b = telecharger(r[3], delai=90); r.append([len(b), b[:2500].decode('utf-8', 'replace')])
                except Exception as e: r.append(repr(e)[:100])
    return out


@essai
def etat():
    return tenter({'cab': lambda: ech(E, 'jaune-personnels-des-cabinets-ministeriels1', 3), 'cabmeta': lambda: str(j(E + '/jaune-personnels-des-cabinets-ministeriels1'))[:2500], 'df': lambda: ech(E, 'plf-2024-vm-tome-2_depenses-fiscales', 3), 'rem': lambda: ech(E, 'plf-2027-pap-operateurs-les-10-plus-hautes-remunerations', 5, order_by='montant_2025_en_keur desc'),
        'bv': lambda: ech(E, 'plf-2026-budget-vert', 2, where='type_depense like "fiscale"'), 'delib': lambda: ech(E, 'deliberations-de-fiscalite-directe-locale-des-communes-2026-hors-taux', 1), 'taux': lambda: [d for d in dg('taux fiscalité directe locale communes', 5)]})


def csvzip(u, n=3):
    b = telecharger(u, delai=240); z = zipfile.ZipFile(io.BytesIO(b)); return [len(b), [[i.filename, i.file_size] for i in z.infolist()], {i.filename: z.open(i).read(1500).decode('utf-8', 'replace') for i in z.infolist()[:n]}], z


@essai
def insee_():
    out = {}
    L = {d['identifier']: d for d in j('https://api.insee.fr/melodi/catalog/all')}
    for k in ('DS_BPE', 'DS_FILOSOFI_CC', 'DS_POPULATIONS_HISTORIQUES'):
        P = [p['accessURL'] for p in L[k]['product'] if 'CSV_FR' in p['accessURL']]; out[k] = [P]
        for u in P[:1]:
            try:
                r, z = csvzip(u); out[k].append(r)
                if k == 'DS_BPE':
                    for i in z.infolist():
                        if 'metadata' in i.filename.lower(): out['types'] = [l for l in z.open(i).read().decode('utf-8', 'replace').splitlines() if 'FACILITY_TYPE' in l][:400]
                        else: out['falaise'] = [l for l in z.open(i).read().decode('utf-8', 'replace').splitlines() if '14258' in l][:120]
                else: out[k + '_f'] = [l for i in z.infolist() if 'metadata' not in i.filename.lower() for l in z.open(i).read().decode('utf-8', 'replace').splitlines() if '14258' in l][:40]
            except Exception as e: out[k].append(repr(e)[:200])
    return out


@essai
def dvf():
    b = telecharger('https://data-pipeline-open.s3.sbg.io.cloud.ovh.net/dvf/stats_whole_period.csv', delai=240).decode('utf-8', 'replace'); L = b.splitlines(); return [len(L), L[0], [l for l in L if ',14258,' in l or l.startswith('14258')][:3], Counter(l.split(',')[0] for l in L[:200000]).most_common(5), L[1:4], [l for l in L if 'commune' in l][:2], [l for l in L if 'nation' in l][:2]]


@essai
def hudoc():
    q = 'contentsitename:ECHR AND (NOT (doctype=PR OR doctype=HFCOMOLD OR doctype=HECOMOLD)) AND (respondent="FRA") AND (documentcollectionid2:"JUDGMENTS")'
    B = 'https://hudoc.echr.coe.int/app/query/results?query=%s&select=itemid,docname,appno,article,conclusion,importance,kpdate,violation,nonviolation,languageisocode,ecli,originatingbody,respondent&sort=kpdate%%20Descending&start=%d&length=%d'
    x = j(B % (Q(q), 0, 500)); y = j(B % (Q(q), 1000, 500)); R = [r['columns'] for r in x['results']]
    return [x['resultcount'], len(R), len(y['results']), y['results'][-1:], Counter(r['languageisocode'] for r in R).most_common(9), Counter(r['kpdate'][:4] for r in R).most_common(20), R[:2], sum(not r.get('ecli') for r in R)]


@essai
def ecoles():
    D = 'https://data.education.gouv.fr/api/explore/v2.1/catalog/datasets'
    return tenter({'rentrees': lambda: j(D + '/fr-en-ips_ecoles_v2/records?select=rentree_scolaire,count(*)&group_by=rentree_scolaire&limit=20')['results'], 'eff': lambda: j(D + '/fr-en-ecoles-effectifs-nb_classes/records?select=rentree_scolaire,count(*)&group_by=rentree_scolaire&limit=20')['results'], 'col': lambda: j(D + '/fr-en-indicateurs-valeur-ajoutee-colleges/records?select=session,count(*)&group_by=session&limit=20')['results'], 'lyc': lambda: j(D + '/fr-en-indicateurs-de-resultat-des-lycees-gt_v2/records?select=annee,count(*)&group_by=annee&limit=20')['results'], 'ipsc': lambda: j(D + '/fr-en-ips_colleges/records?select=rentree_scolaire,count(*)&group_by=rentree_scolaire&limit=20')['results']})


def lancer(g):
    t = time.time()
    try: S[g.__name__] = g()
    except Exception as e:
        import traceback; S[g.__name__] = f'{type(e).__name__} {e}' + traceback.format_exc()[-900:]
    print(g.__name__, round(time.time() - t), 's', file=sys.stderr); S[g.__name__ + '_s'] = round(time.time() - t)


with ThreadPoolExecutor(7) as x: list(x.map(lancer, P))
open('sonde.json', 'w').write('{}'); print(json.dumps(S, ensure_ascii=False, indent=1, default=str))
#
