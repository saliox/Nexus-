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



import zipfile, io, csv, tempfile, subprocess, zlib, base64
from pathlib import Path
Z = lambda s: base64.b64encode(zlib.compress(s.encode(), 9)).decode()


@essai
def brutes():
    o = {}
    def un(n):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 'n.pdf'; p.write_bytes(telecharger('https://www.commission-des-sondages.fr/medias/fichiers/add/' + n, essais=2, delai=90))
            return subprocess.run(['pdftotext', '-enc', 'UTF-8', str(p), '-'], capture_output=True, timeout=60).stdout.decode('utf-8', 'replace')
    for n in ('2431', '2454', '2467', '2416', '2459', '2470', '2471', '2472', '2462', '2452', '2464', '2457', '2430', '2432', '2376', '2409'):
        try: s = un(n); o[n] = [len(s), Z(s[:45000])]
        except Exception as e: o[n] = repr(e)[:120]
    return o


@essai
def filo():
    o = {}
    B = 'https://www.insee.fr/fr/statistiques/fichier/'
    F = {'2021c': '7756855/indic-struct-distrib-revenu-2021-COMMUNES_csv.zip', '2021s': '7756855/indic-struct-distrib-revenu-2021-SUPRA_csv.zip', '2019h': '6036902/base-cc-filosofi-2019_CSV_histo.zip', '2019': '6036902/base-cc-filosofi-2019_CSV.zip', '2018': '5009236/base-cc-filosofi-2018_CSV_geo2021.zip', '2017': '4507225/base-filosofi-2017_CSV.zip', '2020c': '6692220/indic-struct-distrib-revenu-2020-COMMUNES_csv.zip', '2016c': '4190006/indic-struct-distrib-revenu-2016-COMMUNES.zip', '2014': '3126432/filo-revenu-pauvrete-menage-2014.zip', '2013': '2388572/filo-revenu-pauvrete-menage-2013.zip', '2014c': '3126151/indic-struct-distrib-revenu-2014-COMMUNES.zip', '2012': '1895078/revenu-pauvrete-menage-2012.zip'}
    for k, h in F.items():
        try:
            b = telecharger(B + h, essais=2, delai=200); z = zipfile.ZipFile(io.BytesIO(b)); N = [[i.filename, i.file_size] for i in z.infolist()]; o[k] = {'taille': len(b), 'fichiers': N[:40]}
            for n, s in N:
                if not n.lower().endswith('.csv') or 'meta' in n.lower(): continue
                t = z.read(n).decode('utf-8-sig', 'replace').splitlines(); e = t[0][:900]
                li = [l[:700] for l in t[1:] if l.replace('"', '').startswith(('06029', '06;', 'FM;', 'FE;', 'F;', 'METRO', '14258;'))][:6]
                if li: o[k][n] = [e, li]
        except Exception as e: o[k] = repr(e)[:120]
    try:
        import openpyxl; o['openpyxl'] = openpyxl.__version__
    except Exception as e: o['openpyxl'] = repr(e)[:60]
    try:
        import xlrd; o['xlrd'] = xlrd.__VERSION__
    except Exception as e: o['xlrd'] = repr(e)[:60]
    return o


@essai
def presse():
    U = ['https://www.france24.com/fr/info-en-continu/20261122-le-pen-attaque-lisnard-et-son-projet-de-broyer-le-code-du-travail', 'https://lessentieldeleco.fr/9804-marine-le-pen-ouvre-le-feu-sur-david-lisnard/', 'https://www.boursorama.com/actualite-economique/actualites/le-pen-attaque-lisnard-et-son-projet-de-broyer-le-code-du-travail-82f4a4e233a69643e4e88bd4476ff5c9']
    o = tenter({u: (lambda u=u: art(u, 7000)) for u in U})
    for u, m in (('https://bonpote.com/instituts-de-sondage-opinion-manipulation/', 'Elnet|Dabi'), ('https://www.monde-diplomatique.fr/2017/05/BENILDE/57494', 'milliard|articles|couvertures|unes |Drahi|sondage')):
        try: x = art(u, 90000); o[u] = [len(x), [x[max(0, i - 260):i + 420] for i in dict.fromkeys(m2.start() // 500 * 500 for m2 in re.finditer(m, x))][:14]]
        except Exception as e: o[u] = repr(e)[:90]
    for u in ('https://elnetwork.fr/chronique/le-rassemblement-pour-la-justice-et-la-verite/', 'https://elnetwork.fr/chronique/fermons-lambassade-des-mollahs-fam/', 'https://elnetwork.fr/?s=lisnard', 'https://elnetwork.fr/?s=dabi'):
        try: x = art(u, 5000); o[u] = x
        except Exception as e: o[u] = repr(e)[:90]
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
# envoi 122 1798363255
