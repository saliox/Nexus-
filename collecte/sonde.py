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
def env():
    import cjip_env as C, cjip as K
    L = C.conventions(texte(telecharger(C.PAGE))); R = []
    def un(x):
        cp = next((u for t, u in x['pdf'] if re.search('ommuniqu', t)), None); cv = x['pdf'][0][1]; o = {'t': x['texte'], 'p': [[t[:90], u.rsplit('/', 1)[-1]] for t, u in x['pdf']]}
        try: a = K.pdf(cp) if cp else ''; o['cp'] = re.sub(r'\s+', ' ', a)[:2100]; o['m'] = K.montants(a)[:4]
        except Exception as e: o['cp'] = repr(e)[:80]
        if len(o['cp']) < 300:
            try: a = re.sub(r'\s+', ' ', K.pdf(cv)); o['cv'] = a[:300] + ' [...] ' + ' // '.join(a[max(0, m.start() - 160):m.start() + 260] for m in list(re.finditer(r"amende d.int[ée]r[êe]t public", a, re.I))[:4]); o['m2'] = K.montants(a)[:4]
            except Exception as e: o['cv'] = repr(e)[:80]
        return o
    with ThreadPoolExecutor(6) as p: return list(p.map(un, L))


@essai
def pnf():
    import cjip as C
    L = C.conventions(texte(telecharger(C.PAGE))); R = []
    def un(x):
        nom, u, cp = x; o = [nom]
        for d in (cp, u):
            try: a = re.sub(r'\s+', ' ', C.pdf(d)); o.append([len(a), [a[max(0, m.start() - 40):m.start() + 230] for m in list(re.finditer(r"amende d.int[ée]r[êe]t public", a, re.I))[:3]]])
            except Exception as e: o.append(repr(e)[:80])
        return o
    with ThreadPoolExecutor(5) as p: return list(p.map(un, L))


def lancer(g):
    t = time.time()
    try: S[g.__name__] = g()
    except Exception as e:
        import traceback; S[g.__name__] = f'{type(e).__name__} {e}' + traceback.format_exc()[-900:]
    print(g.__name__, round(time.time() - t), 's', file=sys.stderr); S[g.__name__ + '_s'] = round(time.time() - t)


with ThreadPoolExecutor(7) as x: list(x.map(lancer, P))
open('sonde.json', 'w').write('{}'); print(json.dumps(S, ensure_ascii=False, indent=1, default=str))
#
# envoi 111 1798271808
