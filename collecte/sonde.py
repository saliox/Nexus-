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


T0, C0, PS, CJ, GF = 'https://www.tribunal-de-paris.justice.fr/sites/default/files/', 'https://www.cours-appel.justice.fr/sites/default/files/', 'https://www.publicsenat.fr/actualites/', 'https://www.leclubdesjuristes.com/en-bref/', 'https://www.lagazettefrance.fr/article/'
PAGES = [T0 + '2026-04/CP2026.02.2616%C3%A8mechambre_0.pdf', T0 + '2026-10/CP%202026.10.01%2031%C3%A8me%20chambre.pdf', T0 + '2026-10/CP%202026.09.28%2031%C3%A8me%20chambre.pdf', C0 + '2024-03/Communiqu%C3%A9%20de%20presse%20-%20d%C3%A9lib%C3%A9r%C3%A9%20WILDENSTEIN.pdf', C0 + '2024-03/Communiqu%C3%A9%20arr%C3%AAt%205-7_Cartel_jambons_2.pdf',
    GF + 'le-senateur-d-extreme-droite-stephane-ravier-condamne-dans-un-dossier-juge-dans-un-autre', 'https://madeinmarseille.net/actualite/196354-stephane-ravier-condamne-en-appel-pour-lembauche-de-son-fils-a-la-mairie-des-13-14/', 'https://madeinmarseille.net/politique/municipales-2026/196708-candidate-sur-la-liste-rn-sandrine-dangio-est-condamne-par-la-justice/',
    CJ + 'frejus-david-rachline-relaxe-pour-prise-illegale-dinterets-13994/', GF + 'prise-illegale-d-interets-le-parquet-fait-appel-de-la-relaxe-du-rn-david-rachline', PS + 'politique/david-rachline-maire-rn-de-frejus-devant-la-justice-pour-prise-illegale-dinteret',
    'https://fr.timesofisrael.com/le-depute-lfi-sebastien-delogu-condamne-pour-recel-et-publication-de-documents-prives/amp/', CJ + 'affaire-des-sondages-de-lelysee-claude-gueant-condamne-a-un-an-de-prison-avec-sursis-en-appel-12809/', 'https://latele.ch/articles/claude-gueant-condamne-en-appel-a-un-an-de-prison-avec-sursis',
    'https://www.europe1.fr/politique/fonds-marianne-le-parquet-national-financier-ouvre-une-information-judiciaire-4181397', 'https://www.senat.fr/rap/r22-829-1/r22-829-1-syn.pdf', PS + 'politique/fonds-marianne-tout-savoir-sur-la-commission-denquete-du-senat',
    'https://www.conseil-etat.fr/fr/arianeweb/CE/decision/2026-05-07/502487', 'https://www.quechoisir.org/actualite-depakine-victoire-emblematique-pour-une-famille-de-victimes-n131134/', 'https://www.lequotidiendumedecin.fr/actu-medicale/medicament/depakine-sanofi-condamne-indemniser-une-victime-lanceuse-dalerte',
    PS + 'politique/fondation-hamon-rejuge-pour-prise-illegale-d-interets-l-ex-depute-andre-santini', PS + 'politique/corruption-le-senateur-philippe-kaltenbach-condamne-a-un-an-de-prison-ferme-75406', PS + 'non-classe/alliot-marie-mise-en-examen-pour-avoir-aide-une-association-proche-de-son-pere']


@essai
def pages():
    with ThreadPoolExecutor(5) as X: return dict(X.map(lambda h: (h, lu(h)), PAGES))


@essai
def cherche():
    N = ['Georges Tron', 'Damien Abad', 'El Guerrab', 'Julien-Laferrière', 'Peyrat', 'Alliot-Marie', 'Orpea', 'Ubisoft', 'Santini', 'Kaltenbach', 'Delogu', 'Jean-Marie Le Pen condamné', 'Trévise', 'Cambadélis', 'Wauquiez', 'Bédier', 'Pénicaud', 'Hulot', 'Baupin', 'Dassault Corbeil', 'Tapie', 'Nestlé', 'Rachline', 'Bardella', 'Thomas Portes', 'Levothyrox']
    f = lambda n: (n, {'ps': liens('https://www.publicsenat.fr/recherche?q=' + Q(n), n.split()[-1][:7]), 'cj': liens('https://www.leclubdesjuristes.com/?s=' + Q(n), n.split()[-1][:7] if n != 'Jean-Marie Le Pen condamné' else 'pen')})
    with ThreadPoolExecutor(4) as X: return dict(X.map(f, N))


