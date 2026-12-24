"""Opérateurs de l'État (agences, universités, musées, instituts) : argent versé, dix plus hautes rémunérations, emplois et dettes. Annexes du projet de loi de finances."""
import gzip, json
from collections import defaultdict
from datetime import date

from commun import Recolte, frais, propre, telecharger

B = 'https://data.economie.gouv.fr/api/explore/v2.1/catalog/datasets/'
SOURCE = {'titre': 'Projet de loi de finances pour 2027, annexe sur les opérateurs de l’État', 'editeur': 'Ministère de l’Économie', 'licence': 'Licence Ouverte 2.0', 'url': 'https://data.economie.gouv.fr/explore/?q=plf+2027+operateurs', 'frequence': 'une fois par an'}
VERSION, JOURS = 2, 20
JEUX = {'rem': 'plf-2027-pap-operateurs-les-10-plus-hautes-remunerations', 'sub': 'plf-2027-pap-operateurs-subventions-lfi-n-1-et-plf-n', 'emp': 'plf-2027-operateurs-emplois-des-operateurs', 'det': 'plf-2027-pap-operateurs-dettes-inscrites-au-bilan'}
CP = ('cp_scsp_32', 'cp_dot_fonds_propre_72', 'cp_subv_inv_53', 'cp_transferts_t6')
nombre = lambda v: v if isinstance(v, (int, float)) else 0


def lire(jeu):
    b = telecharger(f'{B}{jeu}/exports/json', delai=60); return json.loads(gzip.decompress(b) if b[:2] == b'\x1f\x8b' else b)


def remunerations(L):
    """{catégorie: [[opérateur, 2023, 2024, 2025 en milliers d'euros, commentaire], …]}. Un zéro sans commentaire veut dire « non renseigné »."""
    R = defaultdict(list)
    for l in L:
        v = [l.get(f'montant_{a}_en_keur') or None for a in (2023, 2024, 2025)]
        if any(v): R[propre(l['categorie_operateur'])].append([propre(l['operateur_2027']), *v, propre(l.get('commentaire_2025') or '')[:200]])
    return R


def principale(L):
    """{opérateur: [mission, ministère]} : la mission qui apporte le plus d'argent. Un opérateur reçoit souvent de petites sommes de plusieurs missions."""
    T = defaultdict(lambda: defaultdict(float))
    for l in L: T[propre(l['operateur'])][l.get('mission') or '', l.get('ministere') or ''] += sum(nombre(l.get(f'plf_n_{c}')) + nombre(l.get(f'lfi_n_1_{c}')) for c in CP)
    return {k: list(max(sorted(x), key=x.get)) for k, x in T.items()}


def collecter(cache=None):
    r = Recolte()
    if not frais(cache, VERSION, JOURS):
        X = {k: lire(j) for k, j in JEUX.items()}; R = remunerations(X['rem']); S, D, M = defaultdict(lambda: [0, 0]), defaultdict(float), principale(X['sub'])
        for l in X['sub']:
            k = propre(l['operateur']); S[k][0] += sum(nombre(l.get(f'lfi_n_1_{c}')) for c in CP); S[k][1] += sum(nombre(l.get(f'plf_n_{c}')) for c in CP)
        for l in X['rem']: M.setdefault(propre(l['categorie_operateur']), [l.get('mission') or '', l.get('ministere') or ''])
        siren = {}
        for l in X['det']:
            k = propre(l['operateur_ou_categorie_d_operateurs_en_nomenclature_2027']); D[k] += nombre(l.get('db_montant_inscrit_au_bilan_au_31_12_2025'))
            if l.get('siren_si_un_seul_operateur'): siren[k] = str(l['siren_si_un_seul_operateur']).zfill(9)
        if len(S) < 150 or len(R) < 80: raise ValueError(f'{len(S)} opérateurs subventionnés, {len(R)} catégories rémunérées')
        cache = {'version': VERSION, 'le': date.today().isoformat(), 'O': {k: [M.get(k, ['', '']), [round(v) for v in S[k]] if k in S else None, R.get(k, []), round(D[k]) if k in D else None, siren.get(k)] for k in sorted(set(S) | set(R))}, 'emplois': X['emp'][:2]}
    r.annexes['cache'] = cache; r.notes.append(f"{len(cache['O'])} opérateurs ou catégories"); return r
