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


def resultats(q, cle, base='https://www.franceinfo.fr/recherche/?request=%s', site='https://www.franceinfo.fr'):
    time.sleep(1); t = texte(telecharger(base % Q(q), essais=2, delai=40)); o = {}
    for h, x in re.findall(r'(?s)<a\b[^>]*href="([^"#]+)"[^>]*>(.*?)</a>', t):
        x = propre(html.unescape(re.sub('<[^>]+>', ' ', x)))
        if len(x) > 25 and re.search(cle, x, re.I) and 'request=' not in h: o[h if h.startswith('http') else site + h] = x[:180]
    return o


@essai
def recherche():
    o = {}
    for q, c in (('C8 NRJ 12 fin de diffusion TNT', 'c8|nrj'), ('C8 dernier jour antenne février 2025', 'c8'), ('Chérie 25 RMC Life', 'rmc life|ch.rie'), ('Télé 7 Jours CMI France vente', 'télé 7'), ('Brut CMA CGM rachat', 'brut'), ('T18 chaîne Kretinsky', 't18'), ('Novo19 Ouest-France', 'novo'), ('Notre-Dame-des-Landes projet abandonné Premier ministre annonce', 'landes'), ('abandon aéroport Notre-Dame-des-Landes 17 janvier 2018', 'landes'), ('Piolle cassation pourvoi Fête des Tuiles', 'piolle')):
        try: o[q] = resultats(q, c)
        except Exception as e: o[q] = repr(e)[:80]
    for q, c in (('Télé 7 Jours', 'télé 7'), ('Chérie 25 RMC Life', 'rmc life|ch.rie'), ('Brut CMA', 'brut'), ('C8 NRJ12', 'c8|nrj')):
        for b in ('https://www.cbnews.fr/recherche?search_api_fulltext=%s', 'https://www.cbnews.fr/search/node?keys=%s'):
            try: o['cb ' + b[24:34] + q] = resultats(q, c, b, 'https://www.cbnews.fr')
            except Exception as e: o['cb ' + b[24:34] + q] = repr(e)[:80]
    return o


@essai
def lus():
    o = {}
    for q, c in (('C8 NRJ 12 fin de diffusion TNT', 'c8|nrj'), ('Chérie 25 RMC Life', 'rmc life|ch.rie'), ('Brut CMA CGM rachat', 'brut'), ('T18 chaîne Kretinsky', 't18'), ('Notre-Dame-des-Landes projet abandonné Premier ministre annonce', 'aband|renonc|projet'), ('Piolle cassation pourvoi Fête des Tuiles', 'cassation|pourv')):
        try: R = resultats(q, c)
        except Exception: continue
        for h in list(R)[:3]:
            try: o[h] = art(h, 1500)
            except Exception as e: o[h] = repr(e)[:80]
    return o


@essai
def annexe():
    t = art('https://www.pressesdesciencespo.fr/resources/titles/27246100996600/extras/Referendum_Annexes237.pdf', 400000)
    i = t.find('1793'); return [len(t), t[max(0, i - 1500):i + 6500]]


@essai
def alsace():
    from commun import telecharger as T
    x = json.loads(texte(T('https://www.data.gouv.fr/api/1/datasets/referendum-du-7-avril-2013-alsace-resultats-572264/')))
    o = [[r['title'], r['url'], r['format']] for r in x['resources']]; out = [o]
    for t, u, f in o:
        if f in ('csv', 'txt'): out.append(texte(T(u))[:1500])
        elif f in ('xls', 'xlsx'):
            try:
                import tableur; out.append(str(tableur.lire(T(u)))[:3000])
            except Exception as e: out.append(repr(e)[:200])
    return out


def lancer(g):
    t = time.time()
    try: S[g.__name__] = g()
    except Exception as e:
        import traceback; S[g.__name__] = f'{type(e).__name__} {e}' + traceback.format_exc()[-900:]
    print(g.__name__, round(time.time() - t), 's', file=sys.stderr); S[g.__name__ + '_s'] = round(time.time() - t)


with ThreadPoolExecutor(7) as x: list(x.map(lancer, P))
open('sonde.json', 'w').write('{}'); print(json.dumps(S, ensure_ascii=False, indent=1, default=str))
#
# envoi 115 1798292608
