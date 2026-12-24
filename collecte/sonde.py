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


@essai
def ccomptes2():
    t = texte(telecharger('https://www.ccomptes.fr/fr/publications', delai=90)); i = t.find('<main'); m = [x.start() for x in re.finditer('/fr/publications/', t)]
    s = texte(telecharger('https://www.ccomptes.fr/sitemap.xml', delai=90)); P = re.findall(r'<loc>([^<]+)</loc>', s); out = {'cartes': P, 'extrait': t[m[3] - 900:m[3] + 1500] if len(m) > 3 else t[i:i + 1500], 'pages': re.findall(r'\?page=[^"]{0,80}', t)[-3:], 'formats': re.findall(r'href="(/[^"]*(?:csv|rss|export)[^"]*)"', t)[:8]}
    for u in P:
        if 'publi' in u:
            x = texte(telecharger(u, delai=120)); L = re.findall(r'<loc>([^<]+)</loc>', x); out[u] = [len(L), L[:3], L[-3:], x[:600]]
    return out


@essai
def eco2():
    out = {}; tout = []
    for k in range(0, 1300, 100):
        r = json.loads(telecharger(f'https://data.economie.gouv.fr/api/explore/v2.1/catalog/datasets?limit=100&offset={k}', essais=2, delai=60)); tout += [[d['dataset_id'], d['metas']['default']['title'], d['metas']['default']['records_count']] for d in r['results']]
        if len(r['results']) < 100: break
    out['n'] = len(tout); out['plf'] = [x for x in tout if re.search(r'plf|lfi|voies|fiscales|budget|remuner|participation|sanction|contrefa|douan', x[0] + ' ' + x[1], re.I) and not re.search(r'201\d', x[0] + x[1])][:90]
    for d in ('plf-2027-pap-operateurs-les-10-plus-hautes-remunerations', 'plf-2027-pap-operateurs-subventions-lfi-n-1-et-plf-n', 'plf-2027-operateurs-emplois-remuneres-par-l-etat', 'plf-2027-pap-operateurs-dettes-inscrites-au-bilan', 'situation-mensuelle-de-l-etat'): out[d] = tenter({d: lambda: json.loads(telecharger(f'https://data.economie.gouv.fr/api/explore/v2.1/catalog/datasets/{d}/records?limit=2', delai=40))['results']})[d]
    out['voies'] = tenter({'v': lambda: json.loads(telecharger('https://data.economie.gouv.fr/api/explore/v2.1/catalog/datasets/plf2023_voies_et_moyens_t2_liste_des_depenses_fiscales/attachments', delai=40))})
    return out


@essai
def euro():
    out = {}
    for q in ('europeennes 2024 resultats', 'elections europeennes 1979 2009', 'europeennes 2019 resultats definitifs', 'elections legislatives 1958 2012'):
        out[q] = tenter({q: lambda: [[d['title'][:110], d['id'], (d.get('organization') or {}).get('name'), len(d['resources']), [r['url'][-70:] for r in d['resources'][:4]]] for d in json.loads(telecharger('https://www.data.gouv.fr/api/1/datasets/?page_size=6&q=' + urllib.parse.quote(q), essais=2, delai=40))['data']]})[q]
    return out


def lancer(g):
    t = time.time()
    try: S[g.__name__] = g()
    except Exception as e: S[g.__name__] = f'{type(e).__name__} {e}'
    print(g.__name__, round(time.time() - t), 's', file=sys.stderr)


with ThreadPoolExecutor(7) as x: list(x.map(lancer, P))
open('sonde.json', 'w').write('{}'); print(json.dumps(S, ensure_ascii=False, indent=1))
