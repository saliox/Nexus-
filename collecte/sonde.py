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

PO = 'https://poligraph.fr/affaires'
PAGES = ['https://www.france24.com/fr/info-en-continu/20260519-agression-et-harc%C3%A8lement-sexuels-fran%C3%A7ois-asselineau-renvoy%C3%A9-en-proc%C3%A8s', 'https://www.franceinfo.fr/politique/francois-asselineau/info-franceinfo-francois-asselineau-finalement-renvoye-devant-le-tribunal-correctionnel-notamment-pour-harcelement-sexuel-et-agressions-sexuelles-sur-deux-collaborateurs_8002061.html',
    'https://www.lyoncapitale.fr/actualite/lyon-la-condamnation-pour-violences-du-depute-lfi-raphael-arnault-confirmee', 'https://www.lyonmag.com/article/148734/le-depute-lfi-raphael-arnault-definitivement-condamne-pour-violences-volontaires-en-reunion-a-lyon',
    'https://www.france24.com/fr/info-en-continu/20211208-son-pourvoi-rejet%C3%A9-georges-tron-d%C3%A9finitivement-condamn%C3%A9-pour-viol-et-agressions-sexuelles', 'https://www.ici.fr/hauts-de-france/pas-de-calais-62/mort-de-27-migrants-dans-la-manche-la-cour-de-cassation-rejette-le-recours-des-militaires-8030900', 'https://www.ici.fr/hauts-de-france/pas-de-calais-62/calais/naufrage-de-31-migrants-dans-la-manche-en-novembre-2021-un-premier-proces-s-ouvre-ce-mardi-a-paris-7097772',
    'https://www.lessentiel.lu/fr/story/nice-ciotti-balance-estrosi-a-la-justice-pour-ses-notes-de-frais-103634624', 'https://www.planet.fr/nice-enquete-ouverte-pour-detournement-de-fonds-publics-la-guerre-ciotti-estrosi-continue.2999270.817022.html',
    'https://informations.handicap.fr/a-l-ex-ministre-d-abad-mis-en-examen-pour-tentative-de-viol-36709.php', 'http://www.gaullisme.fr/2018/03/27/chambres-a-gaz-qualifiees-de-detail-jean-marie-le-pen-definitivement-condamne/', 'https://www.france24.com/fr/info-en-continu/20221207-emploi-fictif-%C3%A0-l-assembl%C3%A9e-dix-mois-avec-sursis-pour-jean-christophe-lagarde-udi']
FICHES = ['didier-robert-2-emplois-fictifs-de-la-region-reunion', 'franck-marlin-relaxe-dans-le-dossier-de-l-indemnite-versee-a-un-ancien-adjoint', 'sebastien-delogu-renvoi-en-correctionnelle-de-sebastien-delogu-pour-recel-de-vol-et-atteinte-a-la-vie-privee', 'relaxe-de-mathilde-hignet-dans-le-proces-en-diffamation-intente-par-le-canon-francais', 'isabelle-perigault-prise-illegale-interets-favoritisme-soubes-le-pouget']


@essai
def pages():
    with ThreadPoolExecutor(5) as X: return dict(X.map(lambda h: (h, lu(h)), PAGES))


def toile(h):
    t = texte(telecharger(h, essais=1, delai=40)); return [[u, propre(html.unescape(re.sub('<[^>]+>', ' ', x)))[:200]] for u, x in re.findall(r'(?s)<a\b[^>]*href="([^"]+)"[^>]*>(.*?)</a>', t)]


@essai
def fiches(): return tenter({f: (lambda f=f: [lu(f'{PO}/{f}')[:3500], [x for x in toile(f'{PO}/{f}') if x[0].startswith('http') and 'poligraph' not in x[0]][:12]]) for f in FICHES})


@essai
def pistes(): return tenter({n: (lambda n=n: [x for x in toile(f'{PO}?page={n}') if '/affaires/' in x[0]]) for n in range(1, 18)})


@essai
def jeux(): return tenter({q: (lambda q=q: dg(q, 4)) for q in ['élections agrégées', 'élections européennes 2024', 'élection présidentielle 2022 résultats définitifs', 'élections législatives 2024 résultats définitifs', 'APL médecins généralistes', 'détenus prison', 'délinquance enregistrée communale', 'contrôle sanitaire eau', 'prénoms', 'comptes sécurité sociale']})


@essai
def eau():
    x = j('https://www.data.gouv.fr/api/1/datasets/5cf8d9ed8b4c4110294c841d/'); L = [[r['title'], r['format'], (r.get('filesize') or 0) // 10**6, r['url']] for r in x['resources']]; out = {'liste': L[:9]}
    b = telecharger(next(u[3] for u in L if '2025' in u[0] and u[1] == 'zip'), delai=400); z = zipfile.ZipFile(io.BytesIO(b)); out['noms'] = [[i.filename, i.file_size // 10**6] for i in z.infolist()]
    for i in z.infolist():
        with z.open(i) as f: out[i.filename] = [f.readline().decode('utf-8', 'replace')[:900] for _ in range(3)]
        if len(out) > 8: break
    return out


@essai
def delits():
    x = j('https://www.data.gouv.fr/api/1/datasets/621df2954fa5a3b5a023e23c/'); L = [[r['title'], r['format'], (r.get('filesize') or 0) // 10**6, r['url']] for r in x['resources']]; out = {'liste': L}
    for r in L:
        if r[1] in ('csv', 'csv.gz', 'gz') or '.csv' in r[3]:
            b = telecharger(r[3], delai=300); b = gzip.decompress(b) if b[:2] == b'\x1f\x8b' else b; t = b[:3000].decode('utf-8', 'replace'); out[r[0]] = [len(b) // 10**6, t.split('\n')[:4]]
            if 'ommunale' in r[0] or 'COM' in r[0]: R = csv.DictReader(io.StringIO(b.decode('utf-8', 'replace')), delimiter=';'); out['falaise'] = [l for l in R if '14258' in l.values()][-20:]
    return out


@essai
def circo():
    import openpyxl
    x = j('https://www.data.gouv.fr/api/1/datasets/5369a160a3a729239d2065bc/'); u = next(r['url'] for r in x['resources'] if r['format'] == 'xlsx'); w = openpyxl.load_workbook(io.BytesIO(telecharger(u)), read_only=True); return {s.title: [[c for c in l] for l in list(s.iter_rows(values_only=True))[:5]] for s in w}


@essai
def insee2():
    out = {}
    for ids in ('001710986', '010777621', '010777616', '001565195', '000822484', '001763852', '010751378', '001686743'): out[ids] = tenter({'x': lambda: bdm(ids, '2025')[-700:]})
    return out


def lancer(g):
    t = time.time()
    try: S[g.__name__] = g()
    except Exception as e: S[g.__name__] = f'{type(e).__name__} {e}'
    print(g.__name__, round(time.time() - t), 's', file=sys.stderr)


with ThreadPoolExecutor(7) as x: list(x.map(lancer, P))
open('sonde.json', 'w').write('{}'); print(json.dumps(S, ensure_ascii=False, indent=1, default=str))
