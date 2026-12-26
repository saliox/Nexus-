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
def ods(base, q, n=8):
    x = j('https://%s/api/explore/v2.1/catalog/datasets?limit=%d&where=%s' % (base, n, Q('search("%s")' % q))); return [[d['dataset_id'], d['metas']['default'].get('title'), d['metas']['default'].get('modified', '')[:10], d['metas']['default'].get('records_count'), [f['name'] for f in d['fields']][:30]] for d in x['results']]
def rec(base, ds, n=2, plus=''):
    return j('https://%s/api/explore/v2.1/catalog/datasets/%s/records?limit=%d%s' % (base, ds, n, plus))['results']


@essai
def vie():
    return tenter({'carbu': lambda: ods('data.economie.gouv.fr', 'carburants'), 'alim': lambda: ods('dgal.opendatasoft.com', 'alimconfiance'), 'alim2': lambda: rec('dgal.opendatasoft.com', 'export_alimconfiance'), 'route': lambda: dg('accidents corporels de la circulation routière', 3), 'ehpad': lambda: dg('prix hébergement EHPAD', 4), 'esatis': lambda: dg('indicateurs qualité soins e-satis', 4), 'has': lambda: dg('qualiscope certification établissements de santé', 4), 'fibre': lambda: dg('déploiements fibre arcep', 4), 'vacants': lambda: dg('logements vacants commune', 4), 'artif': lambda: dg('consommation espaces artificialisation communes', 4), 'baignade': lambda: dg('eaux de baignade qualité', 3), 'air': lambda: dg('indice qualité air commune atmo', 3), 'bornes': lambda: dg('bornes de recharge IRVE consolidé', 2)})


@essai
def etat():
    return tenter({'dep1': lambda: lu('https://www.info.gouv.fr/registre-de-prevention-des-conflits-d-interets')[:3000], 'dep2': lambda: lu('https://www.gouvernement.fr/registre-de-prevention-des-conflits-dinterets')[:2500], 'armes': lambda: dg('exportations d armement', 4), 'afd': lambda: ods('opendata.afd.fr', 'projets'), 'apd': lambda: dg('aide publique au développement projets', 4), 'primes': lambda: dg('dix plus hautes rémunérations', 5), 'secur': lambda: dg('crimes et délits enregistrés police gendarmerie nationale série', 5), 'legis58': lambda: dg('élections législatives 1958 résultats circonscription', 4), 'justice': lambda: dg('ministère de la justice statistiques établissements pénitentiaires', 5), 'geor': lambda: str(telecharger('https://www.georisques.gouv.fr/api/v1/gaspar/catnat?code_insee=14258&page=1&page_size=3', essais=1, delai=40))[:500], 'tam': lambda: str(telecharger('https://webgate.ec.europa.eu/competition/transparency/public?lang=fr', essais=1, delai=40))[:200], 'amf': lambda: str(telecharger('https://www.amf-france.org/fr', essais=1, delai=40))[:200]})


@essai
def prisons_mois():
    t = texte(telecharger('https://www.justice.gouv.fr/documentation/etudes-et-statistiques', delai=60)); L = [[u, propre(html.unescape(re.sub('<[^>]+>', ' ', x)))[:120]] for u, x in re.findall(r'(?s)<a\b[^>]*href="([^"]+)"[^>]*>(.*?)</a>', t)]
    return [x for x in L if re.search('prison|incarc|détenu|pénitent|écrou|mensuel', x[0] + x[1], re.I)][:25] + liens('https://www.justice.gouv.fr/documentation/etudes-et-statistiques/mesure-mensuelle-incarceration', '.')


@essai
def trains():
    return tenter({'ter': lambda: ods('ressources.data.sncf.com', 'régularité'), 'ter2': lambda: rec('ressources.data.sncf.com', 'regularite-mensuelle-ter', 2, '&order_by=date%20desc'), 'tgv': lambda: rec('ressources.data.sncf.com', 'regularite-mensuelle-tgv-aqst', 1, '&order_by=date%20desc')})


@essai
def onu():
    return tenter({'rec': lambda: str(telecharger('https://digitallibrary.un.org/record/4060887?ln=fr', essais=1, delai=60))[:500], 'api': lambda: str(telecharger('https://digitallibrary.un.org/record/4060887/files/?ln=en', essais=1, delai=60))[:500], 'sc': lambda: str(telecharger('https://digitallibrary.un.org/record/4055387/export/json?ln=en', essais=1, delai=60))[:500], 'voeten': lambda: str(telecharger('https://dataverse.harvard.edu/api/datasets/:persistentId/?persistentId=doi:10.7910/DVN/LEJUQZ', essais=1, delai=60))[:1500]})


