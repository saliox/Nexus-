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
def verif():
    U = ['https://www.brut.media/fr/articles/municipales-la-victoire-du-rn-a-montargis-annulee-par-la-justice', 'https://www.politis.fr/articles/2026/09/le-rn-defait-a-montargis/', 'https://www.maire-info.com/article.php?id=31129', 'https://info.fr/tag/doxing/', 'https://disclose.ngo/fr/article/travail-force-en-chine-decathlon-reconnait-ses-defaillances-en-toute-discretion', 'https://disclose.ngo/fr/article/decathlon-profite-du-travail-force-des-ouighours-en-chine', 'https://disclose.ngo/fr/article/decathlon-la-fabrique-des-forcats-du-textile-au-bangladesh', 'https://disclose.ngo/fr/article/pfas-dans-lagriculture-ces-usines-qui-epandent-leurs-dechets-toxiques-dans-les-champs', 'https://disclose.ngo/fr/article/des-lycees-francais-envoient-leurs-eleves-aider-larmee-en-israel', 'https://disclose.ngo/fr/article/arcelormittal-le-charbon-qui-arrive-a-dunkerque-provoque-des-ravages-au-mozambique', 'https://www.franceinfo.fr/elections/municipales/le-conseil-d-etat-annule-l-election-municipale-de-vars-dans-les-hautes-alpes-a-cause-d-un-deepfake_8318343.html']
    return tenter({u: (lambda u=u: art(u, 14000)) for u in U})


def lancer(g):
    t = time.time()
    try: S[g.__name__] = g()
    except Exception as e:
        import traceback; S[g.__name__] = f'{type(e).__name__} {e}' + traceback.format_exc()[-900:]
    print(g.__name__, round(time.time() - t), 's', file=sys.stderr); S[g.__name__ + '_s'] = round(time.time() - t)


with ThreadPoolExecutor(7) as x: list(x.map(lancer, P))
open('sonde.json', 'w').write('{}'); print(json.dumps(S, ensure_ascii=False, indent=1, default=str))
#
# envoi 109 1798269047
