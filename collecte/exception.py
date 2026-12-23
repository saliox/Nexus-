"""Pouvoirs qui passent sans vote ordinaire : ordonnances, états d'urgence, dissolutions d'associations. Relevé quotidien du site citoyen Veille démocratique, chaque ligne renvoyant à Légifrance."""
from commun import Recolte, lire_csv, propre, telecharger

B = 'https://veille-democratique.fr/api/export/'
SOURCE = {'titre': 'Ordonnances, régimes d’exception et dissolutions', 'editeur': 'Veille démocratique, d’après le Journal officiel', 'licence': 'Licence Ouverte 2.0', 'url': 'https://www.data.gouv.fr/datasets/6b1b15d4283e6e54dc74e95e', 'frequence': 'quotidienne'}
sur = lambda u: u if (u or '').startswith(('https://www.legifrance.gouv.fr/', 'https://www.conseil-etat.fr/')) else None


def collecter():
    r = Recolte(); lire = lambda n, c: lire_csv(telecharger(f'{B}{n}.csv'), ';', c)
    O = [[l['numero'], l['date'], propre(l['titre']), sur(l['url']), l['ratifiee_dans_le_delai'] == 'True', l['date_ratification'] or None, propre(l['loi_ratification']) or None] for l in lire('ordonnances', ['numero', 'date', 'titre', 'url', 'ratifiee_dans_le_delai', 'date_ratification', 'loi_ratification'])]
    D = [[l['date'], propre(l['groupement']), propre(l['nature']), propre(l['titre']), sur(l['url']), propre(l['recours']) or None] for l in lire('dissolutions', ['date', 'groupement', 'nature', 'titre', 'url', 'recours'])]
    E = [[l['regime'], l['episode_debut'], l['episode_fin'] or None, propre(l['acte']), l['date'], propre(l['territoire']), sur(l['url'])] for l in lire('regimes-exception', ['regime', 'episode_debut', 'episode_fin', 'acte', 'date', 'territoire', 'url'])]
    if len(O) < 900 or len(D) < 60 or len(E) < 20: raise ValueError(f'Volume anormal : {len(O)}, {len(D)}, {len(E)}')
    r.annexes['exception'] = {'ordonnances': sorted(O, key=lambda x: (x[1], x[0]), reverse=True), 'dissolutions': sorted(D, reverse=True, key=lambda x: x[0]), 'regimes': sorted(E, key=lambda x: (x[1], x[4]), reverse=True)}
    r.notes.append(f'{len(O)} ordonnances, {len(D)} dissolutions, {len(E)} actes de régimes d’exception')
    return r
