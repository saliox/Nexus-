"""Rapports de la Cour des comptes et des chambres régionales : titre, auteur, date, thème et adresse. Les plus récents d'abord, puis un peu plus d'archives à chaque passage."""
import html, re
from concurrent.futures import ThreadPoolExecutor
from datetime import date

from commun import Recolte, propre, telecharger, texte

U = 'https://www.ccomptes.fr'
SOURCE = {'titre': 'Publications de la Cour et des chambres régionales des comptes', 'editeur': 'Cour des comptes', 'licence': 'Réutilisation libre avec mention de la source', 'url': U + '/fr/publications', 'frequence': 'plusieurs fois par semaine'}
VERSION, PREMIER, SUIVANT, MAXI = 1, 300, 60, 9000
net = lambda s: propre(html.unescape(re.sub(r'<[^>]+>', ' ', s)))


def lire(t):
    """[[date, auteur, titre, adresse, thème], …] d'une page de résultats."""
    L = []
    for x in re.findall(r'(?s)<li class="search-result">(.*?)(?=<li class="search-result">|<nav|$)', t):
        a, h, d = re.search(r'href="(/fr/publications/[^"?#]+)"', x), re.search(r'(?s)<h2 class="title">(.*?)</h2>', x), re.search(r'datetime="(\d{4}-\d\d-\d\d)', x)
        if not (a and h and d): continue
        s = re.search(r'(?s)<div class="result-date">.*?<span class="title-hover[^>]*>(.*?)</span>', x); th = re.search(r'(?s)thematic%3A\d+">(.*?)</a>', x)
        L.append([d[1], net(s[1]).title().replace('Crc ', 'Chambre régionale ').replace('Crtc ', 'Chambre territoriale ').replace(' Des ', ' des ') if s else 'Cour des comptes', net(h[1])[:220], a[1], net(th[1]) if th else ''])
    return L


def collecter(cache=None):
    r = Recolte(); C = cache if cache and cache.get('version') == VERSION else {'version': VERSION, 'L': {}, 'fond': 0}
    page = lambda n: lire(texte(telecharger(f'{U}/fr/publications?page={n}', essais=2, delai=60))); L, n = C['L'], 0
    while n < 40:  # nouveautés : on s'arrête à la première page déjà connue
        X = page(n); neuf = [x for x in X if x[3] not in L]
        if not X and n == 0: raise ValueError('page des publications illisible')
        L.update({x[3]: x for x in X}); n += 1
        if not neuf or not C['fond']: break
    if len(L) < MAXI:
        def sure(k):
            try: return page(k)
            except Exception: return []  # une page manquée sera relue plus tard : les archives ne bloquent pas les nouveautés
        debut = max(C['fond'], n); P = range(debut, debut + (SUIVANT if C['fond'] else PREMIER))
        with ThreadPoolExecutor(4) as T: X = list(T.map(sure, P))
        for x in X: L.update({y[3]: y for y in x})
        C['fond'] = debut + next((i for i, x in enumerate(X) if not x), len(X))
    C['le'] = date.today().isoformat(); r.annexes['cache'] = C; D = sorted(x[0] for x in L.values()); r.notes.append(f'{len(L)} publications, du {D[0]} au {D[-1]}'); return r
