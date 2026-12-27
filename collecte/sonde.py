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
def liens():
    def f(q):
        L = {}
        for p in (1, 2):
            try:
                t = texte(telecharger('https://www.lagazettefrance.fr/recherche?q=' + Q(q) + ('&page=%d' % p if p > 1 else ''), essais=1, delai=40))
                for b in re.split(r'(?=<a\b[^>]*href="[^"]*/article/)', t)[1:]:
                    u = re.search(r'/article/([^"?]+)', b).group(1); d = re.search(r'\d\d/\d\d/20\d\d', b[:2500]); L.setdefault(u, d.group(0) if d else '?')
                    if L[u] == '?' and d: L[u] = d.group(0)
            except Exception as e: L[repr(e)[:50]] = p
            time.sleep(.5)
        return L
    QS = ['condamné maire prison sursis', 'député condamné', 'sénateur condamné', 'mis en examen maire', 'mis en examen député', 'ancien ministre jugé', 'parquet national financier enquête', 'relaxé maire', 'renvoyé tribunal correctionnel élu', 'non-lieu ministre', 'corruption procès', "trafic d'influence", 'fraude fiscale condamné', 'blanchiment entreprise', 'travail dissimulé condamné', 'homicides involontaires entreprise condamnée', 'pollution entreprise condamnée', 'emplois fictifs', 'harcèlement sexuel élu condamné', 'Cour de justice de la République', 'HATVP signalement', 'financement campagne enquête', 'favoritisme condamné', 'détournement de fonds publics condamné', 'abus de confiance élu', 'perquisition mairie', 'perquisition siège entreprise', 'amende record autorité', 'scandale sanitaire', 'Proglio', 'Romanet Caisse des dépôts', "Bardella juge d'instruction", 'Al-Khelaïfi prise illégale', 'maire de Tarbes', 'Loustau Chatillon', 'région président jugé', 'travail forcé enquête', 'esclavage champagne vendanges', 'violences sexuelles prêtre établissement', 'EHPAD maltraitance condamné', 'crèches privées enquête', 'logement insalubre marchand de sommeil élu', 'Kering', 'Lactalis', 'Stellantis enquête', 'Amazon France condamné', 'Ubisoft', 'Boeing Airbus enquête', 'Nestlé enquête', 'PFAS condamné', 'glyphosate', 'amiante procès', 'SNCF condamnée', 'RATP condamnée', 'EDF condamnée', 'Veolia', 'Bouygues condamné', 'Lidl condamné', 'Leclerc amende', 'Intermarché amende']
    with ThreadPoolExecutor(4) as x: return dict(zip(QS, x.map(f, QS)))


def lancer(g):
    t = time.time()
    try: S[g.__name__] = g()
    except Exception as e:
        import traceback; S[g.__name__] = f'{type(e).__name__} {e}' + traceback.format_exc()[-900:]
    print(g.__name__, round(time.time() - t), 's', file=sys.stderr); S[g.__name__ + '_s'] = round(time.time() - t)


with ThreadPoolExecutor(7) as x: list(x.map(lancer, P))
open('sonde.json', 'w').write('{}'); print(json.dumps(S, ensure_ascii=False, indent=1, default=str))
#
# envoi 134 1798397018
