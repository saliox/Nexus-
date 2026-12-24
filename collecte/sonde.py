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


T0, C0, PS, CJ, GF = 'https://www.tribunal-de-paris.justice.fr/sites/default/files/', 'https://www.cours-appel.justice.fr/sites/default/files/', 'https://www.publicsenat.fr/actualites/', 'https://www.leclubdesjuristes.com/en-bref/', 'https://www.lagazettefrance.fr/article/'
PAGES = [GF + 'ecrits-antisemites-attribues-a-bardella-enquete-ouverte-pour-faux-apres-une-plainte-du-president-du-rn', 'https://www.sudradio.fr/societe/mediapart-revele-avoir-pu-authentifier-les-messages-antisemites-attribues-a-bardella', GF + 'proces-de-l-explosion-de-la-rue-de-trevise-fin-des-debats-decision-le-14-juin', 'https://www.actu-juridique.fr/penal/proces-de-lexplosion-rue-de-trevise-convaincu-des-fautes-de-la-ville-de-paris-le-procureur-requiert-200-000-euros-damende/',
    'https://www.sudradio.fr/societe/nestle-sera-rejuge-pour-ses-decharges-sauvages-dans-les-vosges', 'https://www.quechoisir.org/actualite-proces-les-decharges-illegales-de-vittel-l-autre-casserole-de-nestle-waters-n175158/', CJ + 'ubisoft-trois-anciens-cadres-condamnes-pour-harcelement-moral-ou-sexuel-par-le-tribunal-correctionnel-de-bobigny-11364/', CJ + 'affaire-tapie-credit-lyonnais-stephane-richard-condamne-a-six-mois-de-prison-avec-sursis-11314/']
SORAL = T0 + '2026-04/CP2026.02.2616%C3%A8mechambre_0.pdf'


@essai
def pages():
    with ThreadPoolExecutor(5) as X: return {**dict(X.map(lambda h: (h, lu(h)), PAGES)), 'soral': lu(SORAL)[6800:], 'lexique': {l: [x[:260] for x in lu('https://www.justice.fr/lexique/letter_' + l).split(' | ')][:60] for l in 'acimnprst'}}



def lancer(g):
    t = time.time()
    try: S[g.__name__] = g()
    except Exception as e: S[g.__name__] = f'{type(e).__name__} {e}'
    print(g.__name__, round(time.time() - t), 's', file=sys.stderr)


with ThreadPoolExecutor(7) as x: list(x.map(lancer, P))
open('sonde.json', 'w').write('{}'); print(json.dumps(S, ensure_ascii=False, indent=1))
