"""Aides publiques à la presse, titre par titre et année par année. Tableaux du ministère de la Culture."""
import json
from collections import defaultdict

from commun import Recolte, propre, telecharger, texte

JEU = 'https://www.data.gouv.fr/api/1/datasets/5c5e558f06e3e7266c232bba/'
SOURCE = {'titre': 'Aides à la presse, titres aidés', 'editeur': 'Ministère de la Culture', 'licence': 'Licence Ouverte 2.0', 'url': 'https://www.data.gouv.fr/datasets/5c5e558f06e3e7266c232bba', 'frequence': 'annuelle'}
TOTAL, POSTES = 'total_des_aides_individuelles_1_2_3_4_5_6_en_eur', {'dont_aides_au_pluralisme_aides_directes_en_eur': 'pluralisme', 'dont_aide_a_l_exemplaire_porte_aide_au_portage_avant_2023_aides_directes_en_eur': 'portage', 'dont_aide_a_l_exemplaire_poste_aides_directes_en_eur': 'envoi postal', 'dont_fsdp_aides_directes_en_eur': 'modernisation', 'dont_fseip_aides_directes_en_eur': 'émergence', 'aide_filiere_aide_a_la_distribution_2_en_eur': 'distribution', 'aide_exceptionnelle_papier_3_en_eur': 'prix du papier'}


def collecter():
    r = Recolte(); u = next(x['url'] for x in json.loads(texte(telecharger(JEU)))['resources'] if x['format'] == 'json')
    d = json.loads(texte(telecharger(u))); L = [x.get('fields', x) for x in (d if isinstance(d, list) else d['results'])]
    if len(L) < 3000 or not any(TOTAL in x for x in L): raise ValueError(f'Structure changée : {len(L)} lignes')
    T = defaultdict(list)
    for x in L:
        v = lambda k: round(float(x.get(k) or 0))
        if not v(TOTAL) or not propre(x.get('beneficiaires')): continue
        T[propre(x['beneficiaires'])].append([str(x['annee']), v(TOTAL), [[n, v(k)] for k, n in POSTES.items() if v(k)], round(float(x.get('aide_par_exemplaire_en_eur') or 0), 3) or None, propre(x.get('groupes_ou_societes_de_presse_d_appartenance')) or None])
    r.annexes['aides'] = {n: sorted(l, reverse=True, key=lambda y: y[0]) for n, l in sorted(T.items())}
    r.notes.append(f"{len(T)} titres ou services aidés, de {min(l[0] for x in T.values() for l in x)} à {max(l[0] for x in T.values() for l in x)}")
    return r
