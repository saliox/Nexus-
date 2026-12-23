"""Relevé d'échantillons réels des sources officielles (outil de développement)."""
import collections, io, json, zipfile
from pathlib import Path
from urllib.request import Request, urlopen
UA = {'User-Agent': 'NexusFrance/1.0 (+https://github.com/saliox/Nexus-)'}
def lit(u):
    with urlopen(Request(u, headers=UA), timeout=300) as x: return x.read()
def coupe(o, d=0, n=3):
    if isinstance(o, dict): return {k: coupe(v, d + 1, n) for k, v in o.items() if not k.startswith('@xmlns')}
    if isinstance(o, list): return [f'x{len(o)}'] + [coupe(v, d + 1, n) for v in o[:n]]
    return o[:220] if isinstance(o, str) else o
R = {}
def bloc(nom):
    def deco(f):
        try: R[nom] = f()
        except Exception as e: R[nom] = f'ERREUR {type(e).__name__}: {e}'
    return deco
D = 'https://static.data.gouv.fr/resources/'
@bloc('csv')
def _():
    out = {}
    for n, u in {
        'gouv': D + 'historique-des-gouvernements-de-la-veme-republique/20250313-105416/liste-membres-gouvernements-5eme-republique.csv',
        'pm': D + 'historique-des-gouvernements-de-la-veme-republique/20250313-105416/liste-premiers-ministres-5eme-republique.csv',
        'presidents': D + 'historique-des-gouvernements-de-la-veme-republique/20250313-105416/liste-presidents-5eme-republique.csv',
        'adlc_sanctions': D + 'entreprises-sanctionnees-financierement-par-lautorite-de-la-concurrence-depuis-2009/4a21efdb-e11b-4f5e-9b77-df5790899453/20261220-110024/sanctions-depuis-2009.csv',
        'adlc_meta': D + 'decisions-publiees-par-lautorite-de-la-concurrence-depuis-1988/f5311517-e389-4951-9196-3daf3f3a7193/20261220-110023/metadata-publications-adlc.csv',
        'parrainages22': D + 'parrainages-des-candidats-a-lelection-presidentielle-francaise-de-2022/20220307-183308/parrainagestotal.csv',
        'parrainages17': D + 'parrainages/20170320-103202/parrainagestotal.csv',
        'rne_regions': D + 'repertoire-national-des-elus-1/20261120-104618/elus-conseiller-regional-cr.csv',
        'pres1969': D + 'election-presidentielle-1969-resultats-par-departement/20160821-230214/France-politique.fr_Presidentielle_1969.csv',
        'candidats2027': 'https://hemicycle-france.fr/data/export/candidatures-presidentielle-2027.csv',
        'elusen': 'https://data.senat.fr/data/senateurs/ODSEN_ELUSEN.csv', 'histo': 'https://data.senat.fr/data/senateurs/ODSEN_HISTOGROUPES.csv',
        'elueur': 'https://data.senat.fr/data/senateurs/ODSEN_ELUEUR.csv'}.items():
        try:
            b = lit(u)
            try: t = b.decode('utf-8-sig'); e = 'utf-8'
            except UnicodeDecodeError: t = b.decode('cp1252', 'replace'); e = 'cp1252'
            L = [l for l in t.splitlines() if not l.startswith('%')]
            out[n] = {'enc': e, 'lignes': len(L), 'tete': [l[:900] for l in L[:4]], 'fin': L[-1][:300]}
        except Exception as x: out[n] = str(x)
    return out
@bloc('hatvp')
def _():
    P = json.loads(lit('https://www.hatvp.fr/agora/opendata/agora_repertoire_opendata.json'))['publications']
    c = collections.Counter(p['categorieOrganisation']['label'] for p in P)
    t = collections.Counter(p.get('typeIdentifiantNational') for p in P)
    riche = max((p for p in P if p.get('clients')), key=lambda p: len(p['clients']) if len(p['clients']) < 12 else 0)
    act = next(p for p in P if p['denomination'].upper().startswith('MEDEF') or 'MOUVEMENT DES ENTREPRISES' in p['denomination'].upper())
    return {'categories': c.most_common(), 'types': t.most_common(), 'cles': collections.Counter(k for p in P for k in p).most_common(), 'client': coupe(riche), 'activites': coupe(act, n=2)}
@bloc('an')
def _():
    z = zipfile.ZipFile(io.BytesIO(lit('https://data.assemblee-nationale.fr/static/openData/repository/17/amo/tous_acteurs_mandats_organes_xi_legislature/AMO30_tous_acteurs_tous_mandats_tous_organes_historique.json.zip')))
    org, act, types, leg = {}, None, collections.Counter(), collections.Counter()
    ex = {}
    for n in z.namelist():
        if '/organe/' in n:
            o = json.loads(z.read(n))['organe']; types[o['codeType']] += 1
            if o['codeType'] in ('GP', 'PARPOL', 'MINISTERE', 'GOUVERNEMENT', 'COMPER', 'ASSEMBLEE') and o['codeType'] not in ex: ex[o['codeType']] = coupe(o)
    m = collections.Counter()
    for n in z.namelist():
        if '/acteur/' in n:
            a = json.loads(z.read(n))['acteur']; M = (a.get('mandats') or {}).get('mandat') or []; M = M if isinstance(M, list) else [M]
            for x in M: m[x['typeOrgane']] += 1
            if any(x['typeOrgane'] == 'ASSEMBLEE' for x in M): leg.update({x.get('legislature') for x in M if x['typeOrgane'] == 'ASSEMBLEE'})
            if a['etatCivil']['ident']['nom'] == 'Habib' : act = a
    ass = [coupe(x) for x in act['mandats']['mandat'] if x['typeOrgane'] in ('ASSEMBLEE', 'GP', 'PARPOL')][:4] if act else None
    if act: act = {k: coupe(v) for k, v in act.items() if k != 'mandats'}
    return {'types_organes': types.most_common(), 'types_mandats': m.most_common(), 'legislatures': leg.most_common(), 'ex': ex, 'acteur': act, 'mandats': ass}
@bloc('pe')
def _():
    B = 'https://data.europarl.europa.eu/api/v2/'
    H = {**UA, 'Accept': 'application/ld+json'}
    o = {}
    for k, u in {'courants': B + 'meps/show-current?country-of-representation=FR&format=application%2Fld%2Bjson&offset=0&limit=100', 'tous': B + 'meps?country-of-representation=FR&format=application%2Fld%2Bjson&offset=0&limit=1000', 'un': B + 'meps/96742?format=application%2Fld%2Bjson'}.items():
        try:
            j = json.loads(lit(u)); o[k] = {'n': len(j['data']), 'ex': coupe(j['data'][:1], n=3)}
        except Exception as e: o[k] = str(e)
    return o
@bloc('cnccfp')
def _():
    j = json.loads(lit('https://www.data.gouv.fr/api/1/organizations/?q=cnccfp'))['data']; out = []
    for g in j[:2]:
        d = json.loads(lit(f"https://www.data.gouv.fr/api/1/datasets/?organization={g['id']}&page_size=100"))['data']
        for x in d: out.append([x['title'], x['id'], str(x.get('last_update'))[:10]])
    return out
Path('sonde.json').write_text(json.dumps(R, ensure_ascii=False, indent=1), encoding='utf-8')
