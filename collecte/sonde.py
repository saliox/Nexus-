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
def sirens():
    import relier_public
    out = {}
    for m, i in relier_public.ENSEIGNES.items():
        def un():
            r = json.loads(telecharger('https://recherche-entreprises.api.gouv.fr/search?q=' + i[6:], essais=3, delai=40))['results']; x = r and r[0]
            return x and [x['nom_complet'], x['activite_principale'], x['siege'].get('liste_enseignes'), x['nombre_etablissements_ouverts']]
        out[f'{m} {i}'] = tenter({m: un})[m]; time.sleep(.3)
    out['cherche'] = {q: tenter({q: lambda: [[x['siren'], x['nom_complet'], x['nombre_etablissements_ouverts']] for x in json.loads(telecharger('https://recherche-entreprises.api.gouv.fr/search?q=' + q, essais=3, delai=40))['results'][:6]]})[q] for q in ('action%20france', 'leader%20price', 'franprix', 'intermarche', 'galec%20leclerc')}
    return out


@essai
def articles():
    """Relit les pages citées dans les dossiers en préparation : titre, date, premier texte."""
    U = """https://www.cada.fr/particulier/quand-et-comment-saisir-la-cada
https://www.cada.fr/administration/la-cada
https://www.service-public.gouv.fr/particuliers/vosdroits/F2467
https://entreprendre.service-public.gouv.fr/vosdroits/F35103
https://www.assemblee-nationale.fr/dyn/synthese/fonctionnement-assemblee-nationale/les-fonctions-de-l-assemblee-nationale/les-commissions-d-enquete-et-les-missions-d-information
https://www.assemblee-nationale.fr/dyn/synthese/fonctionnement-assemblee-nationale/le-controle-de-l-action-du-gouvernement/les-commissions-d-enquete-et-les-missions-d-information-creees-par-la-conference-des-presidents
https://www2.assemblee-nationale.fr/decouvrir-l-assemblee/role-et-pouvoirs-de-l-assemblee-nationale/les-fonctions-de-l-assemblee-nationale/les-fonctions-de-controle-et-l-information-des-deputes/les-commissions-d-enquete
https://www.senat.fr/connaitre-le-senat/role-et-fonctionnement/les-commissions-denquete.html
https://www.vie-publique.fr/fiches/19505-quest-ce-quune-commission-denquete-parlementaire""".split()
    def un(u):
        t = texte(telecharger(u, essais=1, delai=40)); d = re.search(r'"datePublished"\s*:\s*"([^"]{10,25})|article:published_time" content="([^"]{10,25})', t); ti = re.search(r'(?s)<title[^>]*>(.*?)</title>', t)
        P = [propre(__import__('html').unescape(re.sub('<[^>]+>', ' ', x))) for x in re.findall(r'(?s)<p[^>]*>(.*?)</p>', re.sub(r'(?s)<(script|style|nav|footer|header|aside).*?</\\1>', '', t))]; P = [x for x in P if len(x) > 70]
        return [d and (d[1] or d[2]), ti and propre(ti[1])[:120], ' ¶ '.join(x for x in P if not re.search(r'Newsletter|Menu|font-|S.abonner', x[:400]) or len(x) > 1500)[:4200]]
    with ThreadPoolExecutor(6) as x: L = list(x.map(lambda u: tenter({u: lambda: un(u)}), U))
    return {k: v for d in L for k, v in d.items()}


def lancer(g):
    t = time.time()
    try: S[g.__name__] = g()
    except Exception as e: S[g.__name__] = f'{type(e).__name__} {e}'
    print(g.__name__, round(time.time() - t), 's', file=sys.stderr)


with ThreadPoolExecutor(7) as x: list(x.map(lancer, P))
open('sonde.json', 'w').write('{}'); print(json.dumps(S, ensure_ascii=False, indent=1))
