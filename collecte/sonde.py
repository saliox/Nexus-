"""Sonde : regarde une source avant d'écrire ou de modifier un collecteur. Ne publie rien."""
import csv, io, json, re, sys, time, urllib.parse, zipfile
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from urllib.request import Request, urlopen
sys.path.insert(0, 'collecte')
from commun import UA, liste, norm, propre, telecharger, texte
S, P = {}, []
Q = urllib.parse.quote


def essai(g): P.append(g); return g


def j(u, donnees=None, entetes={}):
    with urlopen(Request(u, headers={**UA, **entetes}, data=donnees), timeout=90) as r: return json.loads(r.read())


def tete(u, n=9000, delai=200):
    b = telecharger(u, delai=delai); return [len(b), texte(b[:n]) if b[:2] != b'PK' else 'zip', b]


def ods(base, ds, **k):
    return j(f'{base}/api/explore/v2.1/catalog/datasets/{ds}/records?' + urllib.parse.urlencode(k))


def tenter(d):
    out = {}
    for k, f in d.items():
        try: out[k] = f()
        except Exception as e: out[k] = repr(e)[:300]
    return out


@essai
def recherche():
    """Jeux de data.gouv.fr par sujet : titre, producteur, licence, fichiers."""
    def q(t):
        d = j('https://www.data.gouv.fr/api/1/datasets/?page_size=6&q=' + Q(t)); out = []
        for x in d['data']:
            o = (x.get('organization') or {}).get('name'); out.append([x['title'][:110], o, x['slug'], x.get('license'), (x.get('last_update') or '')[:10], [[r['title'][:50], r['format'], r.get('filesize'), r['url'][:170]] for r in x['resources'][:4]], len(x['resources'])])
        return out
    return tenter({t: (lambda t=t: q(t)) for t in ('avis CADA', 'index égalité professionnelle Egapro', 'ratios financiers INPI', 'effectifs cabinets ministériels', 'rémunération cabinets ministériels', 'élections présidentielles 1965', 'élections présidentielles résultats agrégés', 'élections européennes 2024 résultats définitifs', 'municipales 2026 résultats', 'sanctions délais de paiement', 'quotas CO2 SEQE installations émissions', 'registre des émissions polluantes', 'RappelConso', 'bénéficiaires fonds européens FEDER', 'France 2030 lauréats', 'France Relance lauréats', 'commissions d enquête', 'Cour des comptes rapports publics', 'transparence santé', 'prêts des partis politiques', 'dépenses de communication gouvernement publicité', 'mécénat entreprises', 'logements de fonction', 'haut fonctionnaires nominations', 'aides d Etat transparence', 'crédit impôt recherche bénéficiaires', 'participations de l Etat', 'dette commune comptes individuels', 'temps de parole politique', 'jurisprudence cour de justice de la République')})


@essai
def economie():
    B = 'https://data.economie.gouv.fr'
    return tenter({'ratios': lambda: ods(B, 'ratios_inpi_bce', limit=2), 'ratios_n': lambda: ods(B, 'ratios_inpi_bce', select='count(*) as n,min(date_cloture_exercice) as a,max(date_cloture_exercice) as b', limit=1), 'ratios_ds': lambda: j(B + '/api/explore/v2.1/catalog/datasets/ratios_inpi_bce'), 'rappel': lambda: ods(B, 'rappelconso-v2-gtin-trie', limit=1), 'catalogue': lambda: [[x['dataset_id'], x['metas']['default']['title'], x['metas']['default'].get('records_count')] for d in range(0, 400, 100) for x in j(f'{B}/api/explore/v2.1/catalog/datasets?limit=100&offset={d}')['results']]})


@essai
def sante():
    out = {}
    for B in ('https://www.transparence.sante.gouv.fr', 'https://transparence-sante.opendatasoft.com'):
        try:
            c = j(B + '/api/explore/v2.1/catalog/datasets?limit=20'); out[B] = [[x['dataset_id'], x['metas']['default'].get('title'), x['metas']['default'].get('records_count'), [f['name'] for f in x['fields']]] for x in c['results']]
            for x in c['results'][:3]:
                try: out[x['dataset_id']] = ods(B, x['dataset_id'], limit=1)
                except Exception as e: out[x['dataset_id']] = repr(e)
        except Exception as e: out[B] = repr(e)
    return out


@essai
def egapro():
    return tenter({u: (lambda u=u: tete(u, 1500)[:2]) for u in ('https://egapro.travail.gouv.fr/index-egalite-fh.csv', 'https://egapro.travail.gouv.fr/api/public/referents_egalite_professionnelle.json')})


@essai
def pages():
    """Pages officielles : structure et liens."""
    def p(u, motif=None, n=2500):
        t = texte(telecharger(u, delai=60)); L = re.findall(r'href="([^"#]+)"[^>]*>([^<]{3,160})', t); c = propre(re.sub(r'<(script|style).*?</\1>|<[^>]+>', ' ', t, flags=re.S))
        return [len(t), c[:n], [l for l in L if not motif or re.search(motif, l[0] + l[1], re.I)][:40]]
    return tenter({
        'deports_ministres': lambda: p('https://www.info.gouv.fr/publications-officielles/registre-de-prevention-des-conflits-dinterets', 'port|conflit'),
        'deports_ministres2': lambda: p('https://www.info.gouv.fr/registre-de-prevention-des-conflits-dinterets', 'port|conflit'),
        'cjr_vp': lambda: p('https://www.vie-publique.fr/fiches/19552-la-cour-de-justice-de-la-republique-cjr', 'justice|cjr', 9000),
        'cjr_cc': lambda: p('https://www.courdecassation.fr/la-cour/les-autres-juridictions/la-cour-de-justice-de-la-republique', 'cjr|justice-de-la', 6000),
        'acpr': lambda: p('https://acpr.banque-france.fr/fr/reglementation/recueil-de-jurisprudence', 'sanction|decision'),
        'cre': lambda: p('https://www.cre.fr/documents/decisions-du-cordis.html', 'sanction|cordis'),
        'pe_reunions': lambda: p('https://www.europarl.europa.eu/meps/en/search-meetings?exportFormat=CSV', 'meeting', 1500),
        'ccomptes': lambda: p('https://www.ccomptes.fr/fr/publications', 'rapport', 1500),
        'enquetes_an': lambda: p('https://www.assemblee-nationale.fr/dyn/17/organes/autres-commissions/commissions-enquete', 'enquete', 3000),
        'enquetes_senat': lambda: p('https://www.senat.fr/travaux-parlementaires/structures-temporaires/commissions-denquete.html', 'enqu', 3000)})


@essai
def parlement_europeen():
    return tenter({'jeux': lambda: j('https://data.europarl.europa.eu/api/v2/meps/show-current?format=application%2Fld%2Bjson&offset=0&limit=2'), 'reunions': lambda: texte(telecharger('https://www.europarl.europa.eu/meps/fr/search-meetings?fromDate=01%2F11%2F2026&toDate=30%2F11%2F2026&exportFormat=XML', delai=80))[:3000]})


def lancer(g):
    t = time.time()
    try: S[g.__name__] = g()
    except Exception as e: S[g.__name__] = f'{type(e).__name__} {e}'
    print(g.__name__, round(time.time() - t), 's', file=sys.stderr)


with ThreadPoolExecutor(7) as x: list(x.map(lancer, P))
open('sonde.json', 'w').write('{}'); print(json.dumps(S, ensure_ascii=False, indent=1))
