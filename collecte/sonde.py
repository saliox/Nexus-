"""Relève le statut et la structure réelle des sources officielles, avant d'écrire un collecteur."""
import io, json, re, sys, zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import quote
from urllib.request import Request, urlopen

UA = {'User-Agent': 'NexusFrance/1.0 (+https://github.com/saliox/Nexus-)'}
AN = 'https://data.assemblee-nationale.fr/static/openData/repository/17/amo/'
URLS = f"""
https://www.hatvp.fr/agora/opendata/agora_repertoire_opendata.json
https://www.hatvp.fr/livraison/opendata/liste.csv
{AN}deputes_actifs_mandats_actifs_organes/AMO10_deputes_actifs_mandats_actifs_organes.json.zip
{AN}tous_acteurs_mandats_organes_xi_legislature/AMO30_tous_acteurs_tous_mandats_tous_organes_historique.json.zip
https://data.assemblee-nationale.fr/acteurs/historique-des-deputes
https://data.assemblee-nationale.fr/acteurs/deputes-en-exercice
https://data.senat.fr/data/senateurs/ODSEN_GENERAL.json
https://data.senat.fr/data/senateurs/ODSEN_ELUSEN.csv
https://data.senat.fr/data/senateurs/ODSEN_HISTOGROUPES.csv
https://data.senat.fr/les-senateurs/
https://www.senat.fr/api-senat/senateurs.json
https://www.europarl.europa.eu/meps/fr/full-list/xml?country=FR
https://data.europarl.europa.eu/api/v2/meps?country-of-representation=FR&format=application%2Fld%2Bjson&offset=0&limit=5
https://recherche-entreprises.api.gouv.fr/search?q=nestle&per_page=2
https://www.autoritedelaconcurrence.fr/fr/liste-des-decisions-et-avis
https://www.cnil.fr/fr/les-sanctions-prononcees-par-la-cnil
""".split()
RECHERCHES = ['gouvernements Vème République', 'élection présidentielle résultats', 'candidats élection présidentielle', 'comptes partis politiques CNCCFP',
    'comptes de campagne', 'aide publique partis politiques', 'réserve parlementaire', 'sanctions CNIL', 'autorité de la concurrence', 'sanctions AMF',
    'répertoire national des élus', 'HATVP', 'cour des comptes rapports', 'convention judiciaire intérêt public', 'marchés publics données essentielles', 'députés depuis 1789', 'parrainages présidentielle']

def squelette(o, d=0):
    if d > 8: return '…'
    if isinstance(o, dict): return {k: squelette(v, d + 1) for k, v in list(o.items())[:60]}
    if isinstance(o, list): return [f'x{len(o)}'] + ([squelette(o[0], d + 1)] if o else [])
    return o[:80] if isinstance(o, str) else o

def sonde(u):
    r = {'url': u}
    try:
        with urlopen(Request(u, headers=UA), timeout=180) as x:
            b = x.read()
            r.update(statut=x.status, type=x.headers.get('Content-Type'), modifie=x.headers.get('Last-Modified'), octets=len(b))
        if b[:2] == b'PK':
            z = zipfile.ZipFile(io.BytesIO(b)); vus = {}
            for f in z.namelist(): vus.setdefault('/'.join(f.split('/')[:-1]), []).append(f)
            r['dossiers'] = {k: len(v) for k, v in vus.items()}
            r['exemples'] = {v[len(v) // 2]: squelette(json.loads(z.read(v[len(v) // 2]))) for v in list(vus.values())[:5] if v[0].endswith('.json')}
        elif b.lstrip()[:1] in (b'[', b'{'):
            r['squelette'] = squelette(json.loads(b))
        elif 'html' in (r['type'] or ''):
            t = b.decode('utf-8', 'replace')
            r['titre'] = (re.search(r'<title>(.*?)</title>', t, re.S) or ['', ''])[1].strip()[:150]
            r['liens'] = sorted(set(re.findall(r'href="([^"]+\.(?:zip|csv|json|xml|xlsx)[^"]*)"', t)))[:60]
        else:
            try: t = b.decode('utf-8')
            except UnicodeDecodeError: t = b.decode('cp1252', 'replace'); r['encodage'] = 'cp1252'
            r['debut'] = t[:3000]
    except Exception as e: r['erreur'] = f'{type(e).__name__}: {e}'
    return r

def cherche(q):
    try:
        with urlopen(Request(f'https://www.data.gouv.fr/api/1/datasets/?q={quote(q)}&page_size=8', headers=UA), timeout=90) as x: o = json.load(x)
        out = []
        for d in o['data']:
            j = {'titre': d['title'], 'org': (d.get('organization') or {}).get('name'), 'maj': str(d.get('last_update'))[:10], 'licence': d.get('license'), 'id': d['id']}
            res = d.get('resources')
            if isinstance(res, dict) and res.get('href'):
                with urlopen(Request(res['href'], headers=UA), timeout=90) as y: res = json.load(y).get('data')
            j['fichiers'] = [[(f.get('title') or '')[:70], f.get('format'), f.get('filesize'), f.get('url')] for f in (res or [])[:8]]
            out.append(j)
        return {'recherche': q, 'jeux': out}
    except Exception as e: return {'recherche': q, 'erreur': f'{type(e).__name__}: {e}'}

if __name__ == '__main__':
    with ThreadPoolExecutor(6) as p:
        a = list(p.map(sonde, sys.argv[1:] or URLS)); b = [] if sys.argv[1:] else list(p.map(cherche, RECHERCHES))
    Path('sonde.json').write_text(json.dumps({'sources': a, 'data_gouv': b}, ensure_ascii=False, indent=1), encoding='utf-8')
    for r in a: print(r['url'], r.get('statut'), r.get('octets'), r.get('erreur', ''))
