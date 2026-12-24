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
    U = """https://www.publicsenat.fr/actualites/politique/cabinet-de-conseils-le-parquet-national-financier-annonce-une-saisie-de-65-millions-deuros-dans-lenquete-pour-fraude-fiscale-autour-de-mckinsey
https://www.leclubdesjuristes.com/en-bref/quatre-mises-en-examen-dans-laffaire-des-comptes-de-campagnes-de-lfi-de-2017-16141/
https://www.lagazettefrance.fr/article/comptes-de-campagne-2017-de-lfi-fin-des-investigations-a-paris
https://www.actu-juridique.fr/penal/sophia-chikirou-condamnee-pour-vol-relaxee-pour-tentative-descroquerie/
https://www.leclubdesjuristes.com/en-bref/la-deputee-sophia-chikirou-relaxee-pour-tentative-descroquerie-condamnee-pour-vol-16225/
https://www.leclubdesjuristes.com/en-bref/gestion-du-covid-19-la-cjr-prononce-un-non-lieu-a-lencontre-de-edouard-philippe-agnes-buzyn-et-olivier-veran-11443/
https://h24info.ma/monde/france-edouard-philippe-covid-19/
https://www.leclubdesjuristes.com/en-bref/affaire-karachi-lex-directeur-de-campagne-dedouard-balladur-relaxe-en-appel-8891/
https://www.dalloz-actualite.fr/flash/affaire-karachi-condamnation-definitive-de-l-ancien-ministre-de-defense
https://www.actu-juridique.fr/droit-penal/volet-financier-de-karachi-edouard-balladur-relaxe-francois-leotard-condamne/
https://www.publicsenat.fr/actualites/politique/fraude-fiscale-condamnation-definitive-de-l-ex-ministre-thomas-thevenoud-145302
https://www.europe1.fr/node/82045
https://www.publicsenat.fr/actualites/politique/alain-griset-le-ministre-des-pme-demissionne-apres-une-condamnation-191531
https://www.lagazettefrance.fr/article/accusations-de-viol-gerald-darmanin-definitivement-mis-hors-de-cause-par-la-justice
https://www.letemps.ch/monde/proces-sang-contamine-sacheve-un-jugement-salomon
https://www.publicsenat.fr/actualites/politique/proces-lagarde-les-grandes-dates-de-l-arbitrage-tapie-52092
https://www.publicsenat.fr/actualites/non-classe/violation-du-secret-l-ex-garde-des-sceaux-urvoas-condamne-par-la-cour-de-justice
https://www.slate.fr/story/43743/affaire-clearstream-villepin-djouhri-chirac-sarkozy
https://www.publicsenat.fr/actualites/politique/woerth-parlementaire-respecte-deja-trois-fois-relaxe-et-a-nouveau-mis-en-examen
https://www.lepetitjuriste.fr/la-cour-de-justice-de-la-republique-assemblee-de-juges-ou-tribunal-de-parlementaires/
https://www.universalis.fr/evenement/2-20-septembre-2011-proces-de-l-affaire-des-emplois-fictifs-de-la-ville-de-paris/
https://www.franceinfo.fr/politique/front-national/photos-de-l-ei-publiees-par-marine-le-pen/
https://www.lecourrierdelatlas.com/marine-le-pen-relaxee-dans-l-affaire-des-images-de-daech/
https://www.slate.fr/story/47577/chirac-condamne-fin-republique-gaullienne""".split()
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
