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
def dgc(q, n=5, r=4):
    return [[d[0][:90], d[1], d[2], d[3], [[x[0][:45], x[1], x[2], x[3]] for x in d[4][:r]]] for d in dg(q, n)]


@essai
def jeux():
    Q2 = {'apl': 'accessibilité potentielle localisée médecins généralistes', 'sae': 'statistique annuelle des établissements de santé lits maternité', 'prison': 'établissements pénitentiaires densité carcérale statistiques', 'gaspar': 'GASPAR catastrophe naturelle communes', 'irep': 'registre des émissions polluantes installations', 'taxe': 'fiscalité locale des particuliers taux communes', 'agfpn': 'fonds paritaire dialogue social organisations syndicales', 'audience': 'audience syndicale représentativité résultats', 'cabinets': 'cabinets ministériels effectifs rémunérations', 'armes': "exportations d'armement", 'elections': 'données des élections agrégées', 'eurasile': "demandes d'asile titres de séjour statistiques annuelles", 'tam': "aides d'État bénéficiaires transparence", 'fr2030': 'France 2030 lauréats projets', 'relance': 'France Relance bénéficiaires industrie', 'pac': 'bénéficiaires aides PAC', 'acpr': 'sanctions ACPR', 'anj': 'autorité nationale des jeux', 'asn': 'événements significatifs installations nucléaires', 'urgences': 'fermeture services urgences', 'dons': 'dons partis politiques', 'bnvd': 'ventes de pesticides département', 'sncf': 'régularité mensuelle TGV', 'lieux': 'France services liste', 'pompiers': 'interventions des services incendie', 'justice': 'délais de traitement des affaires tribunaux'}
    with ThreadPoolExecutor(6) as x: return dict(zip(Q2, x.map(lambda q: tenter({'x': lambda: dgc(q)})['x'], Q2.values())))


@essai
def directs():
    def t(u, n=600):
        b = telecharger(u, essais=1, delai=60); return len(b), texte(b[:n * 3])[:n]
    return tenter({
        'jorf': lambda: re.findall(r'href="([^"]+)"[^\n]*?(\d+[KMG]|\s\d+)\s*\n', texte(telecharger('https://echanges.dila.gouv.fr/OPENDATA/JORF/', delai=60)))[-6:],
        'drees': lambda: t('https://data.drees.solidarites-sante.gouv.fr/api/explore/v2.1/catalog/datasets?limit=60&select=dataset_id,metas', 200),
        'dreesl': lambda: [[d['dataset_id'], d['metas']['default']['title'][:90]] for d in j('https://data.drees.solidarites-sante.gouv.fr/api/explore/v2.1/catalog/datasets?limit=100')['results']],
        'georisques': lambda: t('https://www.georisques.gouv.fr/api/v1/gaspar/catnat?code_insee=61006&page=1&page_size=3'),
        'georisques2': lambda: t('https://georisques.gouv.fr/api/v1/installations_classees?code_insee=61006&page=1&page_size=2'),
        'agfpn': lambda: liens('https://www.agfpn.fr/', 'rapport|publi|compte|subvention'),
        'acpr': lambda: liens('https://acpr.banque-france.fr/fr/sanctions', 'sanction|décision|commission'),
        'cc_membres': lambda: lu('https://www.conseil-constitutionnel.fr/les-membres/tous-les-membres')[:1500],
        'cc_membres2': lambda: lu('https://www.conseil-constitutionnel.fr/les-membres')[:1500],
        'ape': lambda: liens('https://www.economie.gouv.fr/agence-participations-etat', 'participation|rapport|portefeuille'),
        'an_ind': lambda: liens('https://www.assemblee-nationale.fr/dyn/synthese/fonctionnement-assemblee-nationale', 'indemnit|budget|statut|moyens'),
        'eurostat': lambda: t('https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/migr_asyappctza?format=JSON&geo=FR&geo=DE&citizen=TOTAL&sex=T&age=TOTAL&asyl_app=FRST&applicant=FRST&sinceTimePeriod=2015', 700),
    })

def lancer(g):
    t = time.time()
    try: S[g.__name__] = g()
    except Exception as e:
        import traceback; S[g.__name__] = f'{type(e).__name__} {e}' + traceback.format_exc()[-900:]
    print(g.__name__, round(time.time() - t), 's', file=sys.stderr); S[g.__name__ + '_s'] = round(time.time() - t)


with ThreadPoolExecutor(7) as x: list(x.map(lancer, P))
open('sonde.json', 'w').write('{}'); print(json.dumps(S, ensure_ascii=False, indent=1, default=str))
#
