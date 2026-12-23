"""Relevé d'échantillons (outil de développement, lancé à la main)."""
import csv, gzip, io, json, re, urllib.parse, urllib.request, zlib
from pathlib import Path
from commun import telecharger, texte
R = {}
def essai(nom, f):
    try: R[nom] = f()
    except Exception as e: R[nom] = f'ECHEC {type(e).__name__} {e}'[:300]
J = lambda u: json.loads(texte(telecharger(u)))
def decp():
    r = next(x for x in J('https://www.data.gouv.fr/api/1/datasets/608c055b35eb4e6ee20eb325/')['resources'] if x['url'].endswith('decp.csv.gz'))
    q = urllib.request.Request(r['url'], headers={'User-Agent': 'Nexus/1.0', 'Range': 'bytes=0-400000'})
    with urllib.request.urlopen(q, timeout=60) as x: t = zlib.decompressobj(31).decompress(x.read()).decode('utf-8', 'replace')
    L = list(csv.DictReader(io.StringIO(t))); return [r['last_modified'], list(L[0]), L[5], L[900]]
essai('decp', decp)
def page(u, motif):
    t = texte(telecharger(u)); L = list(dict.fromkeys(re.findall(r'href="([^"]*' + motif + r'[^"]*)"', t))); return [len(t), len(L), L[:12]]
for n, u, m in (('fi1', 'https://www.franceinfo.fr/vrai-ou-fake/', r'_\d+\.html'), ('fi2', 'https://www.franceinfo.fr/vrai-ou-fake/2.html', r'_\d+\.html'), ('fi9', 'https://www.franceinfo.fr/vrai-ou-fake/40.html', r'_\d+\.html'), ('tf1', 'https://www.tf1info.fr/les-verificateurs/', r'\d+\.html'), ('tf1b', 'https://www.tf1info.fr/dossier/les-verificateurs-tf1-lci/', r'\d+\.html'), ('defacto', 'https://defacto-observatoire.fr/Fact-checks/', 'fact'), ('rfi', 'https://www.rfi.fr/fr/podcasts/les-d%C3%A9ssous-de-l-infox/', 'infox'), ('euronews', 'https://fr.euronews.com/my-europe/euroverify', 'euroverify'), ('f24', 'https://www.france24.com/fr/%C3%A9missions/info-ou-intox/', 'intox'), ('surl', 'https://lessurligneurs.eu/wp-json/wp/v2/posts?per_page=3&_fields=title,link,date,excerpt,acf,tags,categories', 'x')): essai(n, lambda: page(u, m) if n != 'surl' else J(u))
def claims(u):
    p = texte(telecharger(u)); return [json.loads(x) for x in re.findall(r'<script[^>]*ld\+json[^>]*>(.*?)</script>', p, re.S) if 'ClaimReview' in x][:1]
def tf1():
    L = page('https://www.tf1info.fr/les-verificateurs/', r'\d+\.html')[2]; o = []
    for l in L[2:7]: o.append([l, json.dumps(claims(urllib.parse.urljoin('https://www.tf1info.fr/', l)), ensure_ascii=False)[:700]])
    return o
essai('tf1c', tf1)
def surl():
    p = texte(telecharger(J('https://lessurligneurs.eu/wp-json/wp/v2/posts?per_page=2')[1]['link'])); t = re.sub(r'\s+', ' ', re.sub('<[^>]+>', ' ', re.sub(r'<(script|style).*?</\1>', '', p, flags=re.S))); return t[1500:4200]
essai('surlp', surl); essai('surlc', lambda: [[c['name'], c['slug'], c['count']] for c in J('https://lessurligneurs.eu/wp-json/wp/v2/categories?per_page=60')])
essai('rob', lambda: texte(telecharger('https://www.franceinfo.fr/robots.txt'))[:1500])
def ent():
    o = []
    for n, p, a in (('NIEL', 'XAVIER', '1967-08'), ('LE PEN', 'MARINE', '1968-08'), ('GLUCKSMANN', 'RAPHAEL', '1979-10')):
        r = J('https://recherche-entreprises.api.gouv.fr/search?' + urllib.parse.urlencode({'nom_personne': n, 'prenoms_personne': p, 'date_naissance_personne_min': a + '-01', 'date_naissance_personne_max': a + '-28', 'per_page': 25}))
        o.append([n, r['total_results'], [[x['siren'], x['nom_complet'], x['nature_juridique'], x['etat_administratif'], x['categorie_entreprise'], [d for d in x['dirigeants'] if n in (d.get('nom') or '')][:1]] for x in r['results'][:8]]])
    return o
essai('ent', ent)
Path('sonde.json').write_text(json.dumps(R, ensure_ascii=False, indent=1)[:90000], encoding='utf-8')
