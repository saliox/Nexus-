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


@essai('liens')
def _():
    out = []
    for u in ('1906A/CION_FIN/CF308', '1906A/CION_FIN/308', '1906A/CION_FIN/I-CF308', '1906A/CION-FIN/CF308', '1153/AN/11', '3210A/AN/1564', '324A/AN/742', '0324A/AN/742'):
        try: r = urlopen(Request('https://www.assemblee-nationale.fr/dyn/17/amendements/' + u, headers=UA), timeout=40); t = r.read().decode('utf-8', 'replace'); out.append([u, r.status, (re.search(r'<title>([^<]*)', t) or [0, ''])[1].strip()])
        except Exception as x: out.append([u, str(x)])
    return out


@essai('uids')
def _():
    z = zipfile.ZipFile(io.BytesIO(telecharger('https://data.assemblee-nationale.fr/static/openData/repository/17/loi/amendements_div_legis/Amendements.json.zip', essais=4))); C, ex = Counter(), {}
    for n in z.namelist()[::40]:
        if not n.endswith('.json'): continue
        a = json.loads(z.read(n))['amendement']; i = a['identification']; k = i.get('prefixeOrganeExamen'); C[k] += 1
        if len(ex.setdefault(k, [])) < 3: ex[k].append([a['uid'], i, ((a.get('pointeurFragmentTexte') or {}).get('division') or {}).get('urlDivisionTexteVise'), a.get('texteLegislatifRef'), a.get('representations')])
    return [C.most_common(), {k: v[:2] for k, v in ex.items()}]


@essai('conseil')
def _():
    out = {}
    for q in ('McKinsey', 'Boston Consulting Group', 'Bain et Compagnie', 'Roland Berger', 'Capgemini Consulting', 'Capgemini Invent', 'Capgemini Technology', 'Accenture', 'Eurogroup Consulting', 'Sopra Steria', 'Sopra Steria Consulting', 'Deloitte', 'Deloitte Conseil', 'Ernst Young Advisory', 'EY Parthenon', 'KPMG', 'KPMG Advisory', 'PwC Advisory', 'PricewaterhouseCoopers', 'Strategy', 'Wavestone', 'Sia Partners', 'Mazars', 'Forvis Mazars', 'Kearney', 'Oliver Wyman', 'CGI France', 'Inop s', 'Semeia', 'Alixio', 'BearingPoint', 'Citizing', 'Onepoint', 'Colombus Consulting', 'mc2i', 'Talan Consulting', 'Julhiet Sterwen', 'Algoe', 'Kea Partners', 'Adit', 'Espelia', 'Grant Thornton', 'Publicis Sapient', 'Mawenzi', 'Square management', 'Devoteam', 'Inetum', 'Atos', 'Beijaflore', 'KPMG Expertise', 'Finance Consult', 'Yce Partners', 'Nuova Vista', 'Vae Solis', 'Spin Partners', 'Nextcontact', 'CMI strategies', 'Advancy', 'Roland Berger Strategy'):
        try: out[q] = [[x['siren'], x['nom_complet'][:80], x.get('activite_principale'), x.get('tranche_effectif_salarie'), x.get('etat_administratif'), (x.get('siege') or {}).get('libelle_commune')] for x in json.loads(texte(telecharger('https://recherche-entreprises.api.gouv.fr/search?' + urllib.parse.urlencode({'q': q, 'per_page': 6, 'etat_administratif': 'A'}))))['results']]
        except Exception as x: out[q] = str(x)
        time.sleep(.2)
    return out


@essai('associations')
def _():
    import csv
    out = []; csv.field_size_limit(10_000_000)
    for u in ('https://data.education.gouv.fr/api/explore/v2.1/catalog/datasets/effort-financier-etat-en-faveur-des-associations/exports/csv?use_labels=true', 'https://data.economie.gouv.fr/api/explore/v2.1/catalog/datasets/plf25-donnees-de-l-annexe-jaune-effort-financier-de-l-etat-en-faveur-des-associations/exports/csv?use_labels=true'):
        L = list(csv.reader(io.StringIO(texte(telecharger(u))), delimiter=';')); t = L[0]; m = t.index('Montant'); n = lambda x: float(re.sub(r'[^0-9.,-]', '', x or '0').replace(',', '.') or 0)
        out.append([t, len(L), round(sum(n(l[m]) for l in L[1:] if len(l) > m)), L[1:4], [[l[0], l[1], l[t.index('Dénomination')], l[m]] for l in sorted(L[1:], key=lambda l: -n(l[m]) if len(l) > m else 0)[:12]]])
    d = json.loads(texte(telecharger('https://www.data.gouv.fr/api/1/datasets/?page_size=20&q=effort+financier+associations'))); out.append([[x['title'], x['id'], x['license'], x['last_modified'][:10]] for x in d['data']]); return out


print(json.dumps(S, ensure_ascii=False, indent=1))
