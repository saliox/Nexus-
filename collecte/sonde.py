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
    time.sleep(1.2)
    try:
        b = telecharger(h, essais=1, delai=60)
        if b[:4] == b'%PDF' or b'%PDF' in b[:20]: return lu(h)
        if b[:2] == b'\x1f\x8b': b = gzip.decompress(b)
        t = re.sub(r'(?s)<(script|style|nav|footer|aside|svg)\b.*?</\1>', ' ', texte(b)); i = t.find('<h1'); t = t[max(i, 0):]; x = ' | '.join(x for x in (propre(html.unescape(re.sub('<[^>]+>', ' ', x))) for x in re.findall(r'(?s)<(?:p|h1|h2|li|time)\b[^>]*>(.*?)</(?:p|h1|h2|li|time)>', t)) if len(x) > 9)
        d = re.search(r'"datePublished"\s*:\s*"([^"]+)', texte(b)); return (d.group(1) if d else '?') + ' ' + (x[:4600] if 'conseil-etat' not in h else x[-7000:])
    except Exception as e: return repr(e)[:120]




UU = ["https://www.rfi.fr/fr/am%C3%A9riques/20250710-le-p%C3%A9trolier-franco-britannique-perenco-accus%C3%A9-d-avoir-financ%C3%A9-les-paramilitaires-en-colombie", "https://www.francetvinfo.fr/les-jeux-olympiques/paris-2024/paris-2024-une-perquisition-est-en-cours-au-comite-d-organisation-des-jeux-a-saint-denis_5899754.html"]


@essai
def lus():
    U = UU + ['https://www.franceinfo.fr/faits-divers/incendie/incendie-d-un-site-seveso-a-rouen/lubrizol-deux-ans-apres-l-incendie-de-l-usine-chimique-de-rouen-ou-en-est-la-justice_4777747.html', 'https://www.franceinfo.fr/environnement/pollution/pfas/pollution-des-sols-a-lyon-une-plainte-historique-de-pres-de-200-citoyens-contre-deux-industriels_7777910.html', 'https://www.tribunal-de-paris.justice.fr/sites/default/files/2024-08/2024-08-28%20-%20CP%20TELEGRAM%20mise%20en%20examen.pdf', 'https://paris.tribunal-administratif.fr/decisions-de-justice/dernieres-decisions/affaire-du-siecle-le-tribunal-rejette-la-demande-des-associations', 'https://conseil-etat.fr/actualites/controles-d-identite-discriminatoires-la-determination-d-une-politique-publique-ne-releve-pas-du-juge-administratif', 'https://www.leclubdesjuristes.com/?s=affaire+du+si%C3%A8cle', 'https://www.franceinfo.fr/politique/les-republicains/laurent-wauquiez/la-justice-ordonne-a-la-region-auvergne-rhone-alpes-de-communiquer-a-l-association-anticor-les-notes-de-frais-de-laurent-wauquiez_7861109.html']
    return {u: art(u)[-3400:] if 'CP%20' in u else art(u)[:3400] for u in U}


@essai
def pm():
    from tableur import lignes_ods; b = telecharger('https://static.data.gouv.fr/resources/police-municipale-effectifs-par-commune/20260212-085753/enquete-stats-pm-2024.ods'); L = [l for l in lignes_ods(b)]; return [len(L), [l[:11] for l in L[5:16]], [l[:11] for l in L[200:204]], [l[:11] for l in L[3000:3003]]]


@essai
def bnvd():
    R = [x for x in j('https://www.data.gouv.fr/api/1/datasets/5d834121634f414ba39e92d2/')['resources'] if 'SUBSTANCE' in x['title'].upper()]; o = [[x['title'], x['format'], x['url']] for x in R]; t = []
    for x in R[:3] + R[-2:]:
        try: b = telecharger(x['url'], essais=1, delai=60); t.append([x['url'][-60:], len(b), str(b[:60])])
        except Exception as e: t.append(repr(e)[:80])
    u = next((x['url'] for x in j('https://www.data.gouv.fr/api/1/datasets/5d834121634f414ba39e92d2/')['resources'] if '2024_VENTE' in x['title']), None)
    try: b = telecharger(u, essais=1, delai=90); z = [len(b), str(b[:30])]; z.append([[n.filename, n.file_size] for n in zipfile.ZipFile(io.BytesIO(b)).infolist()])
    except Exception as e: z = repr(e)[:100]
    return [len(o), o, t, u, z]


@essai
def acpr():
    B = 'https://acpr.banque-france.fr'; L = []
    for p in (1, 2, 3, 4): L += re.findall(r'<loc>([^<]+)', texte(telecharger(B + '/sitemaps/acpr/sitemap.xml?page=%d' % p)))
    c = sorted({u for u in L if '/fr/communiques-de-presse/la-commission-des-sanctions' in u}); o = []
    for u in c[-4:]:
        t = texte(telecharger(u)); d = re.search(r'"datePublished"\s*:\s*"([^"]+)|<time[^>]*datetime="([^"]+)', t); P = [propre(html.unescape(re.sub('<[^>]+>', ' ', x))) for x in re.findall(r'(?s)<p\b[^>]*>(.*?)</p>', t)]; o.append([u[-90:], d and (d.group(1) or d.group(2)), [x[:420] for x in P if re.search('sanction|euros|blâme|avertiss', x)][:4]])
    d = sorted({u for u in L if 'decision-de-la-commission-des-sanctions' in u and '/fr/' in u}); return [len(c), c, len(d), d[-3:], o]


def lancer(g):
    t = time.time()
    try: S[g.__name__] = g()
    except Exception as e:
        import traceback; S[g.__name__] = f'{type(e).__name__} {e}' + traceback.format_exc()[-900:]
    print(g.__name__, round(time.time() - t), 's', file=sys.stderr); S[g.__name__ + '_s'] = round(time.time() - t)


with ThreadPoolExecutor(7) as x: list(x.map(lancer, P))
open('sonde.json', 'w').write('{}'); print(json.dumps(S, ensure_ascii=False, indent=1, default=str))
#
# envoi 93 1798225509
