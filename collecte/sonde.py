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


def ids(base):
    x = []
    for d in range(0, 900, 100):
        L = j(base + '?limit=100&offset=%d&select=dataset_id' % d)['results']; x += [r['dataset_id'] for r in L]
        if len(L) < 100: break
    return x


def ech(base, id, n=2, **k):
    r = j(base + '/' + id + '/records?limit=%d' % n + ''.join('&%s=%s' % (a, Q(b)) for a, b in k.items())); return [r['total_count'], r['results']]


E = 'https://data.economie.gouv.fr/api/explore/v2.1/catalog/datasets'
D = 'https://data.education.gouv.fr/api/explore/v2.1/catalog/datasets'


@essai
def plf():
    L = ids(E); R = [i for i in L if re.search('plf-?20?2[4567]|plf2[4567]|2026|2027|fiscales|cabinet', i)]
    return [R, tenter({i: (lambda i=i: ech(E, i, 1)) for i in R if re.search('2027|2026|depenses_fiscales|remun', i)})]


@essai
def melodi():
    L = {d['identifier']: d for d in j('https://api.insee.fr/melodi/catalog/all')}
    return {k: json.dumps(L[k], ensure_ascii=False)[:2600] for k in ('DS_BPE', 'DS_FILOSOFI_CC', 'DS_POPULATIONS_HISTORIQUES', 'DS_RP_EMPLOI_LR_PRINC')}


@essai
def ecoles():
    return tenter({i: (lambda i=i: ech(D, i, 2)) for i in ('fr-en-ips_ecoles_v2', 'fr-en-ips_colleges', 'fr-en-ips_lycees', 'fr-en-indicateurs-valeur-ajoutee-colleges', 'fr-en-indicateurs-de-resultat-des-lycees-gt_v2', 'fr-en-ecoles-effectifs-nb_classes')})


@essai
def dvf():
    return tenter({q: (lambda q=q: dg(q, 5)) for q in ('DVF statistiques', 'demandes de valeurs foncières statistiques', 'indicateurs immobiliers communes', 'écrouées établissement mensuelle')})


@essai
def prisons():
    d = j('https://www.data.gouv.fr/api/1/datasets/6af08dbbd098ad5b525346cb/'); return [[r['title'], r['format'], r['url'][-120:]] for r in d['resources']][:120]


@essai
def infractions():
    t = texte(telecharger('https://ec.europa.eu/implementing-eu-law/search-infringement-decisions/', delai=60)); J = re.findall(r'src="([^"]+\.js)"', t); out = []
    for u in J:
        b = texte(telecharger(urllib.parse.urljoin('https://ec.europa.eu/implementing-eu-law/search-infringement-decisions/', u), delai=60)); out.append([u, len(b), sorted(set(re.findall(r'"(/?[a-zA-Z0-9_./-]*(?:api|rest|service|infring)[a-zA-Z0-9_./?=-]*)"', b)))[:60], re.findall(r'https?://[a-z0-9.-]*europa\.eu[^"\'` ]*', b)[:30]])
    return out


@essai
def patrimoine():
    b = telecharger('https://www.hatvp.fr/livraison/opendata/liste.csv', delai=90).decode('utf-8', 'replace'); L = [l for l in csv.DictReader(io.StringIO(b), delimiter=';') if l['type_mandat'] in ('gouvernement', 'president', 'autre') and l['type_document'].startswith('dsp')]
    u = 'https://www.hatvp.fr/livraison/dossiers/'; f = [l for l in L if l['open_data']]
    return [[[l['nom'], l['qualite'], l['type_document'], l['date_publication'], l['date_depot'], l['statut_publication'], l['open_data']] for l in L], tenter({'x': lambda: texte(telecharger(u + f[0]['open_data'], delai=60))[:9000]})]


@essai
def barometre():
    return tenter({u: (lambda u=u: tete(u)) for u in ('https://www.assemblee-nationale.fr/dyn/barometre-application-des-lois', 'https://www.assemblee-nationale.fr/dyn/17/barometre', 'https://www2.assemblee-nationale.fr/decouvrir-l-assemblee/barometre-de-l-application-des-lois', 'https://www.data.gouv.fr/api/1/datasets/?q=application+des+lois&page_size=5')})


def tete(u, n=1500):
    r = urlopen(Request(u, headers=UA), timeout=60); return [r.status, r.geturl(), propre(re.sub('<[^>]+>', ' ', r.read(200000).decode('utf-8', 'replace')))[:n]]


def lancer(g):
    t = time.time()
    try: S[g.__name__] = g()
    except Exception as e:
        import traceback; S[g.__name__] = f'{type(e).__name__} {e}' + traceback.format_exc()[-900:]
    print(g.__name__, round(time.time() - t), 's', file=sys.stderr); S[g.__name__ + '_s'] = round(time.time() - t)


with ThreadPoolExecutor(7) as x: list(x.map(lancer, P))
open('sonde.json', 'w').write('{}'); print(json.dumps(S, ensure_ascii=False, indent=1, default=str))
#
