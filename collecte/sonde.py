"""Sonde : regarde une source avant d'écrire ou de modifier un collecteur. Ne publie rien."""
import io, json, re, sys, time, urllib.parse, zipfile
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


@essai
def mandats():
    z = zipfile.ZipFile(io.BytesIO(telecharger('https://data.assemblee-nationale.fr/static/openData/repository/17/amo/tous_acteurs_mandats_organes_xi_legislature/AMO30_tous_acteurs_tous_mandats_tous_organes_historique.json.zip')))
    D = Counter(n.split('/')[-2] for n in z.namelist() if '/' in n); out = {'dossiers': D.most_common()}
    for n in z.namelist():
        if n.endswith(('PA720242.json', 'PA267605.json')): out[n] = [{k: m.get(k) for k in ('legislature', 'dateDebut', 'datePublication', 'dateFin', 'mandature')} for m in liste(json.loads(z.read(n))['acteur']['mandats']['mandat']) if m['typeOrgane'] == 'ASSEMBLEE']
    dp = [n for n in z.namelist() if 'deport' in n.lower()]; out['deports'] = [len(dp), [json.loads(z.read(n)) for n in dp[:4]]]
    return out


@essai
def deports():
    out = {}
    for u in ('https://data.assemblee-nationale.fr/static/openData/repository/17/amo/deputes_actifs_mandats_actifs_organes_divises/AMO40_deputes_actifs_mandats_actifs_organes_divises.json.zip',):
        z = zipfile.ZipFile(io.BytesIO(telecharger(u))); out[u] = Counter(n.split('/')[-2] for n in z.namelist() if '/' in n).most_common(); d = [n for n in z.namelist() if 'deport' in n.lower()]; out['n'] = len(d); out['ex'] = [json.loads(z.read(n)) for n in d[:5]]
    return out


@essai
def wikidata():
    q = 'SELECT ?p ?l ?an ?pe ?se WHERE { ?p wdt:P31 wd:Q5 . { ?p wdt:P4123 ?an . ?p wdt:P1186 ?pe } UNION { ?p wdt:P4123 ?an . ?p wdt:P1808 ?se } UNION { ?p wdt:P1808 ?se . ?p wdt:P1186 ?pe } OPTIONAL { ?p rdfs:label ?l . FILTER(lang(?l)="fr") } }'
    d = j('https://query.wikidata.org/sparql?format=json&query=' + Q(q)); return [[b.get(k, {}).get('value', '').split('/')[-1] for k in ('p', 'l', 'an', 'pe', 'se')] for b in d['results']['bindings']]


@essai
def datagouv():
    out = {}
    for q in ('CNCCFP emprunts partis politiques', 'legislatives 2024 resultats definitifs 2nd tour', 'legislatives 2024 candidatures', 'index egalite professionnelle', 'aides financieres ADEME', 'registre transparence union europeenne', 'deports deputes', 'France 2030 laureats', 'aides PAC beneficiaires', 'transparence sante liens interets', 'municipales 2026 resultats', 'petitions assemblee nationale', 'credit impot recherche', 'aides entreprises covid', 'bilans GES', 'senatoriales 2026'):
        try: out[q] = [[x['title'], (x.get('organization') or {}).get('name'), x['id'], x.get('last_modified', '')[:10], [[r['title'][:80], r.get('format'), r.get('filesize'), r['url']] for r in x.get('resources', [])[:6]]] for x in j('https://www.data.gouv.fr/api/1/datasets/?page_size=4&q=' + Q(q))['data']]
        except Exception as e: out[q] = str(e)
    return out


@essai
def europe():
    out = {}
    for q in ('transparency register', 'meetings commission representatives', 'interest representatives'):
        try: out[q] = [[(x.get('title') or {}).get('en'), x.get('id'), x.get('modified'), [[(d.get('format') or {}).get('id'), (d.get('access_url') or d.get('download_url') or [''])[0]] for d in (x.get('distributions') or [])[:8]]] for x in j('https://data.europa.eu/api/hub/search/search?filter=dataset&limit=6&q=' + Q(q))['result']['results']]
        except Exception as e: out[q] = str(e)
    return out


@essai
def petitions():
    out = {}
    for u in ('https://petitions.assemblee-nationale.fr/robots.txt', 'https://petitions.assemblee-nationale.fr/initiatives?order=most_voted', 'https://petitions.senat.fr/robots.txt', 'https://petitions.senat.fr/initiatives?order=most_voted'):
        try:
            with urlopen(Request(u, headers=UA), timeout=40) as r: t = texte(r.read()); out[u] = [r.status, len(t), t[:600] if 'robots' in u else re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', t))[1500:4500]]
        except Exception as e: out[u] = str(e)
    return out


@essai
def documents():
    z = zipfile.ZipFile(io.BytesIO(telecharger('https://data.assemblee-nationale.fr/static/openData/repository/17/loi/dossiers_legislatifs/Dossiers_Legislatifs.json.zip'))); T, ex, D = Counter(), {}, Counter()
    for n in z.namelist():
        if not n.endswith('.json'): continue
        x = json.loads(z.read(n)); d = x.get('document')
        if d:
            c = d.get('classification') or {}; k = ((c.get('type') or {}).get('code'), (c.get('sousType') or {}).get('code') if isinstance(c.get('sousType'), dict) else None); T[str(k)] += 1
            if k[0] in ('PION', 'RINF', 'RAPP', 'RION') and k[0] not in ex: ex[k[0]] = d
        else:
            p = x.get('dossierParlementaire') or {}; D[str((p.get('procedureParlementaire') or {}).get('libelle'))] += 1
    return {'types': T.most_common(40), 'procedures': D.most_common(30), 'ex': {k: json.dumps(v, ensure_ascii=False)[:2600] for k, v in ex.items()}}


def lancer(g):
    t = time.time()
    try: S[g.__name__] = g()
    except Exception as e: S[g.__name__] = f'{type(e).__name__} {e}'
    print(g.__name__, round(time.time() - t), 's', file=sys.stderr)


with ThreadPoolExecutor(7) as x: list(x.map(lancer, P))
open('sonde.json', 'w').write('{}'); print(json.dumps(S, ensure_ascii=False, indent=1))
