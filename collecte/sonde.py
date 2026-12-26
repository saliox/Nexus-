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


FI = 'https://www.franceinfo.fr/recherche/?request=%s'
def cherche(q, cle, base=FI):
    time.sleep(1.2)
    try: t = texte(telecharger(base % Q(q), essais=2, delai=40))
    except Exception as e: return repr(e)[:80]
    o = {}
    for h, x in re.findall(r'(?s)<a\b[^>]*href="([^"#]+)"[^>]*>(.*?)</a>', t):
        x = propre(html.unescape(re.sub('<[^>]+>', ' ', x)))
        if len(x) > 25 and re.search(cle, x, re.I): o[h] = x[:200]
    return [[x, h] for h, x in o.items()][:10]


@essai
def suites():
    Qs = [('Ciotti port de Nice cartes enquête', 'ciotti'), ('Pavel Durov', 'durov'), ('Cédric Chouviat', 'chouviat'), ('Théo Luhaka', 'th[ée]o'), ('Zineb Redouane', 'redouane'), ('Adama Traoré', 'traor'), ('Steve Maia Caniço', 'steve'), ('Olivio Gomes', 'gomes'), ('Nahel policier assises', 'nahel'), ('Valeurs actuelles rachat', 'valeurs actuelles'), ('Challenges LVMH rachat', 'challenges'), ("L'Opinion LVMH", 'opinion'), ('Paris Match LVMH', 'paris match'), ('Le Parisien vente Bolloré', 'parisien'), ('Marianne vente Kretinsky', 'marianne'), ('BFM CMA CGM', 'cma'), ('Alexis Kohler non-lieu', 'kohler'), ('Lactalis salmonelle Craon', 'lactalis|craon'), ('Eric Piolle fête des Tuiles', 'piolle'), ('Prisma Media vente', 'prisma'), ('M6 vente groupe', 'm6'), ('Europe 1 Lagardère Bolloré propriétaire', 'europe 1|lagard'), ('La Provence CMA CGM', 'provence')]
    return {q: cherche(q, c) for q, c in Qs}


@essai
def pages_():
    U = ['https://www.franceinfo.fr/politique/les-republicains/la-metropole-de-nice-dirigee-par-eric-ciotti-a-ete-perquisitionnee_6909293.html', 'https://xn--avote-xra.fr/medias', 'https://presidentielle-france.fr/medias/', 'https://lucideinfo.fr/proprietaires', 'https://www.vie-publique.fr/eclairage/18662-notre-dame-des-landes-la-fin-du-projet-daeroport', 'https://www.lagazettefrance.fr/article/eric-ciotti-entendu-dans-une-enquete-sur-des-soupcons-de-fichage', 'https://www.lagazettefrance.fr/article/le-fondateur-de-telegram-pavel-durov-a-quitte-temporairement-la-france-pour-dubai', 'https://www.lagazettefrance.fr/article/le-fondateur-de-telegram-pavel-durov-a-reconnu-devant-les-juges-la-gravite-des-faits-reproches-a-la-messagerie']
    return tenter({u: (lambda u=u: art(u, 9000)) for u in U})


@essai
def liens_medias():
    o = {}
    for u in ('https://xn--avote-xra.fr/medias', 'https://presidentielle-france.fr/medias/', 'https://lucideinfo.fr/proprietaires'):
        try:
            t = texte(telecharger(u, essais=1, delai=60)); o[u] = [[propre(html.unescape(re.sub('<[^>]+>', ' ', x)))[:120], h] for h, x in re.findall(r'(?s)<a\b[^>]*href="(https?://[^"]+)"[^>]*>(.*?)</a>', t)][:200]
        except Exception as e: o[u] = repr(e)[:100]
    return o


@essai
def durov_ciotti():
    o = {}
    for q, c in (('Ciotti port de Nice cartes enquête', '6909293|2988506'), ('Pavel Durov', '7324476|7020596')):
        t = texte(telecharger(FI % Q(q), delai=40))
        for h in dict.fromkeys(re.findall(r'href="([^"#]+)"', t)):
            if re.search(c, h): h = h if h.startswith('http') else 'https://www.franceinfo.fr' + h; o[h] = art(h, 3500)
    return o


@essai
def acheteurs():
    R = {}
    for s in ['010000000', '010203040', '111111111', '130001902', '130005978', '130005986', '130013725', '130014103', '130014111', '130014152', '130015340', '130015357', '130015373', '130015381', '130015399', '130015407', '130015423', '130015431', '130015480', '130016405', '130016421', '130016512', '130016918', '130023450', '150000222', '150000255', '150000263', '150000289', '150000792', '150000800', '150000818', '150001055', '150001063', '150001360', '150001618', '151000023', '151000031', '152000428', '152000469', '153000039', '154000053', '157000084', '157000308', '180014045', '200041309', '213303159', '219500016', '617227202', '635900034', '645520164', 'nullnull', 'nullnull2']:
        time.sleep(.25)
        try: x = j('https://recherche-entreprises.api.gouv.fr/search?q=%s&page=1&per_page=1' % s)['results']; R[s] = x[0].get('nom_complet') if x and x[0]['siren'] == s else None
        except Exception as e: R[s] = repr(e)[:60]
    return R


@essai
def annexe_po():
    from pathlib import Path
    d = json.loads((Path(__file__).resolve().parents[1] / 'redaction' / 'referendums.json').read_text()); u = d['sources']['po']['url']; return [u, art(u, 9000)]


def lancer(g):
    t = time.time()
    try: S[g.__name__] = g()
    except Exception as e:
        import traceback; S[g.__name__] = f'{type(e).__name__} {e}' + traceback.format_exc()[-900:]
    print(g.__name__, round(time.time() - t), 's', file=sys.stderr); S[g.__name__ + '_s'] = round(time.time() - t)


with ThreadPoolExecutor(7) as x: list(x.map(lancer, P))
open('sonde.json', 'w').write('{}'); print(json.dumps(S, ensure_ascii=False, indent=1, default=str))
#
# envoi 113 1798292270
