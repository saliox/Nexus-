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

PS, CJ = 'https://www.publicsenat.fr/actualites/', 'https://www.leclubdesjuristes.com/'
PAGES = ['https://www.europe1.fr/node/73896', PS + 'politique/solere-mis-en-examen-pour-detournement-de-fonds-publics-et-trafic-d-influence', PS + 'politique/melenchon-condamne-a-trois-mois-avec-sursis-pour-la-perquisition-houleuse-a-lfi', PS + 'politique/perquisition-a-lfi-jean-luc-melenchon-condamne-a-trois-mois-de-prison-avec-sursis',
    'https://www.jeanmarcmorandini.com/article-513985-affaire-des-mutuelles-de-bretagne-la-prescription-confirmee-par-la-cour-de-cassation-pas-de-nouveau-proces-pour-l-ex-president-de-l-assemblee-nationale-richard-ferrand.html', PS + 'politique/mutuelles-de-bretagne-ferrand-mis-en-examen-entend-rester-a-son-poste-145289', 'https://www.politis.fr/articles/2017/10/richard-ferrand-sauve-par-la-prescription-37753/',
    'https://www.dalloz-actualite.fr/flash/perquisition-france-insoumise-jugement-condamnant-jean-luc-melenchon', 'https://france3-regions.franceinfo.fr/occitanie/gers/auch/840-000-euros-caches-a-l-etranger-juge-pour-fraude-fiscal-l-ex-senateur-du-gers-aymeri-de-montesquiou-fixe-sur-son-sort-ce-jeudi-3346396.html', PS + 'non-classe/dassault-condamne-a-5-ans-d-ineligibilite-et-2-millions-d-euros-d-amende-54125',
    'https://www.publicsenat.fr/article/politique/l-ex-depute-alain-marsaud-condamne-pour-l-emploi-fictif-de-sa-fille-136451']


@essai
def pages():
    with ThreadPoolExecutor(5) as X: return dict(X.map(lambda h: (h, lu(h)), PAGES))


@essai
def recherches():
    q = ['Lagarde emploi fictif appel', 'Solère procès', 'Dassault condamné', 'Huchon condamné', 'Tron condamné', 'Strauss-Kahn relaxe', 'Dray', 'Cambadélis', 'Abad', 'Hulot classement', 'Wauquiez enquête', 'Gaudin temps de travail', 'Pénicaud Business France', 'Asselineau', 'Dupont-Aignan condamné', 'Arnault condamné violences', 'Aliot condamné', 'Odoul', 'Rugy enquête', 'Rebsamen', 'Collomb enquête', 'Aubry mise en examen', 'Estrosi enquête', 'Ciotti enquête', 'Muselier', 'Payet', 'Annette Robert', 'Vergès', 'Placé Pocrain']
    with ThreadPoolExecutor(4) as X: return dict(X.map(lambda n: (n, liens('https://www.publicsenat.fr/recherche?q=' + Q(n), '|'.join(w for w in n.split() if len(w) > 4)) or liens('https://www.leclubdesjuristes.com/?s=' + Q(n), n.split()[0])), q))


@essai
def jeux(): return tenter({q: (lambda q=q: dg(q, 5)) for q in ['circonscriptions législatives communes correspondance', 'délinquance enregistrée communale', 'contrôle sanitaire eau distribuée commune', 'accessibilité potentielle localisée médecins', 'personnes écrouées détenues statistique mensuelle', 'résultats élections européennes 2024 communes', 'résultats élection présidentielle 2022 communes', 'installations classées Seveso', 'résultats législatives 2024 bureaux de vote', 'agenda ministre rendez-vous', 'indemnités élus', 'police nationale effectifs']})


@essai
def budget():
    x = j('https://data.economie.gouv.fr/api/explore/v2.1/catalog/datasets?limit=60&where=' + Q('search("plf destination") or search("dépenses budget général état mission")') + '&select=dataset_id,metas')
    return [d['dataset_id'] for d in x['results']]


@essai
def budget2():
    x = j('https://data.economie.gouv.fr/api/explore/v2.1/catalog/datasets?limit=100&where=' + Q('search("plf 2027")')); return [[d['dataset_id'], d.get('metas', {}).get('default', {}).get('title')] for d in x['results']]


E = 'https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/'


def es(q):
    x = j(E + q); return [x['label'], x['updated'], {k: list(x['dimension'][k]['category']['index'])[-12:] for k in x['id']}, len(x['value']), dict(list(x['value'].items())[-6:])]


@essai
def eurostat():
    return tenter({k: (lambda q=q: es(q)) for k, q in {
        'cofog': 'gov_10a_exp?format=JSON&lang=fr&geo=FR&geo=EU27_2020&geo=DE&sector=S13&na_item=TE&unit=PC_GDP&sinceTimePeriod=2022', 'dette': 'gov_10dd_edpt1?format=JSON&lang=fr&sector=S13&na_item=GD&unit=PC_GDP&sinceTimePeriod=2023', 'deficit': 'gov_10dd_edpt1?format=JSON&lang=fr&sector=S13&na_item=B9&unit=PC_GDP&sinceTimePeriod=2023',
        'chomage': 'une_rt_a?format=JSON&lang=fr&sex=T&age=Y15-74&unit=PC_ACT&sinceTimePeriod=2023', 'gini': 'ilc_di12?format=JSON&lang=fr&sinceTimePeriod=2022', 'pauvrete': 'ilc_li02?format=JSON&lang=fr&sex=T&age=TOTAL&unit=PC&indic_il=LI_R_MD60&sinceTimePeriod=2022', 'impots': 'gov_10a_taxag?format=JSON&lang=fr&sector=S13_S212&na_item=D2_D5_D91_D61_M_D995&unit=PC_GDP&sinceTimePeriod=2022',
        'pib': 'nama_10_pc?format=JSON&lang=fr&na_item=B1GQ&unit=CP_PPS_EU27_2020_HAB&sinceTimePeriod=2023', 'salaire_f': 'sdg_05_20?format=JSON&lang=fr&sinceTimePeriod=2022', 'vie': 'demo_mlexpec?format=JSON&lang=fr&sex=T&age=Y_LT1&sinceTimePeriod=2022', 'prisons': 'crim_pris_cap?format=JSON&lang=fr&sinceTimePeriod=2021', 'homicides': 'crim_off_cat?format=JSON&lang=fr&iccs=ICCS0101&unit=P_HTHAB&sinceTimePeriod=2021', 'inflation': 'prc_hicp_aind?format=JSON&lang=fr&coicop=CP00&unit=RCH_A_AVG&sinceTimePeriod=2023', 'femmes': 'sdg_05_50?format=JSON&lang=fr&sinceTimePeriod=2024', 'asile': 'migr_asyappctza?format=JSON&lang=fr&citizen=EXT_EU27_2020&applicant=FRST&sex=T&age=TOTAL&sinceTimePeriod=2023', 'corr': 'sdg_16_50?format=JSON&lang=fr&sinceTimePeriod=2022'}.items()})


def lancer(g):
    t = time.time()
    try: S[g.__name__] = g()
    except Exception as e: S[g.__name__] = f'{type(e).__name__} {e}'
    print(g.__name__, round(time.time() - t), 's', file=sys.stderr)


with ThreadPoolExecutor(7) as x: list(x.map(lancer, P))
open('sonde.json', 'w').write('{}'); print(json.dumps(S, ensure_ascii=False, indent=1))
