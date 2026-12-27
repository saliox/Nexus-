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



def notice_pdf(u):
    import tempfile, subprocess
    from pathlib import Path
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / 'n.pdf'; p.write_bytes(telecharger(u, essais=2, delai=90))
        return subprocess.run(['pdftotext', '-layout', '-enc', 'UTF-8', str(p), '-'], capture_output=True, timeout=60).stdout.decode('utf-8', 'replace')


@essai
def notices():
    o = {}; B = 'https://www.commission-des-sondages.fr'
    t = texte(telecharger(B + '/notices/', delai=60))
    L = [(i, propre(html.unescape(re.sub('<[^>]+>', ' ', x)))) for i, x in re.findall(r'<a href="/medias/fichiers/add/(\d+)"[^>]*>(.*?)</a>', t, re.S)]
    o['ifop'] = [x for x in L if re.search('ifop', x[1], re.I)][:60]
    for n in ('2431', '2450', '2454', '2467', '2416', '2376'):
        x = next((x for x in L if x[1].startswith(n)), None)
        if not x: o[n] = 'absente'; continue
        try: s = re.sub(r'[ \t]+', ' ', notice_pdf(f'{B}/medias/fichiers/add/{x[0]}')); o[n] = [x, len(s), re.sub(r'\n\s*\n+', '\n', s)[:14000]]
        except Exception as e: o[n] = [x, repr(e)[:120]]
    return o


@essai
def presse():
    U = ['https://www.franceinfo.fr/elections/un-premier-sondage-donne-david-lisnard-au-second-tour-de-l-election-presidentielle-s-il-est-le-candidat-unique-de-la-droite-et-du-centre_8310714.html',
         'https://www.sudradio.fr/linvite-politique/gouvernement-la-pire-des-erreurs-serait-de-faire-du-en-meme-temps-affirme-david-lisnard',
         'https://www.lejdd.fr/politique/presidentielle-lancien-ministre-macroniste-guillaume-kasbarian-rallie-david-lisnard-190623',
         'https://actu.orange.fr/politique/presidentielle-2027-deux-deputes-macronistes-rallient-david-lisnard-un-camouflet-pour-gabriel-attal-l-express-via-6medias-CNT000002ue76D.html',
         'https://www.economiematin.fr/david-lisnard-bruno-le-maire-salue-candidature-presidentielle',
         'https://bonpote.com/instituts-de-sondage-opinion-manipulation/',
         'https://fr.news.yahoo.com/attaqu%C3%A9-rn-centre-lisnard-ne-200646549.html',
         'https://actu.orange.fr/france/cannes-vitrine-de-la-quot-rigueur-benefique-quot-de-david-lisnard-CNT000002u1OsJ.html',
         'https://www.sudradio.fr/societe/cannes-vitrine-de-la-rigueur-benefique-de-david-lisnard',
         'https://www.unenouvelleenergie.fr/questions/que-reproche-t-on-a-david-lisnard/',
         'https://entrevue.fr/entrevue/bfmtv-cnews-lci-franceinfo-qui-beneficie-du-plus-de-temps-de-parole/',
         'https://www.acrimed.org/Voter-Melenchon-c-est-elire-Le-Pen-les-medias-en',
         'https://www.middleeasteye.net/news/leading-french-presidential-candidate-criticised-over-israel-ties']
    return tenter({u: (lambda u=u: art(u, 9000)) for u in U})


@essai
def temps():
    o = {}
    for u in ('https://tempsdeparole.org/', 'https://tempsdeparole.org/methode/', 'https://tempsdeparole.org/personnalites/', 'https://www.arcom.fr/se-documenter/espace-juridique/textes-juridiques/recommandation-election-presidentielle-2027', 'https://www.arcom.fr/nos-missions/garantir-le-pluralisme-et-la-cohesion-sociale/pluralisme-et-elections', 'https://www.arcom.fr/recherche?search_api_fulltext=pr%C3%A9sidentielle+2027'):
        try: t = texte(telecharger(u, essais=1, delai=40)); o[u] = [propre(html.unescape(re.sub('<[^>]+>', ' ', re.sub(r'(?s)<(script|style).*?</\\1>', ' ', t))))[:5000], [h for h in dict.fromkeys(re.findall(r'href="([^"]+)"', t)) if re.search('2027|presidentielle|lisnard|bfm|methode|api|json|csv', h, re.I)][:40]]
        except Exception as e: o[u] = repr(e)[:100]
    return o


@essai
def filosofi():
    o = {}
    K = {d['identifier']: d for d in json.loads(telecharger('https://api.insee.fr/melodi/catalog/all', delai=90))}
    o['melodi'] = {k: [d.get('title', [{}])[0].get('content'), [p.get('accessURL') for p in d.get('product', [])][:3], d.get('temporal')] for k, d in K.items() if 'FILO' in k.upper() or 'pauvret' in json.dumps(d, ensure_ascii=False).lower()}
    for u in ('https://www.insee.fr/fr/statistiques/8986545?geo=COM-06029', 'https://www.insee.fr/fr/statistiques/8986545', 'https://www.insee.fr/fr/statistiques/7756855?sommaire=7756859', 'https://www.insee.fr/fr/statistiques/6692212', 'https://www.insee.fr/fr/statistiques/6036907', 'https://www.insee.fr/fr/statistiques/5009236', 'https://www.insee.fr/fr/statistiques/4507225', 'https://www.insee.fr/fr/statistiques/4190006', 'https://www.insee.fr/fr/statistiques/3560121', 'https://www.insee.fr/fr/statistiques/3126151', 'https://www.insee.fr/fr/statistiques/2388572', 'https://www.insee.fr/fr/statistiques/1895078', 'https://www.insee.fr/fr/statistiques/2011101?geo=COM-06029'):
        try: t = texte(telecharger(u, essais=1, delai=60)); x = propre(html.unescape(re.sub('<[^>]+>', ' ', re.sub(r'(?s)<(script|style).*?</\\1>', ' ', t)))); i = x.find('pauvret'); o[u] = [(re.search(r'<title>(.*?)</title>', t, re.S) or ['', '?'])[1].strip()[:160], [h for h in dict.fromkeys(re.findall(r'href="([^"]+)"', t)) if re.search(r'\.(zip|xls|xlsx|csv)$|filosofi', h, re.I)][:12], x[max(0, i - 200):i + 1500]]
        except Exception as e: o[u] = repr(e)[:100]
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
# envoi 120 1798362758
