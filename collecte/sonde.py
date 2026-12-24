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


def tete(u, n=9000, delai=200):
    b = telecharger(u, delai=delai); return [len(b), texte(b[:n]) if b[:2] != b'PK' else 'zip', b]


def ods(base, ds, **k):
    return j(f'{base}/api/explore/v2.1/catalog/datasets/{ds}/records?' + urllib.parse.urlencode(k))


def tenter(d):
    out = {}
    for k, f in d.items():
        try: out[k] = f()
        except Exception as e: out[k] = repr(e)[:300]
    return out


def ligne_csv(b, sep=',', n=3):
    t = texte(b); L = list(csv.reader(io.StringIO(t), delimiter=sep)); return [len(L), L[:n]]


@essai
def articles():
    """Relit les pages citées dans les dossiers en préparation : titre, date, premier texte."""
    U = """https://www.service-public.gouv.fr/particuliers/vosdroits/F1939
https://www.service-public.gouv.fr/particuliers/vosdroits/F1367
https://www.service-public.gouv.fr/particuliers/actualites/A18997
https://presidentielle2027.conseil-constitutionnel.fr/
https://www.conseil-constitutionnel.fr/
https://www.interieur.gouv.fr/actualites/actualites-du-ministere/election-presidentielle-2027
https://www.vie-publique.fr/questions-reponses/election-presidentielle-2027
https://lcp.fr/actualites/presidentielle-2027
https://www.publicsenat.fr/actualites/politique""".split()
    def un(u):
        t = texte(telecharger(u, essais=1, delai=40)); d = re.search(r'"datePublished"\s*:\s*"([^"]{10,25})|article:published_time" content="([^"]{10,25})', t); ti = re.search(r'(?s)<title[^>]*>(.*?)</title>', t)
        P = [propre(__import__('html').unescape(re.sub('<[^>]+>', ' ', x))) for x in re.findall(r'(?s)<p[^>]*>(.*?)</p>', re.sub(r'(?s)<(script|style|nav|footer|header|aside).*?</\\1>', '', t))]; P = [x for x in P if len(x) > 70]
        return [d and (d[1] or d[2]), ti and propre(ti[1])[:120], [x for x in re.split(r'(?<=[.!?¶]) ', ' '.join(P)) if re.search(r'2027|avril|mars|parrainage|inscri|candidats', x)][:30], [x for x in re.findall(r'href="([^"]*2027[^"]*)"', t)][:25]]
    with ThreadPoolExecutor(6) as x: L = list(x.map(lambda u: tenter({u: lambda: un(u)}), U))
    return {k: v for d in L for k, v in d.items()}


def lancer(g):
    t = time.time()
    try: S[g.__name__] = g()
    except Exception as e: S[g.__name__] = f'{type(e).__name__} {e}'
    print(g.__name__, round(time.time() - t), 's', file=sys.stderr)


with ThreadPoolExecutor(7) as x: list(x.map(lancer, P))
open('sonde.json', 'w').write('{}'); print(json.dumps(S, ensure_ascii=False, indent=1))
