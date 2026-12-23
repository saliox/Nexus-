"""Sonde : regarde la structure réelle des sources avant d'écrire un collecteur. Lancée à la main, ne publie rien."""
import io, json, re, tarfile, time, zipfile
from collections import Counter
from urllib.request import Request, urlopen
from commun import UA, telecharger, texte
S = {}


def essai(nom):
    def d(f):
        t = time.time()
        try: S[nom] = f()
        except Exception as x: S[nom] = f'ÉCHEC {type(x).__name__} {x}'
        S[nom + ' (s)'] = round(time.time() - t)
    return d


def gouv(q, n=6):
    d = json.loads(texte(telecharger('https://www.data.gouv.fr/api/1/datasets/?page_size=%d&q=%s' % (n, q))))
    return [[x['title'][:110], x['id'], (x.get('organization') or {}).get('name'), x['last_modified'][:10], [[r['title'][:60], r['format'], r.get('filesize'), r['url'][-110:]] for r in x['resources'][:7]]] for x in d['data']]


@essai('constit')
def _():
    b = telecharger('https://echanges.dila.gouv.fr/OPENDATA/CONSTIT/Freemium_constit_global_20261108-140000.tar.gz', delai=400); t = tarfile.open(fileobj=io.BytesIO(b)); N, C, ex, sol, titres = 0, Counter(), {}, Counter(), []
    for m in t:
        if not m.name.endswith('.xml'): continue
        N += 1; x = t.extractfile(m).read().decode('utf-8', 'replace'); nat = (re.search(r'<NATURE>([^<]*)', x) or [0, '?'])[1]; so = (re.search(r'<SOLUTION>([^<]*)', x) or [0, '?'])[1]; C[nat] += 1; sol[(nat, so)] += 1
        if nat not in ex: ex[nat] = re.sub(r'\s+', ' ', x)[:3800 if nat in ('DC', 'AN') else 700]
        if nat == 'AN' and 'nélig' in so and len(titres) < 6: titres.append([m.name[-60:], (re.search(r'<TITRE>([^<]*)', x) or [0, ''])[1], re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', x[x.find('<CONTENU'):]))[:2200]])
    return [len(b), N, C.most_common(), [[*k, v] for k, v in sol.most_common(50)], ex, titres]


@essai('presse')
def _():
    L = json.loads(texte(telecharger('https://www.data.gouv.fr/api/1/datasets/5c5e558f06e3e7266c232bba/'))); u = next(r['url'] for r in L['resources'] if r['format'] == 'json'); d = json.loads(texte(telecharger(u))); d = d if isinstance(d, list) else d.get('results') or d
    K = [x.get('fields', x) for x in d]; return [u, len(K), K[:2], Counter(str(x.get('annee') or x.get('year') or x.get('exercice')) for x in K).most_common(12), [r['title'] for r in L['resources']]]


@essai('veille')
def _():
    out = []
    for f in ('dissolutions', 'regimes-exception', 'ordonnances', 'censures-depuis-1959', 'historique-49'):
        try: t = texte(telecharger(f'https://veille-democratique.fr/api/export/{f}.csv', essais=1)).splitlines(); out.append([f, len(t), t[:3]])
        except Exception as x: out.append([f, str(x)])
    d = json.loads(texte(telecharger('https://www.data.gouv.fr/api/1/datasets/6b1b15d4283e6e54dc74e95e/'))); out.append([d.get('license'), d.get('description')[:1200]]); return out


@essai('dossiers legislatifs')
def _():
    b = telecharger('https://data.assemblee-nationale.fr/static/openData/repository/17/loi/dossiers_legislatifs/Dossiers_Legislatifs.json.zip'); z = zipfile.ZipFile(io.BytesIO(b)); N = z.namelist(); D = [n for n in N if 'dossierParlementaire' in n]; q = json.loads(z.read(D[0]))['dossierParlementaire']; return [len(b), len(N), D[:2], q['uid'], q['titreDossier']]


@essai('liens amendements')
def _():
    out = []
    for u in ('17/amendements/1906A/AN/1308', '17/amendements/1906A/AN/I-1308', '17/amendements/0324C/AN/3452', '17/amendements/2851/CION_LOIS/2', '17/amendements/2851/CION-LOIS/2'):
        try: r = urlopen(Request('https://www.assemblee-nationale.fr/dyn/' + u, headers=UA), timeout=40); t = r.read().decode('utf-8', 'replace'); out.append([u, r.status, r.geturl(), (re.search(r'<title>([^<]*)', t) or [0, ''])[1].strip()])
        except Exception as x: out.append([u, str(x)])
    return out


@essai('amendements 16')
def _():
    r = urlopen(Request('https://data.assemblee-nationale.fr/static/openData/repository/16/loi/amendements_div_legis/Amendements.json.zip', headers=UA), timeout=60); n = r.headers.get('Content-Length'); r.close(); return n


@essai('jeux')
def _():
    out = {}
    for q in ('cabinets+de+conseil', 'prestations+intellectuelles+Etat', 'subventions+associations+Etat+2024', 'effort+financier+associations', 'subventions+vers%C3%A9es+associations+minist%C3%A8re', 'd%C3%A9put%C3%A9s+circonscriptions+indicateurs', 'n%C3%A9gociation+haute+autorit%C3%A9+transparence', 'publicit%C3%A9+Etat+campagnes', 'agr%C3%A9ment+anticor+associations', 'propri%C3%A9t%C3%A9+m%C3%A9dias', 'aides+entreprises+Etat+b%C3%A9n%C3%A9ficiaires', 'aides+d%27Etat+transparence'):
        try: out[q] = gouv(q, 4)
        except Exception as x: out[q] = str(x)
    return out


print(json.dumps(S, ensure_ascii=False, indent=1))