@essai
def sru():
    r = j('https://www.data.gouv.fr/api/1/datasets/6564969d3579e21795ebd378/')['resources']; u = [x['url'] for x in r if x['format'] == 'csv']; t = texte(telecharger(u[0])); L = t.split('\n')
    return [[[x['title'], x['format'], x['url']] for x in r], len(L), L[:6], [l for l in L if 'Falaise' in l or ';Nice;' in l or 'FALAISE' in l][:4], L[700:703]]


@essai
def probite():
    f = lambda d: j(EC + d + '/exports/json'); N = f('atteintes-a-la-probite-dans-les-decisions-de-justice-donnees-nationales-agregees-2021-2025'); net = lambda l: {k: v for k, v in l.items() if v is not None and not k.startswith(('periode_', 'statut_', 'latitude', 'longitude', 'type_point', 'source_', 'niveau_'))}
    V = {}
    for l in N: V.setdefault(l['vue'], []).append(net(l))
    P = f('ssmsi-afa-atteintes-a-la-probite0')
    return {'vues': {k: [len(x), x[:14]] for k, x in V.items()}, 'police': [[l['num_departement_commission'], l['nombre_total_infractions_departement'], l['taux'], l['population_moyenne_reference']] for l in P][:120], 'police2': [net(l) for l in P if l.get('famille_natinf')][:60], 'police3': [net(l) for l in P if l.get('sous_groupe_infraction') or l.get('groupe_infraction') or l.get('corruption')][:12], 'meta': {d: (lambda m: [m.get('title'), re.sub('<[^>]+>', ' ', m.get('description') or '')[:900]])(j(EC + d)['metas']['default']) for d in ('ssmsi-afa-atteintes-a-la-probite0', 'atteintes-a-la-probite-dans-les-decisions-de-justice-donnees-nationales-agregees-2021-2025')}}


@essai
def insee():
    def flux(f, motif, n=40):
        b = telecharger('https://bdm.insee.fr/series/sdmx/data/%s?lastNObservations=1' % f, delai=90).decode(); out = []
        for a, corps in re.findall(r'<Series ([^>]+)>(.*?)</Series>', b, re.S):
            t = re.search(r'TITLE_FR="([^"]*)"', a); t = html.unescape(t[1]) if t else ''; o = re.search(r'TIME_PERIOD="([^"]+)" OBS_VALUE="([^"]+)"', corps)
            if re.search(motif, t, re.I): out.append([re.search(r'IDBANK="([^"]+)"', a)[1], t, o and [o[1], o[2]]])
        return [len(out), out[:n]]
    return tenter({'chomage': lambda: flux('CHOMAGE-TRIM-NATIONAL', 'taux.*ensemble'), 'dette': lambda: flux('DETTE-TRIM-APU-2020', '.'), 'ipc': lambda: flux('IPC-2025', '^indice des prix.*ensemble des m.nages.*ensemble$|glissement annuel|ensemble hors tabac', 30), 'pauvrete': lambda: flux('ODD-ERADICATION-PAUVRETE', '.', 30), 'def14': lambda: flux('CNA-2014-DETTE-APU', '.', 30), 'pib': lambda: flux('CNA-2020-PIB', 'produit int.rieur brut', 20),
        'noms': lambda: [x for x in re.findall(r'<str:Dataflow id="([^"]+)".*?<com:Name xml:lang="fr">([^<]+)', telecharger('https://bdm.insee.fr/series/sdmx/dataflow/FR1/all', delai=60).decode(), re.S) if re.search('CNA-2020|SMIC|SALAIRE|PAUVR|PRELEV|DEFICIT|APU', x[0])][:60]})


@essai
def ofgl():
    B = 'https://data.ofgl.fr/api/explore/v2.1/catalog/datasets/'
    return tenter({d: (lambda d=d: [j(B + d + '/records?limit=30&order_by=exer&group_by=exer&select=' + Q('exer,count(*) as n'))['results'], j(B + d + '/exports/json?limit=4&where=' + Q('agregat="Encours de dette" and exer=date\'2024\''))]) for d in ('ofgl-base-departements-consolidee', 'ofgl-base-regions-consolidee')})


def lancer(g):
    t = time.time()
    try: S[g.__name__] = g()
    except Exception as e: S[g.__name__] = f'{type(e).__name__} {e}'
    print(g.__name__, round(time.time() - t), 's', file=sys.stderr)


with ThreadPoolExecutor(7) as x: list(x.map(lancer, P))
open('sonde.json', 'w').write('{}'); print(json.dumps(S, ensure_ascii=False, indent=1))
