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
    acc = texte(telecharger('https://www.leclubdesjuristes.com/en-bref/', essais=1, delai=40)); U = list(dict.fromkeys(re.findall(r'https://www\.leclubdesjuristes\.com/en-bref/[^"\' ]*presidentielle-2027[^"\' ]*', acc + texte(telecharger('https://www.leclubdesjuristes.com/en-bref/quatre-mises-en-examen-dans-laffaire-des-comptes-de-campagnes-de-lfi-de-2017-16141/', essais=1, delai=40)))))[:4]
    U += """https://www.publicsenat.fr/actualites/politique/giacobbi-defintivement-condamne-pour-detournement-de-fonds-publics-140322
https://www.publicsenat.fr/article/politique/dans-la-douleur-le-ps-marseillais-tente-de-tourner-la-page-andrieux-avant-les
https://www.leclubdesjuristes.com/?p=10859
https://www.service-public.fr/particuliers/vosdroits/F1939
https://www.service-public.gouv.fr/particuliers/vosdroits/F1939
https://www.elysee.fr/toutes-les-actualites
https://www.info.gouv.fr/actualite/quelles-sont-les-dates-de-l-election-presidentielle-2027""".split()
    def un(u):
        t = texte(telecharger(u, essais=1, delai=40)); d = re.search(r'"datePublished"\s*:\s*"([^"]{10,25})|article:published_time" content="([^"]{10,25})', t); ti = re.search(r'(?s)<title[^>]*>(.*?)</title>', t)
        P = [propre(__import__('html').unescape(re.sub('<[^>]+>', ' ', x))) for x in re.findall(r'(?s)<p[^>]*>(.*?)</p>', re.sub(r'(?s)<(script|style|nav|footer|header|aside).*?</\\1>', '', t))]; P = [x for x in P if len(x) > 70]
        return [d and (d[1] or d[2]), ti and propre(ti[1])[:120], ' ¶ '.join(P)[:2700]]
    with ThreadPoolExecutor(6) as x: L = list(x.map(lambda u: tenter({u: lambda: un(u)}), U))
    return {k: v for d in L for k, v in d.items()}


def lancer(g):
    t = time.time()
    try: S[g.__name__] = g()
    except Exception as e: S[g.__name__] = f'{type(e).__name__} {e}'
    print(g.__name__, round(time.time() - t), 's', file=sys.stderr)


with ThreadPoolExecutor(7) as x: list(x.map(lancer, P))
open('sonde.json', 'w').write('{}'); print(json.dumps(S, ensure_ascii=False, indent=1))
