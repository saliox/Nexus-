"""Condamnations de responsables politiques recensées par Casier Politique : des totaux seulement.
Le fichier de la source est nominatif. Aucun nom n'est gardé, ni dans le cache, ni dans les notes, ni dans les fichiers publiés."""
import json
from collections import Counter, defaultdict
from datetime import date

from commun import Recolte, frais, norm, telecharger

URL = 'https://casier-politique.fr/data/affaires.json'
SOURCE = {'titre': 'condamnations tirées de Wikipédia', 'editeur': 'Casier Politique (Raphaël Jolivet)', 'licence': 'CC BY-NC-SA 4.0', 'url': 'https://casier-politique.fr', 'frequence': 'une fois par semaine'}
VERSION, JOURS, DEPUIS, MINIMUM, GENS = 1, 7, 2000, 5, 4
# un parti rebaptisé garde le nom d'aujourd'hui, comme dans la source ; le parti communiste y est classé sous le nom d'un petit parti maoïste
NOMS = {'Les Écologistes – Europe Écologie Les Verts': 'Les Écologistes', 'Parti communiste de France (marxiste-léniniste-maoïste)': 'Parti communiste français', 'Union pour la démocratie française': 'UDF', 'Mouvement démocrate': 'MoDem',
        'Union des démocrates et indépendants': 'UDI'}
PENAL = ('Délit', 'Crime')


def compter(P):
    """Totaux depuis 2000. Un parti avec moins de cinq condamnations ou de quatre personnes va dans « autres » : on pourrait y reconnaître quelqu'un."""
    C = [(i, c) for i, p in enumerate(P) for c in p.get('condamnations') or [] if (c.get('annee') or 0) >= DEPUIS]
    N, G, A, T, J = Counter(), defaultdict(set), Counter(), Counter(), Counter()
    for i, c in C:
        k = c.get('parti') or ''; N[k] += 1; G[k].add(i); A[str(c['annee'])] += 1; T.update(set(c.get('categories') or [])); J['penal' if c.get('juridiction') in PENAL else 'autre'] += 1
    grands = [k for k, n in N.items() if k and n >= MINIMUM and len(G[k]) >= GENS]
    return {'total': len(C), 'personnes': len({i for i, _ in C}), 'partis': sorted(([NOMS.get(k, k), N[k], len(G[k])] for k in grands), key=lambda x: norm(x[0])), 'autres': [len(N) - len(grands), len(C) - sum(N[k] for k in grands)],
            'ans': {str(a): A[str(a)] for a in range(DEPUIS, max(map(int, A), default=DEPUIS) + 1)}, 'types': sorted(([k, n] for k, n in T.items() if n >= MINIMUM), key=lambda x: (-x[1], x[0])), 'penal': J['penal'], 'autre': J['autre']}


def collecter(cache=None):
    r = Recolte()
    if not frais(cache, VERSION, JOURS):
        d = json.loads(telecharger(URL)); X = compter(d.get('personnalites') or [])
        if X['total'] < 300 or len(X['partis']) < 6: raise ValueError(f"{X['total']} condamnations, {len(X['partis'])} partis")
        cache = {'version': VERSION, 'le': date.today().isoformat(), 'X': {**X, 'maj': str(d.get('mise_a_jour') or '')[:10]}}
    r.annexes['cache'] = cache; r.notes.append(f"{cache['X']['total']} condamnations comptées, {len(cache['X']['partis'])} partis, aucun nom gardé"); return r
