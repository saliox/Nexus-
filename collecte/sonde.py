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
    U = ['https://www.tribunal-de-paris.justice.fr/sites/default/files/2023-05/2305015_CJIP%20GDE_5.pdf', 'https://www.tribunal-de-paris.justice.fr/sites/default/files/2023-05/230517_CP%20CJIP%20GDE%20pour%20diffusion.pdf', 'https://www.tribunal-de-paris.justice.fr/sites/default/files/2021-12/CJIP%20LVMH.pdf', 'https://www.agence-francaise-anticorruption.gouv.fr/files/files/CJIP%20LVMH_Ordonnance%20de%20validation.pdf']
    return {u: art(u, 14000) for u in U}


@essai
def fi():
    o = {}
    for q, c in (('Alain Lambert Nonant-le-Pin appel', 'lambert|nonant'), ('Henri Proglio EDF consultants jugement', 'proglio'), ('Caisse des dépôts Romanet Jouyet favoritisme', 'romanet|jouyet|caisse-des-depots'), ('Orpea Biot jugement', 'biot|orpea-l-ex|noy'), ('Gérard Trémège maire de Tarbes', 'tremege|maire-de-tarbes|maire-lr-de-tarbes'), ('Hugues Renson PSG', 'renson'), ('Pierre-Edouard Stérin tribunal', 'sterin'), ('Serge Letchimy', 'letchimy'), ('Didier Raoult mise en examen', 'raoult'), ('Lecornu enquête favoritisme exposition', 'lecornu'), ('Philippe Tabarot enquête', 'tabarot'), ('Orpea délit initié procès', 'orpea'), ('People & Baby plainte', 'people'), ('Lagardère mis en examen', 'lagardere'), ('Rassemblement national Bardella Anticor emploi fictif', 'bardella.*(anticor|emploi|assistant|plainte)'), ('Olivier Bouygues chasse', 'bouygues')):
        time.sleep(1)
        try: t = texte(telecharger('https://www.franceinfo.fr/recherche/?request=%s' % Q(q), delai=40))
        except Exception as e: o[q] = repr(e)[:80]; continue
        o[q] = [h for h in dict.fromkeys(x for x in re.findall(r'href="([^"#]+)"', t) if re.search(c, x) and 'recherche' not in x and '.html' in x)][:9]
    return o


@essai
def fb():
    o = {}
    for q, c in (('Alain Lambert Nonant appel', 'lambert|nonant'), ('Orpea Biot', 'biot|orpea'), ('Trémège appel', 'tremege'), ('Proglio', 'proglio'), ('Romanet Caisse des dépôts', 'romanet|caisse')):
        for b in ('https://www.francebleu.fr/recherche?q=', 'https://www.ici.fr/recherche?q=', 'https://france3-regions.franceinfo.fr/recherche?q='):
            try:
                u = b + Q(q)
                if not permis(u): o[u] = 'robots'; continue
                t = texte(telecharger(u, essais=1, delai=30)); o[u] = [h for h in dict.fromkeys(re.findall(r'href="([^"#]+)"', t)) if re.search(c, h)][:9] or len(t)
            except Exception as e: o[u] = repr(e)[:60]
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
# envoi 140 1798397999
