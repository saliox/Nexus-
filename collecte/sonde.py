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


def ligne_csv(b, sep=',', n=3):
    t = texte(b); L = list(csv.reader(io.StringIO(t), delimiter=sep)); return [len(L), L[:n]]


@essai
def recherche():
    MI = '534fff8ea3a7292c64a77f02'
    def q(t, org=None):
        d = j('https://www.data.gouv.fr/api/1/datasets/?page_size=12&q=' + Q(t) + (f'&organization={org}' if org else '')); return [[x['title'][:120], x['slug'], (x.get('organization') or {}).get('name'), [[r['title'][:70], r['format'], r.get('filesize'), r['url'][:170]] for r in x['resources'][:14]]] for x in d['data']]
    return tenter({'cada': lambda: q('Avis et conseils de la CADA')[:1], 'pres_scpo': lambda: q('Elections présidentielles 1965-2012')[:1], 'pres22': lambda: q('Election présidentielle 2022 résultats définitifs', MI), 'pres17': lambda: q('Election présidentielle 2017 résultats définitifs', MI), 'muni': lambda: q('municipales 2026', MI), 'euro': lambda: q('européennes', MI), 'egapro': lambda: q('index égalité professionnelle entreprises 50 salariés'), 'egapro2': lambda: q('egalite-fh'), 'tphisto': lambda: q('temps de parole municipales 2026 Arcom')[:1], 'irep': lambda: q('Registre Français des émissions polluantes')[:3], 'seqe': lambda: q('quotas gaz à effet de serre installations'), 'minimis': lambda: q('Registre public des aides De Minimis')[:2]})


@essai
def cada():
    d = j('https://www.data.gouv.fr/api/1/datasets/avis-et-conseils-de-la-cada/'); out = {}
    for r in d['resources']:
        try:
            b = telecharger(r['url']); L = list(csv.DictReader(io.StringIO(texte(b)))); out[r['title']] = [r['url'], len(b), len(L), L[0] if L else None, Counter(x.get('Type') for x in L).most_common(4), Counter(x.get('Sens et motivation') for x in L).most_common(25), Counter(x.get('Administration') for x in L).most_common(12), sorted(Counter(x.get('Année') for x in L).items())]
        except Exception as e: out[r['title']] = [r['url'], repr(e)]
    return out


@essai
def sante():
    B, D = 'https://www.transparence.sante.gouv.fr', 'declarations'
    f = lambda **k: ods(B, D, **k)['results']
    return tenter({'cat': lambda: f(select='count(*) as n,sum(montant) as m', group_by='beneficiaire_categorie', limit=60, order_by='m desc'),
        'liens': lambda: f(select='count(*) as n,sum(montant) as m', group_by='lien_interet', limit=10), 'ans': lambda: f(select='count(*) as n,sum(montant) as m', group_by='year(date)', limit=40),
        'ent': lambda: f(select='count(*) as n,sum(montant) as m', group_by='raison_sociale,numero_siren', limit=15, order_by='m desc'),
        'med': lambda: f(select='count(*) as n,sum(montant) as m', group_by='identite,beneficiaire_categorie', where="beneficiaire_categorie not like 'Professionnel'", limit=60, order_by='m desc'),
        'ligne': lambda: ods(B, D, limit=2, where="beneficiaire_categorie like 'presse'"), 'max': lambda: ods(B, D, limit=3, order_by='montant desc'),
        'meta': lambda: j(B + '/api/explore/v2.1/catalog/datasets/declarations')['metas']['default']})


