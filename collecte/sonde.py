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
from urllib.robotparser import RobotFileParser
ROB = {}
def permis(u):
    h = '/'.join(u.split('/')[:3])
    if h not in ROB:
        p = RobotFileParser()
        try: p.parse(texte(telecharger(h + '/robots.txt', essais=1, delai=30)).splitlines())
        except Exception: p.parse(['User-agent: *', 'Allow: /'])
        ROB[h] = p
    return ROB[h].can_fetch('*', u)


def art(h, n=6500):
    time.sleep(.6)
    try:
        if not permis(h): return 'robots'
        b = telecharger(h, essais=1, delai=60)
        if b'%PDF' in b[:20]: return lu(h)
        if b[:2] == b'\x1f\x8b': b = gzip.decompress(b)
        t = re.sub(r'(?s)<(script|style|nav|footer|aside|svg)\b.*?</\1>', ' ', texte(b)); i = t.find('<h1'); t = t[max(i, 0):]; x = ' | '.join(x for x in (propre(html.unescape(re.sub('<[^>]+>', ' ', x))) for x in re.findall(r'(?s)<(?:p|h1|h2|li|time)\b[^>]*>(.*?)</(?:p|h1|h2|li|time)>', t)) if len(x) > 9)
        d = re.search(r'"datePublished"\s*:\s*"([^"]+)', texte(b)); return (d.group(1) if d else '?') + ' ' + x[:n]
    except Exception as e: return repr(e)[:120]



@essai
def src():
    U = ['https://www.air-journal.fr/2024-12-07-favoritisme-a-la-caisse-des-depots-un-an-de-prison-ferme-requis-contre-augustin-de-romanet-5259628.html', 'https://www.agence-francaise-anticorruption.gouv.fr/files/files/CJIP%20LVMH.pdf', 'https://www.dawn.com/news/1896545/frances-ex-spy-chief-found-guilty-of-using-govt-money-to-help-luxury-group', 'https://www.challenges.fr/entreprise/affaire-elf-la-condamnation-de-verwaerde-confirmee_380284', 'https://la1ere.franceinfo.fr/martinique/je-denonce-avec-force-cette-decision-infondee-condamne-a-18-mois-de-prison-avec-sursis-et-cinq-ans-d-ineligibilite-serge-letchimy-fait-appel-1673310.html', 'https://www.huffingtonpost.fr/international/article/chantiers-au-qatar-vinci-convoque-par-la-justice-pour-travail-force-et-traite-d-etres-humains_209916.html']
    with ThreadPoolExecutor(4) as x: return dict(zip(U, x.map(lambda u: art(u, 5000), U)))


@essai
def rech():
    o = {}
    for u, m in {'https://www.air-journal.fr/?s=Romanet+condamn%C3%A9': 'romanet', 'https://www.air-journal.fr/?s=Augustin+de+Romanet+sursis': 'romanet', 'https://www.tendanceouest.com/recherche?q=Alain+Lambert': 'lambert|nonant|gde', 'https://www.tendanceouest.com/recherche.html?q=Alain+Lambert': 'lambert|nonant|gde', 'https://www.publicsenat.fr/recherche?q=Alain+Lambert': 'lambert', 'https://www.publicsenat.fr/recherche?q=Tr%C3%A9m%C3%A8ge': 'tremege|tarbes', 'https://www.nicematin.com/recherche?q=Orpea+Biot': 'orpea', 'https://reporterre.net/spip.php?page=recherche&recherche=Nonant-le-Pin': 'nonant|lambert|dechet|decharge', 'https://www.monacomatin.mc/recherche?q=Orpea': 'orpea', 'https://www.connexionfrance.com/search?q=Proglio': 'proglio', 'https://www.montelnews.com/fr/search?q=Proglio': 'proglio', 'https://www.sudradio.fr/?s=Proglio': 'proglio', 'https://www.sudradio.fr/?s=Romanet': 'romanet|caisse', 'https://www.sudradio.fr/?s=Alain+Lambert': 'lambert', 'https://www.24matins.fr/?s=Proglio': 'proglio', 'https://www.24matins.fr/?s=Romanet': 'romanet|caisse', 'https://www.24matins.fr/?s=Orpea+Biot': 'orpea'}.items():
        try:
            if not permis(u): o[u] = 'robots'; continue
            t = texte(telecharger(u, essais=1, delai=30)); o[u] = sorted({x for x in re.findall(r'href="([^"]+)"', t) if re.search(m, x, re.I) and '?s=' not in x and '#' not in x})[:14] or len(t)
        except Exception as e: o[u] = repr(e)[:70]
    return o


def lancer(g):
    t = time.time()
    try: S[g.__name__] = g()
    except Exception as e:
        import traceback; S[g.__name__] = f'{type(e).__name__} {e}' + traceback.format_exc()[-900:]
    print(g.__name__, round(time.time() - t), 's', file=sys.stderr); S[g.__name__ + '_s'] = round(time.time() - t)


with ThreadPoolExecutor(7) as x: list(x.map(lancer, P))
open('sonde.json', 'w').write('{}'); print(json.dumps(S, ensure_ascii=False, indent=1, default=str))
#
# envoi 139 1798397889
