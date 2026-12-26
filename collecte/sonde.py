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
def carte_medias():
    o = {}
    for u in ('https://api.github.com/repos/mdiplo/Medias_francais/commits?per_page=8', 'https://api.github.com/repos/mdiplo/Medias_francais/contents/', 'https://api.github.com/repos/mdiplo/Medias_francais/branches'):
        try: x = json.loads(texte(telecharger(u, essais=1, delai=40))); o[u] = [[c.get('name') or c['commit']['message'][:120], (c.get('commit') or {}).get('committer', {}).get('date') or c.get('size')] for c in x]
        except Exception as e: o[u] = repr(e)[:100]
    for n in ('README.md',):
        try: o[n] = texte(telecharger('https://raw.githubusercontent.com/mdiplo/Medias_francais/master/' + n))[:4000]
        except Exception as e: o[n] = repr(e)[:100]
    try:
        t = texte(telecharger('https://www.acrimed.org/Medias-francais-qui-possede-quoi', delai=60)); o['acrimed'] = propre(html.unescape(re.sub('<[^>]+>', ' ', re.sub(r'(?s)<(script|style).*?</\\1>', ' ', t))))[:7000]; o['liens'] = [h for h in dict.fromkeys(re.findall(r'(?:href|src)="([^"]+)"', t)) if re.search(r'pdf|png|jpg|git|tsv|csv|diplomatique|carte', h)][:60]
    except Exception as e: o['acrimed'] = repr(e)[:100]
    return o


@essai
def articles():
    U = ['https://www.letemps.ch/economie/les-magazines-challenges-sciences-et-avenir-et-la-recherche-passent-aux-mains-de-lvmh', 'https://www.lvmh.com/fr/publications/lvmh-acquires-les-editions-croque-futur', 'https://www.cbnews.fr/medias/unify-group-finalise-rachat-sciences-avenir-recherche', 'https://www.cbnews.fr/medias/vente-valeurs-actuelles-trio-investisseurs-dont-pierre-edouard-sterin-finalisee', 'https://www.cbnews.fr/node/98944', 'https://www.louishachettegroup.com/en/press-releases-lhg/louis-hachette-group-announces-the-sale-of-prisma-medias-luxury-division-and-vivendis-acquisition-of-a-stake-in-prisma-group/',
         'https://www.cbnews.fr/node/99464', 'https://www.pressenza.com/fr/2026/08/medias-francais-qui-possede-quoi-2/', 'https://www.arcom.fr/presse/television-numerique-terrestre-nationale-les-resultats-de-la-preselection', 'https://www.europe1.fr/node/173726',
         'https://france3-regions.franceinfo.fr/auvergne-rhone-alpes/isere/grenoble/allez-vous-demissionner-un-conseil-municipal-sous-tension-a-grenoble-apres-la-condamnation-d-eric-piolle-pour-favoritisme-2845724.html']
    return tenter({u: (lambda u=u: art(u, 5000)) for u in U})


@essai
def franceinfo():
    """Les adresses complètes viennent de la recherche du site."""
    o = {}
    for q, c in (('Ciotti port de Nice cartes enquête', '6909293'), ('Alexis Kohler non-lieu', '8206445'), ('Lactalis salmonelle Craon', '2876294'), ('Eric Piolle fête des Tuiles', '2845724|2835206|2834930'), ('Cédric Chouviat', '8254462'), ('Théo Luhaka', '6313650'), ('Zineb Redouane', '3067927'), ('Olivio Gomes', '3460583|8288852'), ('Nahel policier assises', '8295785'), ('Elimas', '7317459'), ('Olivier Dussopt', '3104731'), ('Notre-Dame-des-Landes abandon Édouard Philippe', 'abandon|landes')):
        time.sleep(1)
        try: t = texte(telecharger('https://www.franceinfo.fr/recherche/?request=%s' % Q(q), delai=40))
        except Exception as e: o[q] = repr(e)[:80]; continue
        for h in list(dict.fromkeys(x for x in re.findall(r'href="([^"#]+)"', t) if re.search(c, x) and 'recherche' not in x))[:3]:
            h = h if h.startswith('http') else 'https://www.franceinfo.fr' + h
            try: o[h] = art(h, 3800)
            except Exception as e: o[h] = repr(e)[:80]
    return o


@essai
def ndl():
    o = {}
    for u in ('https://www.gouvernement.fr/partage/9874-declaration-du-premier-ministre-sur-notre-dame-des-landes', 'https://www.vie-publique.fr/discours/204720-declaration-de-m-edouard-philippe-premier-ministre-sur-la-decision-daban', 'https://www.vie-publique.fr/recherche?search_api_fulltext=notre-dame-des-landes+abandon', 'https://www.vie-publique.fr/eclairage/18662-notre-dame-des-landes'):
        try: t = texte(telecharger(u, essais=1, delai=40)); o[u] = [propre(html.unescape(re.sub('<[^>]+>', ' ', re.sub(r'(?s)<(script|style).*?</\\1>', ' ', t))))[:1500], [h for h in dict.fromkeys(re.findall(r'href="([^"]+)"', t)) if 'landes' in h][:12]]
        except Exception as e: o[u] = repr(e)[:80]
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
# envoi 114 1798292430
