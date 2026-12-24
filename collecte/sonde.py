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


@essai
def legislatives():
    out = {}
    for x in j('https://www.data.gouv.fr/api/1/datasets/?page_size=12&organization=534fff91a3a7292c64a77f53&q=' + Q('elections legislatives resultats definitifs'))['data']:
        out[x['title']] = [x['id'], [[r['title'][:70], r.get('format'), r.get('filesize'), r['url']] for r in x['resources']]]
        for r in x['resources']:
            if '2024' in x['title'] and 'circonscription' in r['title'].lower() and r.get('format') == 'csv':
                b = telecharger(r['url']); out['TETE ' + r['title'] + x['title'][-20:]] = b[:200].hex()[:20] + ' ' + texte(b)[:3500]
    return out


@essai
def ademe():
    b = telecharger("https://data.ademe.fr/data-fair/api/v1/datasets/les-aides-financieres-de-l'ademe/convert"); return [len(b), texte(b)[:3000], texte(b)[-1200:]]


@essai
def petitions():
    b = telecharger('https://data-pipeline-open.s3.sbg.io.cloud.ovh.net/an_petitions/petitions.csv'); t = texte(b); L = list(csv.DictReader(io.StringIO(t), delimiter=';' if t[:400].count(';') > t[:400].count(',') else ','))
    n = [k for k in L[0] if re.search('sign|vot|nombre', k, re.I)]; return {'n': len(L), 'col': list(L[0]), 'nums': n, 'ex': [{k: (v or '')[:300] for k, v in x.items()} for x in sorted(L, key=lambda x: -int(re.sub(r'\D', '', x.get(n[0]) or '0') or 0))[:12]] if n else L[:3]}


@essai
def registre_ue():
    b = telecharger('https://transparency-register.europa.eu/odplastorganisationxml_en', delai=300); t = b.decode('utf-8', 'replace'); i = t.find('<interestRepresentative'); k = t.lower().find('totalenergies'); return [len(b), t[:600], t[i:i + 6000], t[k - 1500:k + 6500], t.count('FRANCE'), t.count('>FR<')]


@essai
def reunions_ue():
    out = {}
    for n in ('meetingscommissionrepresentatives2429', 'meetingsdirectorgenerals', 'meetingscommissionrepresentatives1924'):
        try: b = telecharger('https://ec.europa.eu/transparency-initiative/meetings/data/meetings/dataxml?name=' + n); t = b.decode('utf-8', 'replace'); out[n] = [len(b), t[:3500]]
        except Exception as e: out[n] = str(e)
    return out


@essai
def senatoriales():
    out = {}
    for r in j('https://www.data.gouv.fr/api/1/datasets/6ab9abea8ebfc5bc472f3924/')['resources']: out[r['title']] = texte(telecharger(r['url']))[:1500]
    return out


@essai
def egapro():
    out = {}
    for u in ('https://egapro.travail.gouv.fr/index-egalite-fh.csv', 'https://egapro.travail.gouv.fr/index-egalite-fh.xlsx', 'https://index-egapro.travail.gouv.fr/index-egalite-fh.xlsx', 'https://egapro.travail.gouv.fr/api/public/referents_egalite_professionnelle.json'):
        try: b = telecharger(u, essais=1); out[u] = [len(b), b[:2].hex(), texte(b[:1500]) if b[:2] != b'PK' else 'xlsx']
        except Exception as e: out[u] = str(e)
    out['jeux'] = [[x['title'], (x.get('organization') or {}).get('name'), [[r['title'][:60], r.get('format'), r['url']] for r in x['resources'][:4]]] for x in j('https://www.data.gouv.fr/api/1/datasets/?page_size=8&q=' + Q('index égalité femmes hommes entreprises 50 salariés'))['data']]
    return out


def lancer(g):
    t = time.time()
    try: S[g.__name__] = g()
    except Exception as e: S[g.__name__] = f'{type(e).__name__} {e}'
    print(g.__name__, round(time.time() - t), 's', file=sys.stderr)


with ThreadPoolExecutor(7) as x: list(x.map(lancer, P))
open('sonde.json', 'w').write('{}'); print(json.dumps(S, ensure_ascii=False, indent=1))
