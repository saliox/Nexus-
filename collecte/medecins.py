"""Accès aux soins : médecins généralistes par commune (accessibilité potentielle localisée), maternités depuis 2013, lits d'hôpital et médecins en activité. Chiffres de la Drees."""
import json
from collections import defaultdict
from datetime import date

from commun import Recolte, frais, propre, telecharger
from tableur import Classeur

B = 'https://data.drees.solidarites-sante.gouv.fr/api/explore/v2.1/catalog/datasets/'
SOURCE = {'titre': 'Accès aux médecins, maternités et lits d’hôpital', 'editeur': 'Drees, ministère de la Santé', 'licence': 'Licence Ouverte 2.0', 'url': 'https://data.drees.solidarites-sante.gouv.fr/', 'frequence': 'annuelle'}
VERSION, JOURS, MINI = 1, 45, 34000
APL, MAT, LITS, MED = '530_l-accessibilite-potentielle-localisee-apl', 'fichier_maternites_112021', 'graphique-1-evolution-du-nombre-de-lits-et-de-places-au-31-decembre-depuis-fin-2013', 'dd_effectifs_medecins_en_activite_2012-a-2026'
SEUIL = 2.5  # consultations par an et par habitant : en dessous, la Drees parle de commune sous-dense


def lire(j): return json.loads(telecharger(B + j, delai=120))
def nombre(v):
    try: return round(float(v), 2)
    except ValueError: return None


def apl(octets):
    """({année: {commune: [consultations possibles, même calcul sans les médecins de plus de 65 ans]}}, {année: moyenne pondérée})"""
    w, A, M = Classeur(octets), {}, {}
    for n in w.noms():
        if not n.startswith('APL 20'): continue
        an, X, s, p = n[4:8], {}, 0., 0.
        for l in w.lignes(n):
            if len(l) < 7 or len(l[0]) != 5 or (v := nombre(l[2])) is None: continue
            X[l[0]] = [v, nombre(l[3])]; k = nombre(l[6]) or 0; s += v * k; p += k
        if len(X) < MINI: raise ValueError(f'{n} : {len(X)} communes')
        A[an], M[an] = X, round(s / p, 2)
    return A, M


def maternites(L):
    """[[nom, commune, code, type, première année, dernière année, accouchements la dernière année]…]. Un même établissement garde son numéro officiel."""
    E = defaultdict(dict)
    for x in L: E[x['fi_et']][x['annee']] = x
    out = []
    for f, A in E.items():
        a, z = min(A), max(A); x = A[z]; out.append([propre(x['nom_mat']), propre(x['nomcom']), x['com'], int(x['type']) if str(x.get('type') or '').isdigit() else None, int(a), int(z), int(x['acctot'] or 0)])
    return sorted(out, key=lambda x: (-x[5], x[1]))


def collecter(cache=None):
    r = Recolte()
    if not frais(cache, VERSION, JOURS):
        P = lire(APL + '/attachments')['attachments']; u = next(x['href'] for x in P if 'medecins_generalistes' in x['href']); A, M = apl(telecharger(u, delai=240)); ans = sorted(A)[-2:]
        T = json.loads(telecharger(B + MAT + '/exports/json?select=annee,nom_mat,type,fi_et,com,nomcom,acctot', delai=180)); N = defaultdict(lambda: [0, 0])
        for x in T: N[x['annee']][0] += 1; N[x['annee']][1] += int(x['acctot'] or 0)
        if len(N) < 8: raise ValueError(f'maternités : {len(N)} années')
        L = lire(LITS + '/records?limit=60&order_by=annee')['results']; D = lire(MED + '/records?limit=60&order_by=annees')['results']
        C = {c: [*(A[a].get(c) or [None, None] for a in ans)] for c in A[ans[-1]]}
        cache = {'version': VERSION, 'le': date.today().isoformat(), 'ans': ans, 'moy': [M[a] for a in ans], 'C': C, 'maternites': maternites(T), 'parAn': {a: v for a, v in sorted(N.items())},
                 'lits': [[x['annee'], x['nombre_de_lits_d_hospitalisation_complete_echelle_de_gauche'], x['nombre_de_places_d_hospitalisation_partielle_echelle_de_droite']] for x in L], 'medecins': [[x['annees'], x['medecine_generale'], x['autres_specialites']] for x in D]}
    r.annexes['cache'] = cache; r.notes.append(f"Médecins : {len(cache['C'])} communes en {cache['ans'][-1]}, moyenne {cache['moy'][-1]} ; {len(cache['maternites'])} maternités"); return r
