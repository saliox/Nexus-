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
def art(h):
    time.sleep(1.3)
    try:
        b = telecharger(h, essais=1, delai=60)
        if b[:4] == b'%PDF' or b'%PDF' in b[:20]: return lu(h)
        if b[:2] == b'\x1f\x8b': b = gzip.decompress(b)
        t = re.sub(r'(?s)<(script|style|nav|footer|aside|svg)\b.*?</\1>', ' ', texte(b)); i = t.find('<h1'); t = t[max(i, 0):]; x = ' | '.join(x for x in (propre(html.unescape(re.sub('<[^>]+>', ' ', x))) for x in re.findall(r'(?s)<(?:p|h1|h2|li|time)\b[^>]*>(.*?)</(?:p|h1|h2|li|time)>', t)) if len(x) > 9)
        d = re.search(r'"datePublished"\s*:\s*"([^"]+)', texte(b)); return (d.group(1) if d else '?') + ' ' + (x[:9000] if 'conseil-etat' not in h else x[-7000:])
    except Exception as e: return repr(e)[:120]





UU = ["https://disclose.ngo/fr/article/petrole-et-paradis-fiscaux-les-interets-caches-de-la-ministre-de-la-transition-energetique", "https://www.franceinfo.fr/enquetes-franceinfo/enquete-factures-impayees-entreprises-condamnees-les-ardoises-de-teddy-riner_8311605.html", "https://www.franceinfo.fr/enquetes-franceinfo/enquete-matthieu-pigasse-les-reseaux-du-banquier-de-gauche-au-pays-de-trump_8313234.html", "https://www.franceinfo.fr/enquetes-franceinfo/la-machine-redemarre-et-me-prend-le-crane-enquete-sur-les-accidents-du-travail-mortels-chez-paprec-le-geant-du-recyclage_8320755.html", "https://www.franceinfo.fr/faits-divers/justice-proces/sept-policiers-municipaux-de-villeneuve-saint-georges-juges-pour-violences-aggravees_8322999.html", "https://www.franceinfo.fr/faits-divers/justice-proces/un-policier-condamne-a-18-mois-de-prison-ferme-pour-un-tir-mortel-sur-un-automobiliste-noir-en-seine-saint-denis_8293448.html", "https://www.franceinfo.fr/faits-divers/police/un-policier-condamne-a-un-an-de-prison-avec-sursis-pour-des-violences-racontees-par-un-journaliste-infiltre_8266523.html", "https://www.franceinfo.fr/faits-divers/producteur-passe-a-tabac-par-des-policiers/c-est-bien-que-la-justice-se-montre-a-la-hauteur-michel-zecler-salue-le-requisitoire-de-l-avocate-generale-face-aux-policiers-soupconnes-de-l-avoir-passe-a-tabac_8290628.html", "https://www.franceinfo.fr/politique/jean-marie-le-pen/mort-de-jean-marie-le-pen-violences-incitations-a-la-haine-retour-sur-les-condamnations-de-l-homme-politique_7000142.html", "https://www.franceinfo.fr/replay-radio/le-tour-de-la-question/on-nous-a-enfermes-dans-un-investissement-qui-ne-vaut-rien-une-trentaine-de-clients-portent-plainte-contre-le-credit-mutuel-arkea_8313774.html", "https://www.franceinfo.fr/societe/justice/l-association-ac-anti-corruption-denonce-une-prise-illegale-d-interets-au-sein-de-l-office-de-tourisme-de-la-grande-motte-et-porte-plainte-contre-x_8131163.html", "https://www.franceinfo.fr/societe/justice/le-departement-de-l-eure-va-devoir-verser-une-amende-de-90-000-euros-pour-ne-pas-avoir-respecte-la-parite-apres-avoir-embauche-trop-de-femmes_8332347.html", "https://www.leclubdesjuristes.com/en-bref/jean-marc-morandini-definitivement-condamne-pour-corruption-de-mineurs-13678/"]


@essai
def lus(): return {u: art(u) for u in UU}


def lancer(g):
    t = time.time()
    try: S[g.__name__] = g()
    except Exception as e:
        import traceback; S[g.__name__] = f'{type(e).__name__} {e}' + traceback.format_exc()[-900:]
    print(g.__name__, round(time.time() - t), 's', file=sys.stderr); S[g.__name__ + '_s'] = round(time.time() - t)


with ThreadPoolExecutor(7) as x: list(x.map(lancer, P))
open('sonde.json', 'w').write('{}'); print(json.dumps(S, ensure_ascii=False, indent=1, default=str))
#
# envoi 98 1798226306
