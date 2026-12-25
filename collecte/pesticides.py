"""Ventes de pesticides par département depuis 2008, déclarées par les vendeurs. Les quantités sont vendues dans le département, pas forcément utilisées sur place."""
import csv, gzip, io, json, re
from collections import defaultdict
from datetime import date

from commun import Recolte, frais, propre, telecharger

JEU = 'https://www.data.gouv.fr/api/1/datasets/5d834121634f414ba39e92d2/'
SOURCE = {'titre': 'Ventes de pesticides par département (BNV-D Traçabilité)', 'editeur': 'Office français de la biodiversité, Système d’information sur l’eau', 'licence': 'Licence Ouverte 2.0', 'url': 'https://www.data.gouv.fr/datasets/5d834121634f414ba39e92d2/', 'frequence': 'annuelle'}
VERSION, JOURS = 1, 30


def lire(octets, T):
    for l in csv.DictReader(io.StringIO(gzip.decompress(octets).decode('utf-8-sig')), delimiter=';'):
        try: q = float(l['quantite_substance'] or 0)
        except ValueError: continue
        a, d = l['annee'], (l['code_departement'] or '').strip().upper() or '?'; s, f, k = propre(l['substance']), propre(l['fonction']), propre(l['classification'])
        T[a, d][0] += q; T[a, d][1][s] += q; T[a, 'fr'][0] += q; T[a, 'fr'][1][s] += q; T[a, 'fr'][2][k] += q; T[a, 'fr'][3][f] += q; T[a, d][2][k] += q if d != 'fr' else 0


def collecter(cache=None):
    r = Recolte()
    if not frais(cache, VERSION, JOURS):
        R = {}
        for x in json.loads(telecharger(JEU, delai=90))['resources']:
            m = re.search(r'VENTE_DPT_SUBSTANCE_(\d{4})', x['title'] + x['url'], re.I)
            if m and 'csv' in (x['url'] + x['title']).lower(): R[m[1]] = x['url'] if m[1] not in R else R[m[1]]
        if len(R) < 8: raise ValueError(f'{len(R)} années trouvées')
        T = defaultdict(lambda: [0., defaultdict(float), defaultdict(float), defaultdict(float)])
        for a in sorted(R): lire(telecharger(R[a], delai=200), T)
        ans = sorted({a for a, _ in T}); an = ans[-1]; tri = lambda D, n: [[k, round(v)] for k, v in sorted(D.items(), key=lambda x: -x[1])[:n] if v >= 1]
        G = {s for s, _ in tri(T[an, 'fr'][1], 25)} | {'glyphosate', 's-métolachlore', 'chlortoluron', 'prosulfocarbe'}
        cache = {'version': VERSION, 'le': date.today().isoformat(), 'ans': ans, 'total': {a: round(T[a, 'fr'][0]) for a in ans}, 'classes': {a: dict(tri(T[a, 'fr'][2], 12)) for a in ans}, 'fonctions': dict(tri(T[an, 'fr'][3], 12)), 'substances': tri(T[an, 'fr'][1], 40), 'suivi': {s: {a: round(T[a, 'fr'][1].get(s, 0)) for a in ans} for s in sorted(G)},
                 'deps': {d: [[round(T[a, d][0]) if (a, d) in T else None for a in ans], tri(T[an, d][1], 5) if (an, d) in T else [], dict(tri(T[an, d][2], 6)) if (an, d) in T else {}] for d in sorted({d for _, d in T}) if d != 'fr'}}
        if cache['total'][an] < 20_000_000: raise ValueError(f"{an} : {cache['total'][an]} kg")
    r.annexes['cache'] = cache; a = cache['ans'][-1]; r.notes.append(f"{cache['ans'][0]} à {a}, {cache['total'][a] / 1e6:.1f} millions de kg en {a}, {len(cache['deps'])} départements"); return r
