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


def ods(u):
    b = telecharger('https://data.economie.gouv.fr/api/explore/v2.1/' + u, essais=2, delai=90); return json.loads(gzip.decompress(b) if b[:2] == b'\x1f\x8b' else b)


@essai
def eco2():
    out = {}; tout = []
    for k in range(0, 1500, 100):
        r = ods(f'catalog/datasets?limit=100&offset={k}'); tout += [[d['dataset_id'], d['metas']['default']['title'], d['metas']['default']['records_count']] for d in r['results']]
        if len(r['results']) < 100: break
    out['n'] = len(tout); out['plf'] = [x for x in tout if re.search(r'plf.?20?2[4567]|lfi|voies|fiscales|remuner|participation|sanction|contrefa|douan|individuels|marches|achats|immobil', x[0] + ' ' + x[1], re.I) and not re.search(r'201\d', x[0] + x[1])][:120]
    return out


@essai
def eco3():
    out = {}
    for d in ('plf-2027-pap-operateurs-les-10-plus-hautes-remunerations', 'plf-2027-pap-operateurs-subventions-lfi-n-1-et-plf-n', 'plf-2027-operateurs-emplois-remuneres-par-l-etat', 'plf-2027-pap-operateurs-dettes-inscrites-au-bilan', 'liste-op-odac-27', 'situation-mensuelle-de-l-etat'):
        out[d] = tenter({d: lambda: ods(f'catalog/datasets/{d}/records?limit=3')['results']})[d]
    out['voies'] = tenter({'v': lambda: ods('catalog/datasets/plf2023_voies_et_moyens_t2_liste_des_depenses_fiscales/attachments')})
    out['communes'] = tenter({'c': lambda: ods('catalog/datasets/comptes-individuels-des-communes-fichier-global-2023-2024/records?limit=2&where=' + urllib.parse.quote('inom="FALAISE"'))['results'] or ods('catalog/datasets/comptes-individuels-des-communes-fichier-global-2023-2024/records?limit=1')['results']})
    out['champs'] = tenter({'c': lambda: [[f['name'], f['label'], f.get('description')] for f in ods('catalog/datasets/comptes-individuels-des-communes-fichier-global-2023-2024')['fields']]})
    return out


@essai
def cc():
    out = {}
    for n in (0, 500, 2500):
        def un():
            t = texte(telecharger(f'https://www.ccomptes.fr/fr/publications?page={n}', essais=2, delai=60)); L = re.findall(r'(?s)<li class="search-result">(.*?)</li>\s*(?=<li class="search-result">|</ul>)', t); return [len(L), L[1][:3200] if n == 0 and len(L) > 1 else [re.sub(r'\s+', ' ', re.sub('<[^>]+>', ' ', x))[:400] for x in L[:3]]]
        out[str(n)] = tenter({n: un})[n]
    return out


def lancer(g):
    t = time.time()
    try: S[g.__name__] = g()
    except Exception as e: S[g.__name__] = f'{type(e).__name__} {e}'
    print(g.__name__, round(time.time() - t), 's', file=sys.stderr)


with ThreadPoolExecutor(7) as x: list(x.map(lancer, P))
open('sonde.json', 'w').write('{}'); print(json.dumps(S, ensure_ascii=False, indent=1))
