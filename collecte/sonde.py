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
def ministres():
    """Anciens ministres qui ont deux fiches : dates de naissance et fonctions ministérielles d'après Wikidata, par identifiant du Parlement européen ou de l'Assemblée."""
    pe = '1171 1028 874 888 937 1153 429 1084 2127 885 786 573'.split(); an = '793278 1587 332'.split()
    q = 'SELECT ?p ?l ?pe ?an ?n (GROUP_CONCAT(DISTINCT ?fl; separator=" / ") AS ?f) WHERE { { VALUES ?pe {' + ' '.join(f'"{x}"' for x in pe) + '} ?p wdt:P1186 ?pe } UNION { VALUES ?an {' + ' '.join(f'"{x}"' for x in an) + '} ?p wdt:P4123 ?an } OPTIONAL { ?p wdt:P569 ?n } OPTIONAL { ?p rdfs:label ?l . FILTER(lang(?l)="fr") } OPTIONAL { ?p p:P39 ?m . ?m ps:P39 ?o . ?o rdfs:label ?ol . FILTER(lang(?ol)="fr" && regex(?ol, "inistre|ecrétaire", "i")) OPTIONAL { ?m pq:P580 ?d } BIND(CONCAT(?ol, " ", SUBSTR(STR(?d), 1, 10)) AS ?fl) } } GROUP BY ?p ?l ?pe ?an ?n'
    d = j('https://query.wikidata.org/sparql?format=json&query=' + Q(q)); return [[b.get(k, {}).get('value', '').split('/entity/')[-1] for k in ('p', 'l', 'pe', 'an', 'n', 'f')] for b in d['results']['bindings']]


def lancer(g):
    t = time.time()
    try: S[g.__name__] = g()
    except Exception as e: S[g.__name__] = f'{type(e).__name__} {e}'
    print(g.__name__, round(time.time() - t), 's', file=sys.stderr)


with ThreadPoolExecutor(7) as x: list(x.map(lancer, P))
open('sonde.json', 'w').write('{}'); print(json.dumps(S, ensure_ascii=False, indent=1))