@essai
def finances():
    B = 'https://data.economie.gouv.fr'
    return tenter({'lot': lambda: ods(B, 'ratios_inpi_bce', where='siren in ("542107651","552032534","300349636","775665019","552081317")', select='siren,date_cloture_exercice,chiffre_d_affaires,resultat_net,type_bilan,confidentiality', order_by='siren,date_cloture_exercice desc', limit=60), 'minimis': lambda: ods(B, 'aides_minimis', limit=3, order_by=None) if False else ods(B, 'aides_minimis', limit=3),
        'minimis_meta': lambda: j(B + '/api/explore/v2.1/catalog/datasets/aides_minimis')['metas']['default'], 'rappel': lambda: ods(B, 'rappelconso-v2-gtin-espaces', limit=1), 'rappel_ids': lambda: [x['dataset_id'] for x in j(B + '/api/explore/v2.1/catalog/datasets?limit=20&where=' + Q('dataset_id like "rappel"'))['results']],
        'rappel_m': lambda: ods(B, 'rappelconso-v2-gtin-trie', select='count(distinct numero_fiche) as n', group_by='marque_produit', order_by='n desc', limit=40), 'rappel_d': lambda: ods(B, 'rappelconso-v2-gtin-trie', select='count(distinct numero_fiche) as n', group_by='categorie_produit', order_by='n desc', limit=20),
        'ratios_meta': lambda: j(B + '/api/explore/v2.1/catalog/datasets/ratios_inpi_bce')['metas']['default']})


@essai
def irep():
    out = {}
    for u in ('https://files.georisques.fr/irep/2024.zip', 'https://files.georisques.fr/irep/2023.zip'):
        try:
            z = zipfile.ZipFile(io.BytesIO(telecharger(u))); out[u] = [[n, z.getinfo(n).file_size, texte(z.read(n)[:1200])] for n in z.namelist()]
        except Exception as e: out[u] = repr(e)
    return out


@essai
def enquetes():
    """Listes des commissions d'enquête, avec leurs liens."""
    def p(u, motif, n=60):
        t = texte(telecharger(u, delai=60)); L = [(h, propre(re.sub(r'<[^>]+>', ' ', x))) for h, x in re.findall(r'<a [^>]*href="([^"#]+)"[^>]*>(.*?)</a>', t, re.S)]
        return [len(t), [l for l in L if re.search(motif, l[0] + l[1], re.I)][:n], len(L)]
    return tenter({**{f'an{k}': (lambda k=k: p(f'https://www.assemblee-nationale.fr/dyn/{k}/organes/autres-commissions/commissions-enquete', 'organes/|rapport', 30)) for k in (17, 16, 15)},
        'an_rap': lambda: p('https://www.assemblee-nationale.fr/dyn/rapports-denquete', 'rapport|enqu', 40), 'an_hist': lambda: p('https://www.assemblee-nationale.fr/histoire/commissions-enquetes.asp', 'enqu|rapport', 60),
        'senat': lambda: p('https://www.senat.fr/travaux-parlementaires/structures-temporaires/commissions-denquete.html', 'commissions-denquete|/rap/', 80),
        'senat_rap': lambda: p('https://www.senat.fr/rapports/rapports-commission-enquete.html', 'enqu|/rap/', 60), 'ccomptes': lambda: p('https://www.ccomptes.fr/fr/publications?page=1', 'publications/', 30), 'ccomptes_rss': lambda: texte(telecharger('https://www.ccomptes.fr/fr/rss/publications', delai=40))[:1500]})


@essai
def presidentielles():
    d = j('https://www.data.gouv.fr/api/1/datasets/elections-presidentielles-1965-2012-1/'); out = {'licence': d.get('license'), 'fichiers': [[r['title'], r['format'], r['url'], r.get('filesize')] for r in d['resources']]}
    for r in d['resources']:
        if r['format'] == 'csv':
            try: b = telecharger(r['url']); out[r['title']] = [len(b), texte(b[:900])]
            except Exception as e: out[r['title']] = repr(e)
    return out


def lancer(g):
    t = time.time()
    try: S[g.__name__] = g()
    except Exception as e: S[g.__name__] = f'{type(e).__name__} {e}'
    print(g.__name__, round(time.time() - t), 's', file=sys.stderr)


with ThreadPoolExecutor(7) as x: list(x.map(lancer, P))
open('sonde.json', 'w').write('{}'); print(json.dumps(S, ensure_ascii=False, indent=1))
