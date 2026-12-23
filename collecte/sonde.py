"""Sonde : regarde la structure réelle des sources avant d'écrire un collecteur. Lancée à la main, ne publie rien."""
import csv, io, json, re, sys, zipfile
import xml.etree.ElementTree as ET
from collections import Counter
from commun import telecharger, texte
S = {}


def essai(nom):
    def d(f):
        try: S[nom] = f()
        except Exception as x: S[nom] = f'ÉCHEC {type(x).__name__} {x}'
    return d


@essai('hatvp')
def _():
    b = telecharger('https://www.hatvp.fr/livraison/merge/declarations.xml'); T, Q, N, G, ex, tags = Counter(), Counter(), Counter(), [], {}, Counter()
    for _, e in ET.iterparse(io.BytesIO(b)):
        if e.tag != 'declaration': continue
        g = e.find('general'); t = e.findtext('general/typeDeclaration/id') or '?'; T[t] += 1
        Q[(t, e.findtext('general/qualiteMandat/codCategorieMandat') or '')] += 1
        if len(G) < 3 and g is not None: G.append(ET.tostring(g, 'unicode')[:3500])
        for x in e:
            tags[x.tag] += 1; it = x.findall('items/items')
            if it: N[(t, x.tag)] += len(it)
            if it and x.tag not in ex and 'onjoint' not in x.tag and 'ollab' not in x.tag: ex[x.tag] = ET.tostring(it[0], 'unicode')[:1500]
        e.clear()
    return {'types': T.most_common(), 'categories': [[*k, v] for k, v in Q.most_common(40)], 'items': [[*k, v] for k, v in N.most_common(60)], 'balises': tags.most_common(), 'general': G, 'exemples': ex}


@essai('rne')
def _():
    d = json.loads(texte(telecharger('https://www.data.gouv.fr/api/1/datasets/5c34c4d1634f4173183a64f1/'))); out = []
    for r in d['resources']:
        x = [r['title'], r['url'], r.get('filesize')]
        if re.search('maires|region|depart|president', r['title'], re.I) and 'conseillers-municipaux' not in r['title']:
            t = texte(telecharger(r['url'])).splitlines(); x += [len(t), t[:3]]
        out.append(x)
    return out


@essai('reserve')
def _():
    out = []
    for a in range(2012, 2019):
        u = f'https://data.assemblee-nationale.fr/static/openData/repository/RESERVE_PARLEMENTAIRE/{a}_reserve_parlementaire.csv.zip'
        try:
            z = zipfile.ZipFile(io.BytesIO(telecharger(u, essais=1))); n = z.namelist()[0]; t = texte(z.read(n)).splitlines(); out.append([a, z.namelist(), len(t), t[:4]])
        except Exception as x: out.append([a, str(x)])
    p = texte(telecharger('https://data.assemblee-nationale.fr/autres/reserve-parlementaire', essais=1)); out.append(re.findall(r'href="([^"]*(?:reserve|RESERVE)[^"]*)"', p))
    return out


@essai('reserve senat')
def _():
    out = []
    for u in ('https://www.senat.fr/dotation-daction-parlementaire.html', 'https://data.senat.fr/dotation-daction-parlementaire/', 'https://data.senat.fr/'):
        try: p = texte(telecharger(u, essais=1)); out.append([u, len(p), re.findall(r'href="([^"]*(?:reserve|dotation|\.csv|\.zip)[^"]*)"', p)[:30]])
        except Exception as x: out.append([u, str(x)])
    return out


@essai('avis hatvp')
def _():
    p = texte(telecharger('https://www.hatvp.fr/consulter-les-deliberations-et-avis/')); i = p.find('<main'); return [len(p), re.sub(r'\s+', ' ', p[i:i + 6000]), re.findall(r'href="([^"]+)"', p)[60:160], re.findall(r'(?:ajax|admin-ajax|wp-json|\.json|\.csv)[^"\' ]{0,120}', p)[:20]]


@essai('questions')
def _():
    out = []
    for leg in (17, 16, 15, 14):
        for s in (f'https://data.assemblee-nationale.fr/static/openData/repository/{leg}/questions/questions_gouvernement/Questions_gouvernement.json.zip', f'https://data.assemblee-nationale.fr/static/openData/repository/{leg}/questions/questions_ecrites/Questions_ecrites.json.zip',
                  f'https://data.assemblee-nationale.fr/static/openData/repository/{leg}/questions/questions_gouvernement/Questions_gouvernement_{"XVII" if leg == 17 else "XVI" if leg == 16 else "XV" if leg == 15 else "XIV"}.json.zip', f'https://data.assemblee-nationale.fr/static/openData/repository/{leg}/questions/questions_ecrites/Questions_ecrites_{"XVI" if leg == 16 else "XV" if leg == 15 else "XIV"}.json.zip'):
            try: b = telecharger(s, essais=1); z = zipfile.ZipFile(io.BytesIO(b)); out.append([s, len(b), len(z.namelist()), z.namelist()[:2]])
            except Exception as x: out.append([s, str(x)])
    return out


@essai('question ecrite')
def _():
    p = texte(telecharger('https://data.assemblee-nationale.fr/travaux-parlementaires/questions/questions-ecrites')); L = re.findall(r'href="([^"]+\.zip)"', p); z = zipfile.ZipFile(io.BytesIO(telecharger('https://data.assemblee-nationale.fr' + next(x for x in L if 'json' in x)))); n = z.namelist(); q = json.loads(z.read(n[len(n) // 2])); return [L, len(n), q]


print(json.dumps(S, ensure_ascii=False, indent=1))
