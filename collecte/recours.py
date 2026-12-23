"""Suites des décisions de l'Autorité de la concurrence : appels, cassations, annulations. Lues sur la page officielle de chaque décision."""
import re, time
from datetime import date
from html import unescape

from commun import Recolte, iso, propre, telecharger, texte

B = 'https://www.autoritedelaconcurrence.fr'
SOURCE = {'titre': 'Recours et pourvois contre les décisions', 'editeur': 'Autorité de la concurrence', 'licence': 'Document public', 'url': B + '/fr/liste-des-decisions-et-avis', 'frequence': 'quotidienne, par roulement'}
net = lambda h: propre(unescape(re.sub('<[^>]+>', ' ', h)))
MOIS = 'janvier|février|mars|avril|mai|juin|juillet|août|septembre|octobre|novembre|décembre'


def suites(html):
    """[[date, texte, adresse], …], ou 'definitive' si la page dit qu'aucun recours n'a été formé."""
    i = html.find('Recours et Pourvois'); i = i if i >= 0 else html.find('Recours et pourvois')
    if i < 0: return []
    z = html[i:i + 12000]; z = re.split(r'Pour aller plus loin|Ressource\(s\)', z)[0]
    out = [[(lambda m: iso(m[0]) if m else None)(re.search(rf'\d{{1,2}}(?:er)? (?:{MOIS}) \d{{4}}', t)), t, u if u.startswith('http') else B + u] for u, t in ((unescape(u).replace(' ', '%20'), net(t)) for u, t in re.findall(r'(?s)<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>', z)) if re.search(r'arr[êe]t|ordonnance|cour|cassation|pourvoi|recours', t, re.I)]
    if not out and re.search(r'aucun recours', net(z), re.I): return 'definitive'
    return sorted(out, key=lambda x: x[0] or '')


def collecter(cache, recoltes):
    r, cache = Recolte(), dict(cache or {}); D = [(id, f['liens'][0][1]) for id, f in (recoltes.get('concurrence') or {'fiches': {}})['fiches'].items() if f['t'] == 'decision' and f.get('liens')]; n = 0
    for id, u in sorted(D, key=lambda x: (cache.get(x[0]) or [''])[0]):  # les plus anciennement lues d'abord
        if n >= (220 if len(cache) < 100 else 25): break
        n += 1; time.sleep(.3)
        try: cache[id] = [date.today().isoformat(), suites(texte(telecharger(u, essais=2, delai=60)))]
        except Exception as e: print('recours illisible :', id, type(e).__name__)
    if len(cache) < 50: raise ValueError(f'Volume anormal : {len(cache)}')
    r.annexes['cache'] = cache; L = [v[1] for v in cache.values()]
    r.notes.append(f"{len(L)} décisions suivies : {sum(1 for x in L if x == 'definitive')} sans recours, {sum(1 for x in L if isinstance(x, list) and x)} avec au moins une décision de justice.")
    return r
