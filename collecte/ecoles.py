"""Écoles, collèges et lycées : élèves, classes, résultats aux examens et indice de position sociale."""
import json, urllib.parse
from collections import defaultdict
from datetime import date

from commun import Recolte, frais, propre, telecharger

B = 'https://data.education.gouv.fr/api/explore/v2.1/catalog/datasets/'
SOURCE = {'titre': 'Effectifs des écoles, résultats des collèges et des lycées, indices de position sociale', 'editeur': 'Ministère de l’Éducation nationale', 'licence': 'Licence Ouverte 2.0', 'url': 'https://data.education.gouv.fr/', 'frequence': 'annuelle'}
VERSION, JOURS = 2, 30
Q = urllib.parse.quote


def lire(jeu, choix, champ=None, recul=0):
    """Dernière année publiée (ou `recul` ans plus tôt) du jeu, champs choisis seulement."""
    an = None; u = f'{B}{jeu}/exports/json?select={Q(choix)}'
    if champ:
        A = sorted({str(x[champ]) for x in json.loads(telecharger(f'{B}{jeu}/records?select={champ}&group_by={champ}&limit=60'))['results']}); an = A[-1 - recul]
        u += '&where=' + Q(f"{champ}='{an}'" if len(an) == 9 else f"{champ}>=date'{an[:4]}-01-01' and {champ}<date'{int(an[:4]) + 1}-01-01'")
    try: b = telecharger(u, delai=240)
    except Exception as e: raise RuntimeError(f'{jeu} : {e}, {getattr(e, "read", lambda: b"")()[:300]}, {u}') from e
    return json.loads(b), (an or '')[:9 if an and '-' in an[:5] and len(an) == 9 else 4]


def n(v):
    try: return round(float(v), 1)
    except (TypeError, ValueError): return None


def assembler(noms, E, E0, IE, C, IC, L, P, IL):
    """{commune: [[type, nom, privé, éducation prioritaire, élèves, élèves cinq ans plus tôt, classes, IPS, [réussite, écart attendu], [réussite pro, écart attendu]]]}"""
    X = defaultdict(list); avant = {x['numero_ecole']: x['nombre_total_eleves'] for x in E0}
    nom = lambda u, d: propre((noms.get(u) or [d])[0]); lieu = lambda u, d=None: d or (noms.get(u) or [None, None])[1]
    for x in E:
        u = x['numero_ecole']
        if not (c := lieu(u)): continue  # le champ « code_commune_insee » de ce jeu contient en réalité un code postal : seul l'annuaire donne la commune
        d = ' '.join(y for y in (x['denomination_principale'], x['patronyme'] if x['patronyme'] != '-' else '') if y).capitalize()
        X[c].append([0, nom(u, d), int('PRIV' in x['secteur'].upper()), int(str(x['rep']) == '1') + 2 * int(str(x['rep_plus']) == '1'), int(x['nombre_total_eleves'] or 0), int(avant[u]) if avant.get(u) else None, int(x['nombre_total_classes'] or 0), IE.get(u), None, None])
    for x in C:
        if (c := lieu(x['uai'])): X[c].append([1, nom(x['uai'], x['nom_de_l_etablissement']), int(x['secteur'] == 'PR'), 0, None, None, None, IC.get(x['uai']), [n(x['taux_de_reussite_g']), n(x['va_du_taux_de_reussite_g'])], None])
    G, R = {x['uai']: x for x in L}, {x['uai']: x for x in P}
    for u in sorted({*G, *R}):
        x = G.get(u) or R[u]; t = lambda y: [n(y['taux_reu_total']), n(y['va_reu_total'])] if y and n(y['taux_reu_total']) is not None else None
        if (c := lieu(u) or x['code_commune']): X[c].append([2, nom(u, x['libelle_uai']), int('priv' in x['secteur']), 0, None, None, None, IL.get(u), t(G.get(u)), t(R.get(u))])
    return {c: sorted(V, key=lambda v: (v[0], v[1])) for c, V in X.items()}


def collecter(cache=None):
    r = Recolte()
    if not frais(cache, VERSION, JOURS):
        champs = 'numero_ecole,denomination_principale,patronyme,secteur,rep,rep_plus,nombre_total_classes,nombre_total_eleves'
        E, aE = lire('fr-en-ecoles-effectifs-nb_classes', champs, 'rentree_scolaire'); E0, a0 = lire('fr-en-ecoles-effectifs-nb_classes', 'numero_ecole,nombre_total_eleves', 'rentree_scolaire', 5)
        ips = lambda jeu, *k: (lambda T: ({x['uai']: next((n(x[i]) for i in k if n(x.get(i)) is not None), None) for x in T[0]}, T[1]))(lire(jeu, ','.join(('uai',) + k), 'rentree_scolaire'))
        IE, iE = ips('fr-en-ips-ecoles-ap2022', 'ips'); IC, iC = ips('fr-en-ips-colleges-ap2023', 'ips'); IL, iL = ips('fr-en-ips-lycees-ap2023', 'ips_voie_gt', 'ips_voie_pro')
        C, aC = lire('fr-en-indicateurs-valeur-ajoutee-colleges', 'uai,nom_de_l_etablissement,secteur,taux_de_reussite_g,va_du_taux_de_reussite_g', 'session')
        lyc = 'uai,libelle_uai,secteur,code_commune,taux_reu_total,va_reu_total'; L, aL = lire('fr-en-indicateurs-de-resultat-des-lycees-gt_v2', lyc, 'annee'); P, _ = lire('fr-en-indicateurs-de-resultat-des-lycees-pro_v2', lyc, 'annee')
        noms = {x['identifiant_de_l_etablissement']: [x['nom_etablissement'], x['code_commune']] for x in lire('fr-en-annuaire-education', 'identifiant_de_l_etablissement,nom_etablissement,code_commune')[0]}
        X = assembler(noms, E, E0, IE, C, IC, L, P, IL); T = [sum(v[0] == k for V in X.values() for v in V) for k in (0, 1, 2)]
        if T[0] < 40000 or T[1] < 6000 or T[2] < 2000: raise ValueError(f'Volume anormal : {T}')
        if (perdues := len(E) - T[0]) > 3000: raise ValueError(f'{perdues} écoles sans commune connue')
        moy = lambda D: round(sum(v for v in D.values() if v) / max(1, sum(bool(v) for v in D.values())), 1)
        cache = {'version': VERSION, 'le': date.today().isoformat(), 'ans': [aE, a0, iE, aC, aL], 'ips': [moy(IE), moy(IC), moy(IL)], 'n': T, 'X': X}
    r.annexes['cache'] = cache; r.notes.append(f"Écoles, collèges, lycées : {cache['n']}, années {cache['ans']}, {len(E)} écoles lues, écoles de Paris {sum(v[0] == 0 for c, V in cache['X'].items() if c.startswith('75') for v in V)}")
    return r
