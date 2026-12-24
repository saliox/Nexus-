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
    U = """https://www.publicsenat.fr/actualites/politique/presidentielle-2027-5-choses-a-savoir-sur-lorganisation-du-scrutin
https://www.europe1.fr/node/75190
https://www.consultor.fr/articles/le-pnf-enquete-sur-les-liens-entre-mckinsey-et-emmanuel-macron
https://www.publicsenat.fr/actualites/politique/affaire-mckinsey-toute-la-lumiere-doit-etre-faite-demandent-les-senateurs-de
https://www.moneyvox.fr/actu/61164/affaire-tapie-christine-lagarde-coupable-mais-dispensee-de-peine
https://www.letemps.ch/economie/christine-lagarde-bien-commis-une-negligence-laffaire-tapie-dispensee-peine
https://www.moneyvox.fr/actu/14701/clearstream-villepin-relaxe-gergorin-juge-coupable
https://www.europe1.fr/societe/Les-dates-cles-de-l-affaire-Clearstream-314546
https://www.letemps.ch/monde/affaire-bettencourt-prison-ferme-francoismarie-banier-ministre-woerth-relaxe
https://www.slate.fr/story/20671/charles-pasqua-justice-corruption-prisonnier-personnage
https://www.macommune.info/charles-pasqua-echappe-la-prison-ferme
https://www.mediaterranee.com/2232013-marseille-sylvie-andrieux-condamnee-un-de-prison-ferme.html
https://www.europe1.fr/node/941060
https://www.lagazettefrance.fr/article/sophia-chikirou-relaxee-pour-tentative-d-escroquerie-envers-son-ex-media-condamnee-pour-vol
https://www.lalibre.be/international/2011/12/16/jacques-chirac-trois-fois-coupable-TUZ4NJL6EBGFPLWETZAITFDQ5Y/
https://www.lalibre.be/international/2002/07/04/rideau-sur-laffaire-du-sang-contamine-XZUUCHQYKJHSLBG6LN2T2UUPXQ/
https://www.leclubdesjuristes.com/justice/cour-de-justice-de-la-republique-dix-ministres-mis-en-cause-dans-le-passe-1430/
https://h24info.ma/monde/france-edouard-philippe-covid-19/
https://www.letemps.ch/monde/europe/accusations-de-viol-le-non-lieu-en-faveur-de-gerald-darmanin-est-valide-par-la-cour-de-cassation
https://www.slate.fr/story/47563/chirac-proces-exceptionnel
https://www.europe1.fr/node/362401
https://www.leclubdesjuristes.com/justice/lannulation-de-la-mise-en-examen-de-mme-agnes-buzyn-explication-et-consequences-658/
https://www.publicsenat.fr/actualites/politique/sophia-chikirou
https://next.ink/5345/pourquoi-marine-le-pen-a-ete-relaxee-apres-avoir-diffuse-trois-photos-daech-sur-twitter/""".split()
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
