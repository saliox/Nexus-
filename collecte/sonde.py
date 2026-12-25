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
def jeux():
    return tenter({q: (lambda q=q: dg(q, 4)) for q in ('statistiques DVF prix commune', 'base permanente des équipements', 'Filosofi revenus communes', 'catastrophes naturelles GASPAR', 'installations classées ICPE', 'registre émissions polluantes IREP',
        'densité carcérale établissements pénitentiaires', 'application des lois décrets', 'dépenses fiscales PLF 2026', 'jaune cabinets ministériels', 'accessibilité potentielle localisée médecins', 'accidents industriels ARIA', 'fermetures de classes écoles', 'temps d attente urgences', 'comptes de campagne européennes 2024', 'indemnités des élus', 'frais de représentation ministres')})


@essai
def economie():
    x = []
    for d in range(0, 700, 100):
        L = j('https://data.economie.gouv.fr/api/explore/v2.1/catalog/datasets?limit=100&offset=%d&select=dataset_id' % d)['results']; x += [r['dataset_id'] for r in L]
        if len(L) < 100: break
    return [len(x), [i for i in x if re.search('plf|fiscal|jaune|budget|cabinet|mission|niche|credit', i)]]


@essai
def education():
    x = []
    for d in range(0, 400, 100):
        L = j('https://data.education.gouv.fr/api/explore/v2.1/catalog/datasets?limit=100&offset=%d&select=dataset_id' % d)['results']; x += [r['dataset_id'] for r in L]
        if len(L) < 100: break
    return x


@essai
def melodi():
    L = j('https://api.insee.fr/melodi/catalog/all'); T = [[d.get('identifier'), str(d.get('title'))[:160]] for d in L]
    return [len(T), [x for x in T if re.search('FILOSOFI|BPE|POPULATION|REVENU|EQUIP|PAUVR', str(x), re.I)][:40]]


def tete(u, n=1500):
    r = urlopen(Request(u, headers=UA), timeout=60); return [r.status, dict(r.headers).get('Content-Length'), dict(r.headers).get('Content-Type'), r.read(n).decode('utf-8', 'replace') if n else '']


@essai
def georisques():
    return tenter({'gaspar': lambda: tete('https://files.georisques.fr/GASPAR/gaspar.zip', 0), 'irep23': lambda: tete('https://files.georisques.fr/irep/2023.zip', 0), 'irep24': lambda: tete('https://files.georisques.fr/irep/2024.zip', 0),
        'icpe': lambda: tete('https://www.georisques.gouv.fr/api/v1/installations_classees?code_insee=14258&page=1&page_size=3', 2500), 'page': lambda: liens('https://www.georisques.gouv.fr/donnees/bases-de-donnees', 'zip|csv|base')})


@essai
def hudoc():
    q = 'contentsitename:ECHR AND (NOT (doctype=PR OR doctype=HFCOMOLD OR doctype=HECOMOLD)) AND (respondent="FRA") AND (documentcollectionid2:"JUDGMENTS") AND (languageisocode:"FRE")'
    u = 'https://hudoc.echr.coe.int/app/query/results?query=%s&select=itemid,docname,appno,article,conclusion,importance,judgementdate,kpdate,violation,nonviolation&sort=kpdate%%20Descending&start=0&length=5' % Q(q)
    return j(u)


@essai
def infractions():
    return tenter({'a': lambda: tete('https://ec.europa.eu/implementing-eu-law/search-infringement-decisions/?lang_code=fr&langCode=FR&country=FR', 1500), 'b': lambda: tete('https://ec.europa.eu/atwork/applying-eu-law/infringements-proceedings/infringement_decisions/?lang_code=fr', 1500)})


@essai
def senat_():
    t = texte(telecharger('https://data.senat.fr/', essais=1, delai=60)); return [re.findall(r'href="([^"]+)"', t)[:80], tenter({'a': lambda: liens('https://data.senat.fr/dosleg/', 'csv|zip|appli'), 'b': lambda: liens('https://www.senat.fr/application-des-lois/', 'appli|loi')})]


@essai
def hatvp():
    b = telecharger('https://www.hatvp.fr/livraison/opendata/liste.csv', delai=90).decode('utf-8', 'replace'); L = list(csv.DictReader(io.StringIO(b), delimiter=';'))
    return [list(L[0]), Counter((l.get('type_document'), l.get('type_mandat')) for l in L).most_common(40), [l for l in L if l.get('type_document') in ('dsp', 'dspm', 'dspfm')][:3]]


@essai
def prisons():
    return tenter({'a': lambda: liens('https://www.justice.gouv.fr/documentation/etudes-et-statistiques', 'écrou|prison|pénitent'), 'b': lambda: dg('personnes écrouées et détenues', 5)})


def lancer(g):
    t = time.time()
    try: S[g.__name__] = g()
    except Exception as e:
        import traceback; S[g.__name__] = f'{type(e).__name__} {e}' + traceback.format_exc()[-900:]
    print(g.__name__, round(time.time() - t), 's', file=sys.stderr); S[g.__name__ + '_s'] = round(time.time() - t)


with ThreadPoolExecutor(7) as x: list(x.map(lancer, P))
open('sonde.json', 'w').write('{}'); print(json.dumps(S, ensure_ascii=False, indent=1, default=str))
#