@essai
def eurostat():
    def e(ds, p): 
        x = j('https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/%s?format=JSON&lang=FR&%s' % (ds, p)); return [x.get('label'), x.get('updated'), {k: list(v['category']['label'].items())[:40] for k, v in x['dimension'].items() if len(v['category']['label']) > 1}, len(x['value']), list(x['value'].items())[-6:]]
    return tenter({'permis': lambda: e('migr_resfirst', 'geo=FR&citizen=TOTAL&duration=TOTAL&unit=PER'), 'asile': lambda: e('migr_asyappctza', 'geo=FR&sex=T&age=TOTAL&applicant=FRST&unit=PER&sinceTimePeriod=2024'), 'decis': lambda: e('migr_asydcfsta', 'geo=FR&sex=T&age=TOTAL&citizen=TOTAL&unit=PER'), 'oqtf': lambda: e('migr_eiord', 'geo=FR&sex=T&age=TOTAL&citizen=TOTAL&unit=PER'), 'retours': lambda: e('migr_eirtn', 'geo=FR&sex=T&age=TOTAL&citizen=TOTAL&unit=PER'), 'natur': lambda: e('migr_acq', 'geo=FR&sex=T&age=TOTAL&agedef=COMPLET&citizen=TOTAL&unit=NR'), 'pop': lambda: e('migr_pop3ctb', 'geo=FR&sex=T&age=TOTAL&unit=NR&sinceTimePeriod=2024'), 'mortel': lambda: e('hsw_n2_02', 'geo=FR&nace_r2=TOTAL'), 'mortel2': lambda: e('hsw_n2_02', 'geo=FR&sinceTimePeriod=2023'), 'prix': lambda: e('prc_hicp_midx', 'geo=FR&unit=I15&sinceTimePeriod=2026-08')})


@essai
def senat_aides():
    return [liens('https://www.senat.fr/recherche/?q=' + Q('aides publiques versées aux grandes entreprises'), 'aides'), lu('https://www.senat.fr/rap/r24-808-1/r24-808-1-syn.pdf')[:9000]]


@essai
def assemblee():
    return tenter({'motions': lambda: liens('https://www2.assemblee-nationale.fr/decouvrir-l-assemblee/engagements-de-responsabilite-du-gouvernement-et-motions-de-censure-depuis-1958', '.'), 'eff': lambda: lu('https://www2.assemblee-nationale.fr/decouvrir-l-assemblee/histoire/tableau-des-legislatures-depuis-1789')[:1500]})


FI = 'https://www.franceinfo.fr/'
RUB = ['politique/affaire/', 'politique/affaire/2.html', 'faits-divers/justice-proces/', 'faits-divers/justice-proces/2.html', 'faits-divers/justice-proces/3.html', 'societe/justice/', 'societe/justice/2.html', 'societe/justice/3.html', 'economie/entreprises/', 'environnement/pollution/', 'environnement/pesticides/', 'sante/medicament/', 'economie/impots/fraude/', 'politique/la-france-insoumise/', 'politique/front-national/', 'politique/front-national/2.html', 'politique/ps/', 'politique/les-republicains/', 'politique/eelv/', 'politique/parti-communiste-francais/', 'politique/horizons/', 'politique/la-republique-en-marche/', 'politique/modem/', 'politique/udi/', 'enquetes-franceinfo/', 'enquetes-franceinfo/2.html', 'enquetes-franceinfo/3.html', 'enquetes-franceinfo/4.html', 'economie/emploi/', 'economie/transports/', 'monde/israel-palestine/', 'economie/banques/']
MO = r'proc[èe]s|jug|condamn|relax|enqu[êe]te|mis en examen|mise en examen|perquisi|tribunal|cour d|appel|plainte|garde à vue|parquet|non-lieu|class[ée]e? sans|corruption|d[ée]tourn|fraude|favorit|soup[çc]on|sanction|amende|pollu|scandale|r[ée]v[ée]l|conflit|lobby|optimis'


