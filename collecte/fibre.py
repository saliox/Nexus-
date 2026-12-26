"""Part des logements et locaux qui peuvent avoir la fibre, commune par commune."""
import csv, io
from datetime import date

from commun import Recolte, frais, telecharger, texte

U = 'https://data.arcep.fr/fixe/maconnexioninternet/statistiques/last/commune/commune_techno.csv'
SOURCE = {'titre': 'Ma connexion internet, statistiques par commune', 'editeur': 'Arcep', 'licence': 'Licence Ouverte 2.0', 'url': 'https://maconnexioninternet.arcep.fr/', 'frequence': 'trimestrielle'}
VERSION, JOURS = 1, 12


def lire(t):
    """{commune: [locaux, locaux raccordables à la fibre]} et date du relevé."""
    C, d = {}, ''
    for l in csv.DictReader(io.StringIO(t), delimiter=';'):
        if l['type'] != 'all' or not int(l['nbr'] or 0): continue
        C[l['code_insee'].zfill(5)] = [int(l['nbr']), int(l['elig_ftth'] or 0)]; d = max(d, l['date'])
    return C, d


def collecter(cache=None):
    r = Recolte()
    if not frais(cache, VERSION, JOURS):
        C, d = lire(texte(telecharger(U, delai=120)))
        if len(C) < 30000: raise ValueError(f'{len(C)} communes')
        cache = {'version': VERSION, 'le': date.today().isoformat(), 'date': d, 'C': C}
    r.annexes['cache'] = cache; a, b = (sum(v[i] for v in cache['C'].values()) for i in (0, 1)); r.notes.append(f"{b / a:.1%} des locaux peuvent avoir la fibre au {cache['date']}"); return r
