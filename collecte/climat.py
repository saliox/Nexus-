"""Émissions de gaz à effet de serre déclarées par les entreprises et les organismes publics : bilans déposés à l'Ademe. Les coordonnées du responsable ne sont jamais lues."""
import json, urllib.parse
from datetime import date

from commun import Recolte, frais, propre, telecharger

J = 'https://data.ademe.fr/data-fair/api/v1/datasets/9nd9avrbto3l14md-wkode4o'
SOURCE = {'titre': 'Bilans des émissions de gaz à effet de serre', 'editeur': 'Ademe', 'licence': 'Licence Ouverte 2.0', 'url': 'https://data.ademe.fr/datasets/bilan-ges', 'frequence': 'chaque semaine'}
VERSION, JOURS, MINI = 1, 7, 9000
P1, P2, P3 = [f'emissions_publication_p1{i}' for i in range(1, 6)], [f'emissions_publication_p2{i}' for i in (1, 2)], [f'emissions_publication_p{i}' for i in ('31', '32', '33', '34', '35', '41', '42', '43', '44', '45', '51', '52', '53', '54', '61')]
CHAMPS = ['siren_principal', 'raison_sociale', 'type_de_structure', 'libelle', 'annee_de_reporting', 'date_de_publication', 'mode_de_consolidation', 'structure_obligee', 'methode_beges_v4v5'] + P1 + P2 + P3


def somme(l, C):
    V = [l[c] for c in C if isinstance(l.get(c), (int, float))]; return round(sum(V)) if V else None


def ranger(L):
    """{siren: [nom, type, activité, [[année, directes, énergie, autres indirectes, publié le], …]]}. Un seul bilan par année : le dernier publié. Une année sans aucun chiffre est écartée."""
    A = {}
    for l in L:
        s, an = str(l.get('siren_principal') or '').zfill(9), l.get('annee_de_reporting')
        if len(s) != 9 or not s.isdigit() or s == '0' * 9 or not an: continue
        v = [somme(l, C) for C in (P1, P2, P3)]
        if v[0] is None and v[1] is None: continue
        x = A.setdefault(s, [propre(l.get('raison_sociale') or ''), l.get('type_de_structure') or '', propre(l.get('libelle') or ''), {}]); d = (l.get('date_de_publication') or '')[:10]; an = int(str(an)[:4])
        if an not in x[3] or d > x[3][an][4]: x[3][an] = [an, *v, d]
    return {s: x[:3] + [sorted(x[3].values(), reverse=True)[:6]] for s, x in A.items()}


def collecter(cache=None):
    r = Recolte()
    if not frais(cache, VERSION, JOURS):
        L, u = [], f'{J}/lines?' + urllib.parse.urlencode({'size': 2000, 'select': ','.join(CHAMPS)})
        while u:
            x = json.loads(telecharger(u, delai=90)); L += x['results']; u = x.get('next') if x['results'] else None
        A = ranger(L)
        if len(L) < MINI: raise ValueError(f'{len(L)} bilans lus')
        cache = {'version': VERSION, 'le': date.today().isoformat(), 'n': len(L), 'A': A}
    r.annexes['cache'] = cache; r.notes.append(f"{cache['n']} bilans déposés, {len(cache['A'])} organisations"); return r
