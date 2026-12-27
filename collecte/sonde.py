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



import zipfile, io, csv, tempfile, subprocess
from pathlib import Path


@essai
def notices():
    o = {}
    for n in ('2431', '2454', '2467', '2416'):
        try:
            with tempfile.TemporaryDirectory() as d:
                p = Path(d) / 'n.pdf'; p.write_bytes(telecharger('https://www.commission-des-sondages.fr/medias/fichiers/add/' + n, essais=2, delai=90))
                s = subprocess.run(['pdftotext', '-layout', '-enc', 'UTF-8', str(p), '-'], capture_output=True, timeout=60).stdout.decode('utf-8', 'replace')
            o[n] = [len(s), re.sub(r'\n\s*\n+', '\n', re.sub(r'[ \t]+', ' ', s))[:22000]]
        except Exception as e: o[n] = repr(e)[:120]
    return o


@essai
def pauvrete():
    o = {}
    PAGES = {2021: '7756855?sommaire=7756859', 2020: '6692220', 2019: '6036902', 2018: '5009236', 2017: '4507225', 2016: '4190006', 2015: '3560118', 2014: '3126432', 2013: '2388572', 2012: '1895078'}
    for u in ('https://www.insee.fr/fr/statistiques/fichier/8984748/Note_accompagnement_Filosofi_2023.pdf',):
        o['note'] = art(u, 16000)
    vus = {}
    for a, p in PAGES.items():
        try: t = texte(telecharger('https://www.insee.fr/fr/statistiques/' + p, essais=1, delai=60))
        except Exception as e: o[f'page{a}'] = repr(e)[:90]; continue
        L = [h for h in dict.fromkeys(re.findall(r'href="([^"]+\.(?:zip|xls|xlsx))"', t))]; o[f'page{a}'] = [(re.search(r'<title>(.*?)</title>', t, re.S) or ['', '?'])[1].strip()[:140], L[:10]]
    for h in ('/fr/statistiques/tableaux/8986545/COM/06029/dossier_complet_filosofi.csv',):
        try: o['cannes2023'] = texte(telecharger('https://www.insee.fr' + h))[:3000]
        except Exception as e: o['cannes2023'] = repr(e)[:90]
    return o


@essai
def presse():
    U = ['https://www.monde-diplomatique.fr/2017/05/BENILDE/57494',
         'https://www.humanite.fr/recherche?q=lisnard+elnet',
         'https://www.blast-info.fr/articles/2026/deadmocratie-3-comment-larcom-restreint-la-democratie-au-nom-du-pluralisme-HqOhf_baRUKMKDeIfloT6w',
         'https://tempsdeparole.org/methode/', 'https://tempsdeparole.org/politiques/', 'https://tempsdeparole.org/politiques/david-lisnard/', 'https://tempsdeparole.org/personnes/david-lisnard/', 'https://tempsdeparole.org/chaines/bfmtv/',
         'https://www.lejdd.fr/politique/sondage-lisnard-qualifie-au-second-tour-face-a-le-pen-si-ses-rivaux-se-retirent-190227',
         'https://www.cnews.fr/france/2026-12-01/presidentielle-2027-david-lisnard-qualifie-au-second-tour-en-cas-de-candidature',
         'https://www.franceinfo.fr/elections/chaque-jour-qui-passe-rend-la-primaire-de-la-droite-et-du-centre-moins-probable-estime-david-lisnard_8327472.html']
    o = tenter({u: (lambda u=u: art(u, 9000)) for u in U})
    for q in ('Lisnard ELNET', 'Lisnard Barnier gouvernement 2024 prêt', 'Lisnard ralliement Kasbarian', 'Lisnard Metzdorf Portier soutien', 'Lisnard vrai ou faux', 'sondage Lisnard second tour vrai ou faux'):
        time.sleep(1)
        try: t = texte(telecharger('https://www.franceinfo.fr/recherche/?request=%s' % Q(q), delai=40)); o['fi:' + q] = [[h, propre(html.unescape(re.sub('<[^>]+>', ' ', x)))[:160]] for h, x in re.findall(r'(?s)<a[^>]+href="([^"#]+_\d+\.html)"[^>]*>(.*?)</a>', t)][:16]
        except Exception as e: o['fi:' + q] = repr(e)[:80]
    for u in ('https://www.bfmtv.com/recherche/?q=lisnard+elnet', 'https://www.bfmtv.com/rss/tech/', 'https://www.bfmtv.com/tech/actualites/reseaux-sociaux/', 'https://tempsdeparole.org/sitemap.xml', 'https://tempsdeparole.org/sitemap-index.xml'):
        try: t = texte(telecharger(u, essais=1, delai=40)); o['l:' + u] = [h for h in dict.fromkeys(re.findall(r'(?:href="|<loc>|<link>)([^"<]+)', t)) if re.search('lisnard|elnet|ingerence', h, re.I)][:30]
        except Exception as e: o['l:' + u] = repr(e)[:80]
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
# envoi 121 1798363098
