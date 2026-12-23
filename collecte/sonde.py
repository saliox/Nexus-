"""Sonde : regarde la structure réelle des sources avant d'écrire un collecteur. Lancée à la main, ne publie rien."""
import io, json, re, time, zipfile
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


@essai('amendements')
def _():
    out = []
    for u in ('17/loi/amendements_div_legis/Amendements.json.zip', '17/loi/amendements_div_legis/Amendements_XVII.json.zip'):
        try:
            r = urlopen(Request('https://data.assemblee-nationale.fr/static/openData/repository/' + u, headers=UA), timeout=60); out.append([u, r.headers.get('Content-Length'), r.headers.get('Accept-Ranges')]); r.close()
        except Exception as x: out.append([u, str(x)])
    p = texte(telecharger('https://data.assemblee-nationale.fr/travaux-parlementaires/amendements/tous-les-amendements')); out.append(re.findall(r'href="([^"]+\.zip)"', p))
    return out


@essai('amendements contenu')
def _():
    b = telecharger('https://data.assemblee-nationale.fr/static/openData/repository/17/loi/amendements_div_legis/Amendements.json.zip', delai=500); z = zipfile.ZipFile(io.BytesIO(b)); N = z.namelist(); ex, n, tot = [], 0, 0
    M = re.compile(r'(?i)[^.<>]{0,60}\b(travaill[ée]e? avec|propos[ée]e? par|sugg[ée]r[ée]e? par|[ée]labor[ée]e? avec|r[ée]dig[ée]e? avec|inspir[ée]e? (?:de|par|d\')|issue? d.une? (?:proposition|[ée]change)|en lien avec|en collaboration avec|co-?construit)[^.<>]{0,140}')
    for k in N[::40]:
        t = z.read(k).decode('utf-8'); tot += 1
        m = M.search(t)
        if m: n += 1; ex.append(m[0])
    return [len(b), len(N), N[:3], json.loads(z.read(N[len(N) // 2])), tot, n, ex[:60]]


@essai('rencontres eurodeputes')
def _():
    out = []
    for u in ('https://www.europarl.europa.eu/meps/en/search-meetings?exportFormat=CSV&countryCode=FR', 'https://www.europarl.europa.eu/meps/fr/search-meetings?textualSearch=&fromDate=01/01/2026&toDate=31/01/2026&exportFormat=CSV', 'https://www.europarl.europa.eu/meps/fr/search-meetings', 'https://www.europarl.europa.eu/meps/fr/131580/MANON_AUBRY/meetings/past'):
        try: b = telecharger(u, essais=1, delai=90); t = texte(b); out.append([u, len(b), re.sub(r'\s+', ' ', t[:1500]) if 'CSV' in u else [re.sub(r'\s+', ' ', t[i.start() - 200:i.start() + 900]) for i in list(re.finditer(r'(?i)csv|erpl_subtitle|europarl-expandable', t))[:3]]])
        except Exception as x: out.append([u, str(x)])
    return out


@essai('aides presse')
def _(): return gouv('aides+%C3%A0+la+presse+titres') + gouv('aide+pluralisme+presse+culture', 4)


@essai('conseil')
def _(): return gouv('prestations+de+conseil+cabinets+Etat') + gouv('recours+conseils+ext%C3%A9rieurs+jaune', 4)


@essai('subventions')
def _(): return gouv('subventions+associations+PLF+jaune+vers%C3%A9es', 6) + gouv('associations+subventionn%C3%A9es+Etat', 4)


@essai('ineligibilites')
def _(): return gouv('in%C3%A9ligibilit%C3%A9+Conseil+constitutionnel+comptes+de+campagne', 5) + gouv('d%C3%A9cisions+Conseil+constitutionnel', 5)


@essai('conseil constitutionnel')
def _():
    out = []
    for u in ('https://echanges.dila.gouv.fr/OPENDATA/CONSTIT/', 'https://www.conseil-constitutionnel.fr/les-decisions', 'https://qpc360.conseil-constitutionnel.fr/'):
        try: t = texte(telecharger(u, essais=1, delai=60)); out.append([u, len(t), re.findall(r'href="([^"]+)"', t)[-30:]])
        except Exception as x: out.append([u, str(x)])
    return out


@essai('autres')
def _(): return gouv('aide+publique+partis+politiques', 5) + gouv('publicit%C3%A9+communication+gouvernementale+d%C3%A9penses', 4) + gouv('Cour+des+comptes+rapports', 4) + gouv('cabinets+minist%C3%A9riels+effectifs', 4) + gouv('municipales+2026+r%C3%A9sultats', 4)


print(json.dumps(S, ensure_ascii=False, indent=1))
