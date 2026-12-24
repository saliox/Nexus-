"""Sonde : regarde la structure réelle des sources avant d'écrire un collecteur. Lancée à la main, ne publie rien."""
import io, json, re, tarfile, time, urllib.parse, zipfile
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


@essai('ameli')
def _():
    out = {}
    for u in ('https://data.senat.fr/data/ameli/ameli.zip', 'https://data.senat.fr/data/dosleg/dosleg.zip'):
        try: r = urlopen(Request(u, headers=UA, method='HEAD'), timeout=40); out[u] = [r.status, r.headers.get('Content-Length'), r.headers.get('Last-Modified')]
        except Exception as x: out[u] = str(x)
    import tempfile
    t0 = time.time(); f = tempfile.TemporaryFile(); f.write(telecharger('https://data.senat.fr/data/ameli/ameli.zip', essais=3)); f.seek(0); z = zipfile.ZipFile(f); out['duree'] = round(time.time() - t0)
    out['fichiers'] = [[i.filename, i.file_size] for i in z.infolist()]; T, cour, vus = {}, None, 0
    with z.open(z.infolist()[0]) as g:
        for l in io.TextIOWrapper(g, 'utf-8', 'replace'):
            if l.startswith('COPY '): cour = l.strip()[:900]; T[cour] = [0, []]; continue
            if l.startswith('\\.'): cour = None; continue
            if cour:
                T[cour][0] += 1
                if len(T[cour][1]) < 2 or (' amd ' in cour or '.amd ' in cour) and T[cour][0] % 60000 == 0: T[cour][1].append(l[:900])
    out['tables'] = [[k, *v] for k, v in T.items()]; out['total'] = round(time.time() - t0); return out


@essai('mckinsey')
def _():
    out = {}
    for q in ({'q': 'mckinsey'}, {'q': 'mckinsey company'}, {'q': 'mckinsey & company inc france'}, {'q': 'mckinsey', 'activite_principale': '70.22Z'}, {'q': 'mckinsey', 'departement': '75'}, {'q': 'mckinsey', 'categorie_entreprise': 'ETI'}, {'q': 'mckinsey', 'categorie_entreprise': 'PME'}):
        try: d = json.loads(texte(telecharger('https://recherche-entreprises.api.gouv.fr/search?' + urllib.parse.urlencode({**q, 'per_page': 25})))); out[str(q)] = [d.get('total_results')] + [[x['siren'], x['nom_complet'], x.get('activite_principale'), x.get('tranche_effectif_salarie'), x.get('etat_administratif'), (x.get('siege') or {}).get('libelle_commune'), x.get('nature_juridique'), x.get('categorie_entreprise')] for x in d['results']]
        except Exception as x: out[str(q)] = str(x)
        time.sleep(.3)
    return out


@essai('amf')
def _():
    out = []
    for u in ('https://www.amf-france.org/fr/sanctions-transactions/decisions-de-la-commission-des-sanctions', 'https://www.amf-france.org/robots.txt', 'https://www.amf-france.org/fr'):
        try: r = urlopen(Request(u, headers=UA), timeout=40); out.append([u, r.status, len(r.read())])
        except Exception as x: out.append([u, str(x)])
    out.append(gouv('AMF+sanctions', 5)); return out


print(json.dumps(S, ensure_ascii=False, indent=1))
