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
FI = 'https://www.franceinfo.fr/'
RUB = ['politique/affaire/', 'politique/affaire/2.html', 'politique/affaire/3.html', 'politique/affaire/4.html', 'politique/affaire/5.html', 'faits-divers/justice-proces/', 'faits-divers/justice-proces/2.html', 'faits-divers/justice-proces/3.html', 'faits-divers/justice-proces/4.html', 'faits-divers/justice-proces/5.html', 'faits-divers/justice-proces/6.html', 'societe/justice/', 'societe/justice/2.html', 'societe/justice/3.html', 'economie/entreprises/', 'environnement/pollution/', 'environnement/pesticides/', 'sante/medicament/', 'economie/impots/fraude/', 'politique/la-france-insoumise/', 'politique/front-national/2.html', 'politique/ps/', 'politique/les-republicains/', 'politique/eelv/', 'politique/parti-communiste-francais/', 'politique/horizons/', 'politique/la-republique-en-marche/', 'politique/reconquete/', 'enquetes/', 'replay-radio/le-choix-franceinfo/', 'enquetes-franceinfo/', 'societe/education/bétharram/', 'monde/affaire/']
MO = r'proc[èe]s|jug|condamn|relax|enqu[êe]te|mis en examen|mise en examen|perquisi|tribunal|cour d|appel|plainte|garde à vue|parquet|non-lieu|class[ée]e? sans|corruption|d[ée]tourn|fraude|favorit|soup[çc]on|sanction|amende|pollu|scandale|r[ée]v[ée]l'


@essai
def titres():
    def f(r):
        try: t = texte(telecharger(FI + Q(r), essais=1, delai=50))
        except Exception as e: return repr(e)[:80]
        return [[u, propre(html.unescape(re.sub('<[^>]+>', ' ', x)))[:150]] for u, x in re.findall(r'(?s)<a\b[^>]*href="([^"]+_\d{6,8}\.html)"[^>]*>(.*?)</a>', t)]
    with ThreadPoolExecutor(7) as x: L = dict(zip(RUB, x.map(f, RUB)))
    vu, out = set(), {}
    for r, V in L.items():
        if isinstance(V, str): out[r] = V; continue
        K = []
        for u, t in V:
            if u in vu or len(t) < 30 or not re.search(MO, t, re.I): continue
            vu.add(u); K.append([u.replace('https://www.franceinfo.fr', ''), t])
        out[r] = K
    return out


@essai
def officiels():
    B = 'https://www.tribunal-de-paris.justice.fr/75/communiques-de-presse'; return tenter({k: (lambda u=u: [[x[0][-70:], x[1]] for x in liens2(u)]) for k, u in {'tj': B, 'pnf': B + '-0', 'pr': B + '-et-discours', 'ca': 'https://www.cours-appel.justice.fr/paris/communiques-de-presse', 'pnf2': B + '-0?page=1', 'tj2': B + '?page=1'}.items()})
def liens2(h):
    t = texte(telecharger(h, essais=1, delai=40)); L = [[u, propre(html.unescape(re.sub('<[^>]+>', ' ', x)))[:170]] for u, x in re.findall(r'(?s)<a\b[^>]*href="([^"]+)"[^>]*>(.*?)</a>', t)]; return [x for x in L if re.search('pdf|communiqu|/20', x[0]) and len(x[1]) > 30][:22]


def lancer(g):
    t = time.time()
    try: S[g.__name__] = g()
    except Exception as e:
        import traceback; S[g.__name__] = f'{type(e).__name__} {e}' + traceback.format_exc()[-900:]
    print(g.__name__, round(time.time() - t), 's', file=sys.stderr); S[g.__name__ + '_s'] = round(time.time() - t)


with ThreadPoolExecutor(7) as x: list(x.map(lancer, P))
open('sonde.json', 'w').write('{}'); print(json.dumps(S, ensure_ascii=False, indent=1, default=str))
#
# envoi 85 1798223959
