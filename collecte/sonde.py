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


@essai('origines')
def _():
    import random, tempfile, amendements as A
    from commun import norm
    with tempfile.TemporaryFile() as f:
        f.write(telecharger(A.B + '17/loi/amendements_div_legis/Amendements.json.zip', essais=4)); f.seek(0); r = A.lire(f, A.dossiers('17'))
    C = Counter(norm(re.sub(r"^(?:l['’]|la |le |les |des |d['’]|de |du )", '', o)) for l in r['origines'] for o in l[11]); random.seed(3)
    return {'n': r['n'], 'total': len(r['origines']), 'orgs': C.most_common(420), 'phrases': [[l[10], l[11]] for l in random.sample(r['origines'], 90)], 'une': r['origines'][0], 'identiques': len(r['identiques']), 'ex': r['identiques'][:3] + r['identiques'][-2:], 'deputes': len(r['deputes']), 'taille': len(json.dumps(r))}


@essai('associations')
def _():
    out = []
    for i in ('6b1a23c3a7ba8d23468b6f28', '67884ef83b74bb8c78133b6d', '655d44fd721472836cd2b6a4'):
        d = json.loads(texte(telecharger(f'https://www.data.gouv.fr/api/1/datasets/{i}/'))); u = next(x['url'] for x in d['resources'] if x['format'] == 'csv'); b = telecharger(u); L = texte(b).splitlines(); out.append([d['title'], d.get('license'), u, len(b), len(L), L[:4]])
    return out


@essai('autres')
def _():
    out = {}
    for q in ('jaune+budgetaire+conseils+exterieurs', 'PLF+2026+annexe', 'cabinets+conseil', 'MIG+aides+Etat', 'subventions+SCDL+2025', 'frais+representation+maire', 'frais+de+mandat', 'commission+deontologie+pantouflage', 'jets+gouvernement+deplacements', 'crédit+impot+recherche+beneficiaires', 'indemnites+elus', 'collaborateurs+cabinets+ministeriels', 'nominations+president+republique', 'conventions+collectivites+subventions'):
        try: out[q] = gouv(urllib.parse.quote(q, safe='+'), 5)
        except Exception as x: out[q] = str(x)
    return out


print(json.dumps(S, ensure_ascii=False, indent=1))
