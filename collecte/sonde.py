"""Sonde : regarde une source avant d'écrire ou de modifier un collecteur. Ne publie rien."""
import json, sys, tempfile, time, zipfile
from collections import Counter
from urllib.request import Request, urlopen
sys.path.insert(0, 'collecte')
import amendements_senat as A
from commun import UA, telecharger, texte
S = {}


def essai(nom):
    def f(g):
        t = time.time()
        try: S[nom] = g()
        except Exception as e: S[nom] = f'{type(e).__name__} {e}'
        print(nom, round(time.time() - t), 's', file=sys.stderr); open('sonde.json', 'w').write(json.dumps(S, ensure_ascii=False, indent=1)); return g
    return f


@essai('mckinsey')
def _():
    d = json.loads(texte(telecharger('https://recherche-entreprises.api.gouv.fr/search?q=344738976')))
    return [[x['siren'], x['nom_complet'], x.get('activite_principale'), x.get('tranche_effectif_salarie'), x.get('etat_administratif'), (x.get('siege') or {}).get('libelle_commune')] for x in d['results']]


@essai('ameli')
def _():
    with tempfile.TemporaryFile() as f:
        f.write(telecharger(A.URL, delai=400)); f.seek(0); z = zipfile.ZipFile(f)
        with z.open(next(i for i in z.infolist() if i.filename.endswith('.sql'))) as g: X = A.lire(g)
    L = X['origines']; sorts = Counter(l[6] for l in L); groupes = Counter(l[3] for l in L); liens = {}
    for l in L[::max(1, len(L) // 14)]:
        if not l[7]: liens[l[0]] = 'pas d’adresse'; continue
        u = 'https://www.senat.fr/amendements/' + l[7][2:]
        try: r = urlopen(Request(u, headers=UA), timeout=30); t = r.read().decode('utf-8', 'replace'); liens[u] = [r.status, len(t), l[8][:60] in t, l[2] , l[6]]
        except Exception as e: liens[u] = str(e)
        time.sleep(1)
    return {'n': X['n'], 'elus': len(X['deputes']), 'origines': len(L), 'sans adresse': sum(not l[7] for l in L), 'sorts': sorts.most_common(), 'groupes': groupes.most_common(), 'liens': liens, 'exemples': L[::max(1, len(L) // 60)], 'identiques': X['identiques'][:3], 'nid': len(X['identiques']), 'dossiers': list(X['dossiers'].items())[:8], 'bouts': Counter(b for l in L for b in l[9]).most_common(150)}


print(json.dumps(S, ensure_ascii=False, indent=1))
