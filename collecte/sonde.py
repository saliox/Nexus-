"""Sonde : regarde une source avant d'écrire ou de modifier un collecteur. Ne publie rien."""
import csv, io, json, re, sys, time, urllib.parse, zipfile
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


def tete(u, n=9000, delai=200):
    b = telecharger(u, delai=delai); return [len(b), texte(b[:n]) if b[:2] != b'PK' else 'zip', b]


@essai
def anciens():
    """Fichiers .xls de référendums passés (données closes) et annexes d'un livre de Sciences Po : lus une fois, ici, avec des outils installés seulement pour cet essai."""
    import subprocess; subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', 'xlrd', 'pypdf', '--target', '/tmp/outils'], check=True); sys.path.insert(0, '/tmp/outils')
    import xlrd, pypdf; out = {}
    for slug in ('referendum-de-1992-571465', 'referendum-de-1992-571467', 'referendum-de-2000-571469', 'referendum-de-2000-571471', 'referendum-de-2005-571473', 'referendum-de-2005-571475', 'referendum-du-7-avril-2013-alsace-resultats-572264', 'resultats-de-la-consultation-des-electeurs-de-la-nouvelle-caledonie-du-4-novembre-2018'):
        try:
            d = j(f'https://www.data.gouv.fr/api/1/datasets/{slug}/'); u = d['resources'][0]['url']; w = xlrd.open_workbook(file_contents=telecharger(u))
            out[slug] = [u, d.get('license'), [[f.name, f.nrows, f.ncols, [f.row_values(k) for k in range(min(f.nrows, 130 if f.nrows < 200 else 8))]] for f in w.sheets()]]
        except Exception as e: out[slug] = repr(e)
    for u in ('http://www.pressesdesciencespo.fr/resources/titles/27246100996600/extras/Referendum_Annexes237.pdf', 'https://www.pressesdesciencespo.fr/resources/titles/27246100996600/extras/Referendum_Annexes237.pdf'):
        try: out['scpo'] = [p.extract_text() for p in pypdf.PdfReader(io.BytesIO(telecharger(u))).pages]; break
        except Exception as e: out['scpo'] = repr(e)
    return out


def lancer(g):
    t = time.time()
    try: S[g.__name__] = g()
    except Exception as e: S[g.__name__] = f'{type(e).__name__} {e}'
    print(g.__name__, round(time.time() - t), 's', file=sys.stderr)


with ThreadPoolExecutor(7) as x: list(x.map(lancer, P))
open('sonde.json', 'w').write('{}'); print(json.dumps(S, ensure_ascii=False, indent=1))
