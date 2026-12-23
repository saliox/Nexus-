"""Membres des gouvernements de la Ve République depuis 1959."""
from commun import Recolte, iso, lire_csv, propre, telecharger

D = 'https://static.data.gouv.fr/resources/historique-des-gouvernements-de-la-veme-republique/20250313-105416/'
SOURCE = {'titre': 'Historique des gouvernements de la Ve République', 'editeur': 'Jeu de données publié sur data.gouv.fr', 'licence': 'Licence Ouverte 2.0',
          'url': 'https://www.data.gouv.fr/datasets/67d2b9587c6fbd1ee4372b27', 'frequence': 'figée au 13 mars 2025, complétée par l’Assemblée nationale'}


def collecter(membres=None, presidents=None):
    r = Recolte()
    L = lire_csv(membres or telecharger(D + 'liste-membres-gouvernements-5eme-republique.csv'), ';', ['id', 'gouvernement', 'prenom', 'nom', 'fonction', 'date_debut_fonction', 'date_fin_fonction'])
    P = lire_csv(presidents or telecharger(D + 'liste-presidents-5eme-republique.csv'), ';', ['prenom', 'nom', 'date_debut_mandat', 'date_fin_mandat'])
    bornes = {}
    for x in L:
        b = bornes.setdefault(x['id'], [x['gouvernement'], []])
        b[1].append(iso(x['date_debut_fonction']))
    compte = {}
    for i, (nom, d) in sorted(bornes.items(), key=lambda b: min(filter(None, b[1][1]), default='')):
        compte[nom] = compte.get(nom, 0) + 1
        deb = min(filter(None, d), default=None)
        r.fiche(f'gouv-{i}', 'institution', f"Gouvernement {propre(nom)}" + (f' ({compte[nom]})' if compte[nom] > 1 else ''), s=f"Gouvernement formé en {deb[:4]}" if deb else 'Gouvernement', debut=deb)
    r.annexes['fonctions'] = [[propre(x['prenom']), propre(x['nom']), propre(x['fonction']), f"gouv-{x['id']}", iso(x['date_debut_fonction']), iso(x['date_fin_fonction'])] for x in L]
    r.annexes['presidents'] = [[propre(x['prenom']), propre(x['nom']), iso(x['date_debut_mandat']), iso(x['date_fin_mandat'])] for x in P]
    return r
