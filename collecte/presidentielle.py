"""Présidentielle : candidatures annoncées pour 2027 et résultats officiels de 2022."""
from commun import Recolte, iso, lire_csv, propre, telecharger, titre_nom

URL = 'https://hemicycle-france.fr/data/export/candidatures-presidentielle-2027.csv'
# Ce fichier donne les deux tours. Le premier tour y porte les chiffres définitifs, après les annulations du Conseil constitutionnel.
RESULTATS = 'https://static.data.gouv.fr/resources/resultats-du-second-tour-de-lelection-presidentielle-2022/20220425-091007/01-t2-resultats-france-entiere.csv'
SOURCE = {'titre': 'Candidatures à la présidentielle 2027', 'editeur': 'Hémicycle, bibliothèque citoyenne indépendante', 'licence': 'Réutilisation avec mention de la source',
          'url': 'https://hemicycle-france.fr/presidentielle-2027/', 'frequence': 'selon l’éditeur, puis liste officielle du Conseil constitutionnel'}
STATUTS = {'Candidature déclarée': 'declaree', 'Candidature pressentie': 'pressentie'}


def collecter(candidats=None, resultats=None):
    r = Recolte()
    L = lire_csv(candidats or telecharger(URL), ',', ['nom', 'parti', 'statut', 'source', 'mis_a_jour'])
    C = []
    for x in L:  # la famille politique et le récit de la source ne sont pas repris : seuls comptent le nom, le parti, le statut et l'annonce
        s = STATUTS.get(propre(x['statut']))
        if not s: raise ValueError(f"Statut inconnu : {x['statut']}")
        if propre(x['nom']) and x['source'].startswith('https://'): C.append([propre(x['nom']), propre(x['parti']), s, x['source'].strip(), iso(x['mis_a_jour'])])
    if not 10 < len(C) < 120: raise ValueError(f'Volume anormal : {len(C)} candidatures')
    r.annexes['candidats'] = C
    T = {}
    for x in lire_csv(resultats or telecharger(RESULTATS), ',', ['num_tour', 'cand_nom', 'cand_prenom', 'cand_nb_voix', 'cand_rapport_exprim']):
        T.setdefault(f"{propre(x['cand_prenom'])} {titre_nom(x['cand_nom'])}", {})[str(int(x['num_tour']))] = [int(x['cand_nb_voix']), float(x['cand_rapport_exprim'].replace(',', '.'))]
    if sum(1 for v in T.values() if '2' in v) != 2: raise ValueError('Le second tour doit compter deux candidats')
    r.annexes['resultats'] = {'2022': T}
    return r
