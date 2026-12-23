"""Conseil constitutionnel : parrainages des présidentielles 2017 et 2022."""
from collections import Counter
from commun import Recolte, iso, lire_csv, norm, propre, telecharger

D = 'https://static.data.gouv.fr/resources/'
FICHIERS = {2022: (D + 'parrainages-des-candidats-a-lelection-presidentielle-francaise-de-2022/20220307-183308/parrainagestotal.csv', 'Candidat', 'https://www.data.gouv.fr/datasets/61f109d1fdf76c4be0604d0c'),
            2017: (D + 'parrainages/20170320-103202/parrainagestotal.csv', 'Candidat-e parrainé-e', 'https://www.data.gouv.fr/datasets/58b9774c88ee3824533614cb')}
SOURCE = {'titre': 'Parrainages des candidats à l’élection présidentielle, 2017 et 2022', 'editeur': 'Conseil constitutionnel', 'licence': 'Domaine public', 'url': FICHIERS[2022][2], 'frequence': 'figée'}


def collecter(fichiers=None):
    r = Recolte()
    r.annexes['parrainages'], r.annexes['totaux'] = [], {}
    for an, (url, col, page) in FICHIERS.items():
        L = lire_csv(fichiers[an] if fichiers else telecharger(url), ';', ['Nom', 'Prénom', 'Mandat', 'Département', col])
        r.annexes['totaux'][str(an)] = Counter(propre(x[col]) for x in L).most_common()
        for x in L:
            m = norm(x['Mandat'])
            chambre = 'an' if m.startswith('depute') and 'europ' not in m else 'senat' if m.startswith('senat') else 'pe' if 'europ' in m or 'parlement' in m else None
            if chambre:  # les autres élus ne sont comptés que globalement
                r.annexes['parrainages'].append([an, chambre, propre(x['Nom']), propre(x['Prénom']), propre(x['Département']), propre(x[col]), iso(x.get('Date de publication')), page])
    return r
