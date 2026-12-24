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
def constit():
    """Natures des décisions du fonds CONSTIT, et contenu des décisions sur les référendums nationaux et d'initiative partagée."""
    import tarfile
    from html import unescape
    B = 'https://echanges.dila.gouv.fr/OPENDATA/CONSTIT/'; L = sorted(set(re.findall(r'href="([^"]+\.tar\.gz)"', texte(telecharger(B))))); N, D = Counter(), []
    champ = lambda x, c: unescape((re.search(rf'<{c}>([^<]*)', x) or ['', ''])[1]).strip()
    for a in L:
        with tarfile.open(fileobj=io.BytesIO(telecharger(B + a, delai=400))) as t:
            for m in t:
                if not m.isfile() or not m.name.endswith('.xml'): continue
                x = t.extractfile(m).read().decode('utf-8', 'replace'); n = champ(x, 'NATURE'); N[n] += 1
                if n in ('REF', 'RIP') or re.search('r[ée]f[ée]rendum|consultation|pleine souverainet', champ(x, 'TITRE'), re.I): D.append([champ(x, 'NUMERO'), n, champ(x, 'DATE_DEC'), champ(x, 'TITRE'), champ(x, 'SOLUTION'), champ(x, 'URL_CC'), propre(unescape(re.sub(r'<[^>]+>', ' ', x[x.find('<CONTENU'):])))[-1500:]])
    return [N.most_common(), sorted(D, key=lambda d: d[2])]


@essai
def datagouv():
    out = {}
    for q in ('référendum', 'référendum 2005', 'référendum 1992', 'référendums résultats CDSP', 'consultation Nouvelle-Calédonie résultats', 'consultation Notre-Dame-des-Landes résultats', 'consultation collectivité unique résultats', 'référendum local'):
        try: out[q] = [[x['title'], (x.get('organization') or {}).get('name'), x['page'] if 'page' in x else x['id'], x.get('license'), [[r['title'][:90], r.get('format'), r.get('filesize'), r['url']] for r in x.get('resources', [])[:12]]] for x in j('https://www.data.gouv.fr/api/1/datasets/?page_size=12&q=' + Q(q))['data']]
        except Exception as e: out[q] = str(e)
    return out


def lancer(g):
    t = time.time()
    try: S[g.__name__] = g()
    except Exception as e: S[g.__name__] = f'{type(e).__name__} {e}'
    print(g.__name__, round(time.time() - t), 's', file=sys.stderr)


with ThreadPoolExecutor(7) as x: list(x.map(lancer, P))
open('sonde.json', 'w').write('{}'); print(json.dumps(S, ensure_ascii=False, indent=1))
