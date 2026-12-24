"""Grands chiffres de la France publiés par l'Insee : dette publique, chômage, croissance."""
import re
from datetime import date

from commun import Recolte, frais, telecharger

SOURCE = {'titre': 'Banque de données macroéconomiques', 'editeur': 'Insee', 'licence': 'Licence Ouverte 2.0', 'url': 'https://www.insee.fr/fr/statistiques', 'frequence': 'chaque trimestre'}
VERSION, JOURS = 1, 5
SERIES = {'010777608': 'dette', '010777616': 'dette_md', '001688527': 'chomage', '011779995': 'croissance'}


def lire(b):
    """{clé: [titre officiel, [[période, valeur], …]]}, dans l'ordre du temps. Une valeur non publiée est écartée."""
    X = {}
    for a, corps in re.findall(r'<Series ([^>]+)>(.*?)</Series>', b, re.S):
        i, t = re.search(r'IDBANK="([^"]+)"', a)[1], re.search(r'TITLE_FR="([^"]*)"', a)[1]
        if i in SERIES: X[SERIES[i]] = [t, sorted([p, float(v)] for p, v in re.findall(r'TIME_PERIOD="([^"]+)" OBS_VALUE="([^"]+)"', corps) if v != 'NaN')]
    return X


def collecter(cache=None):
    r = Recolte()
    if not frais(cache, VERSION, JOURS):
        X = lire(telecharger('https://bdm.insee.fr/series/sdmx/data/SERIES_BDM/' + '+'.join(SERIES) + '?startPeriod=1950', delai=90).decode())
        if len(X) < len(SERIES) or any(len(x[1]) < 40 for x in X.values()): raise ValueError(f'séries lues : {[(k, len(x[1])) for k, x in X.items()]}')
        cache = {'version': VERSION, 'le': date.today().isoformat(), 'X': X}
    r.annexes['cache'] = cache; r.notes.append(' ; '.join(f'{k} jusqu’à {x[1][-1][0]}' for k, x in cache['X'].items())); return r
