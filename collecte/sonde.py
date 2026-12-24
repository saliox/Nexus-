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
    def q(t):
        d = j('https://www.data.gouv.fr/api/1/datasets/?page_size=20&q=' + Q(t)); return [[x['title'][:120], x['slug'], (x.get('organization') or {}).get('name'), x.get('license'), [[r['title'][:70], r['format'], r.get('filesize'), r['url'][:190]] for r in x['resources'][:14]]] for x in d['data'] if re.search('Int.rieur|Arcom|Travail', (x.get('organization') or {}).get('name') or '')]
    return tenter({t: (lambda t=t: q(t)) for t in ('élection présidentielle 2022', 'élection présidentielle 2017', 'élections municipales 2026', 'élections municipales 2026 premier tour', 'élections européennes 2024', 'index égalité professionnelle', 'données élections agrégées')})


@essai
def sante():
    B, D = 'https://www.transparence.sante.gouv.fr', 'declarations'
    f = lambda **k: ods(B, D, **k)['results']
    ORG = 'beneficiaire_categorie_code in ("PRE","ASU","ASP","AFS","FOR","EDL")'
    return tenter({'codes': lambda: f(select='count(*) as n', group_by='beneficiaire_categorie_code,beneficiaire_categorie', limit=60), 'types': lambda: f(select='count(*) as n', group_by='beneficiaire_type_code', limit=30),
        'pre': lambda: f(select='count(*) as n,sum(montant) as m,max(montant) as x', group_by='identite,beneficiaire_identifiant', where='beneficiaire_categorie_code="PRE"', limit=40, order_by='m desc'),
        'pre_n': lambda: len(f(select='count(*) as n', group_by='beneficiaire_identifiant', where='beneficiaire_categorie_code="PRE"', limit=20000)),
        'ass': lambda: f(select='count(*) as n,sum(montant) as m,max(montant) as x', group_by='identite,beneficiaire_identifiant', where='beneficiaire_categorie="Association d\'usagers du système de santé"', limit=40, order_by='m desc'),
        'aca': lambda: f(select='count(*) as n,sum(montant) as m,max(montant) as x', group_by='identite,beneficiaire_identifiant', where='beneficiaire_categorie="Académie, fondation, société savante, organisme de conseils"', limit=40, order_by='m desc'),
        'croise': lambda: f(select='count(*) as n,sum(montant) as m,max(montant) as x', group_by='numero_siren,beneficiaire_categorie_code', limit=20, order_by='m desc'),
        'annees': lambda: f(select='count(*) as n,sum(montant) as m', group_by='year(date)', where='date>="2012-01-01" and date<"2027-01-01"', limit=30)})


@essai
def egapro():
    d = j('https://www.data.gouv.fr/api/1/datasets/index-egalite-professionnelle-f-h-des-entreprises-de-50-salaries-ou-plus/'); out = {'l': d.get('license'), 'r': [[r['title'], r['url'], r['format']] for r in d['resources']]}
    for r in d['resources']:
        if r['format'] == 'xlsx':
            b = telecharger(r['url']); z = zipfile.ZipFile(io.BytesIO(b)); out['zip'] = [[n, z.getinfo(n).file_size] for n in z.namelist()]
            for n in z.namelist():
                if 'sheet' in n and n.endswith('.xml'): out[n] = z.read(n)[:2500].decode()
                if 'shared' in n: out[n] = z.read(n)[:2500].decode()
    return out


@essai
def senat_liste():
    t = texte(telecharger('https://www.senat.fr/travaux-parlementaires/structures-temporaires/commissions-denquete/liste-des-commissions-denquete.html')); c = re.sub(r'<(script|style).*?</\1>', '', t, flags=re.S); k = c.find('1998') 
    i = [m.start() for m in re.finditer('commission d', c, re.I)]; return [len(c), c[i[len(i)//2]-1500:i[len(i)//2]+3500], len(i)]


@essai
def an_rapports():
    """Rapports d'enquête dans les dossiers législatifs ouverts."""
    out = {}
    for leg, u in {17: 'https://data.assemblee-nationale.fr/static/openData/repository/17/loi/dossiers_legislatifs/Dossiers_Legislatifs.json.zip'}.items():
        z = zipfile.ZipFile(io.BytesIO(telecharger(u))); L = []
        for n in z.namelist():
            if '/document/' in n and 'RAPP' in n:
                d = json.loads(z.read(n))['document']
                if 'enqu' in json.dumps(d.get('denominationStructurelle', '')) .lower() or 'enqu' in str((d.get('titres') or {}).get('titrePrincipal', '')).lower()[:120]: L.append(d)
        out[leg] = [len(L), [[d['uid'], (d.get('titres') or {}).get('titrePrincipal'), d.get('denominationStructurelle'), (d.get('cycleDeVie') or {}).get('chrono', {}).get('datePublication'), (d.get('auteurs') or {})] for d in L[:3]]]
    return out


@essai
def rappels():
    B = 'https://data.economie.gouv.fr'; D = 'rappelconso-v2-gtin-trie'; f = lambda **k: ods(B, D, **k)['results']
    return tenter({'une': lambda: {k: str(v)[:160] for k, v in f(limit=1)[0].items()}, 'marques': lambda: len(f(select='count(distinct numero_fiche) as n', group_by='marque_produit', limit=20000)), 'risques': lambda: f(select='count(distinct numero_fiche) as n', group_by='risques_encourus', order_by='n desc', limit=30), 'ans': lambda: f(select='count(distinct numero_fiche) as n', group_by='year(date_publication)', limit=10), 'n': lambda: f(select='count(distinct numero_fiche) as n', limit=1)})


def lancer(g):
    t = time.time()
    try: S[g.__name__] = g()
    except Exception as e: S[g.__name__] = f'{type(e).__name__} {e}'
    print(g.__name__, round(time.time() - t), 's', file=sys.stderr)


with ThreadPoolExecutor(7) as x: list(x.map(lancer, P))
open('sonde.json', 'w').write('{}'); print(json.dumps(S, ensure_ascii=False, indent=1))