@essai
def titres():
    vu, out = set(), {}
    for r in RUB:
        time.sleep(1.4)
        try: t = texte(telecharger(FI + Q(r), essais=1, delai=50))
        except Exception as e: out[r] = repr(e)[:60]; continue
        K = []
        for u, x in re.findall(r'(?s)<a\b[^>]*href="([^"]+_\d{6,8}\.html)"[^>]*>(.*?)</a>', t):
            x = propre(html.unescape(re.sub('<[^>]+>', ' ', x)))[:150]
            if u in vu or len(x) < 30 or not re.search(MO, x, re.I): continue
            vu.add(u); K.append([u.replace('https://www.franceinfo.fr', ''), x])
        out[r] = K
    return out


def liens2(h, n=24, mo='pdf|communiqu|/20', mini=30):
    t = texte(telecharger(h, essais=1, delai=40)); vu, o = set(), []
    for u, x in re.findall(r'(?s)<a\b[^>]*href="([^"]+)"[^>]*>(.*?)</a>', t):
        x = propre(html.unescape(re.sub('<[^>]+>', ' ', x)))[:170]; u = urllib.parse.urljoin(h, u)
        if u not in vu and len(x) > mini and re.search(mo, u, re.I): vu.add(u); o.append([u, x])
    return o[:n]


@essai
def officiels():
    B = 'https://www.tribunal-de-paris.justice.fr/75/communiques-de-presse'; return tenter({k: (lambda u=u: liens2(u)) for k, u in {'tj': B, 'pnf': B + '-0', 'pr': B + '-et-discours', 'pr2': B + '-et-discours?page=1', 'ca': 'https://www.cours-appel.justice.fr/paris/communiques-de-presse', 'pnf2': B + '-0?page=1', 'pnf3': B + '-0?page=2', 'tj2': B + '?page=1'}.items()})


@essai
def independants():
    M = {'splann': ('https://splann.org/enquetes/', 'splann.org'), 'splann2': ('https://splann.org/', 'splann.org'), 'streetpress': ('https://www.streetpress.com/rubriques/enquetes', '/sujet/'), 'streetpress2': ('https://www.streetpress.com/', '/sujet/'), 'disclose': ('https://disclose.ngo/fr/investigations', '/fr/(article|investigations?)/'), 'disclose2': ('https://disclose.ngo/fr', '/fr/(article|investigations?)/'), 'reporterre': ('https://reporterre.net/Enquete', 'reporterre.net/[A-Z]'), 'reporterre2': ('https://reporterre.net/', 'reporterre.net/[A-Z]'), 'basta': ('https://basta.media/enquetes', 'basta.media/'), 'multinat': ('https://multinationales.org/fr/enquetes/', 'multinationales.org/fr/'), 'vert': ('https://vert.eco/articles', 'vert.eco/articles/'), 'off': ('https://www.off-investigation.fr/', 'off-investigation'), 'poulpe': ('https://www.le-poulpe.info/', 'le-poulpe'), 'marsactu': ('https://marsactu.fr/', 'marsactu.fr/'), 'rue89s': ('https://www.rue89strasbourg.com/enquetes', 'rue89strasbourg'), 'rue89l': ('https://www.rue89lyon.fr/category/enquete/', 'rue89lyon'), 'mediacites': ('https://www.mediacites.fr/', 'mediacites.fr/'), 'blast': ('https://www.blast-info.fr/articles', '/articles/'), 'anticor': ('https://www.anticor.org/actualites/', 'anticor.org/'), 'club': ('https://www.leclubdesjuristes.com/en-bref/', '/en-bref/'), 'ps': ('https://www.publicsenat.fr/actualites/politique', '/actualites/'), 'lcp': ('https://lcp.fr/actualites', '/actualites/'), 'afp': ('https://www.rfi.fr/fr/france/', '/fr/france/')}
    return tenter({k: (lambda u=u, m=m: liens2(u, 26, m, 28)) for k, (u, m) in M.items()})


def lancer(g):
    t = time.time()
    try: S[g.__name__] = g()
    except Exception as e:
        import traceback; S[g.__name__] = f'{type(e).__name__} {e}' + traceback.format_exc()[-900:]
    print(g.__name__, round(time.time() - t), 's', file=sys.stderr); S[g.__name__ + '_s'] = round(time.time() - t)


with ThreadPoolExecutor(7) as x: list(x.map(lancer, P))
open('sonde.json', 'w').write('{}'); print(json.dumps(S, ensure_ascii=False, indent=1, default=str))
#
# envoi 101 1798267416
