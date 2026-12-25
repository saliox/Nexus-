"""Membres du Conseil constitutionnel depuis 1959, et l'autorité qui les a nommés."""
import re
from html import unescape

from commun import Recolte, iso, propre, telecharger, texte

URL = 'https://www.conseil-constitutionnel.fr/les-membres-depuis-1959'
SOURCE = {'titre': 'Les membres depuis 1959', 'editeur': 'Conseil constitutionnel', 'licence': 'Document public', 'url': URL, 'frequence': 'à chaque nomination'}
clair = lambda s: propre(unescape(re.sub('<[^>]+>', ' ', s)))


def lire(t):
    """[[nom, début, fin, nommé le, par qui, précisions, adresse]…]"""
    out = []
    for a in re.findall(r'(?s)<article data-date-prise-fonction.*?</article>\s*(?=<article data-date|</div>|$)', t):
        n = re.search(r'(?s)class="title"[^>]*data-nom="([^"]*)" data-prenom="([^"]*)"', a); h = re.search(r'href="(/membres/[^"]+)"', a)
        if not n: continue
        F = [clair(x) for x in re.findall(r'(?s)<div class="field field--name-field-texte[^>]*>(.*?)</div>', a)]; tout = ' '.join(F); D = [iso(x) for x in re.findall(r'\d{1,2}(?:\s?er)? [a-zéûô]+ \d{4}', re.sub(r'(\d) er', r'\1er', next((x for x in F if x.startswith('En fonction')), '')))]
        m = re.search(r'Nommée? le (\d{1,2}(?:\s?er)? [a-zéûô]+ \d{4}) par (?:le |la )?(Présidente?) (?:de la |du |de l.)(République|Sénat|Assemblée nationale)', tout)
        par = {'République': 'Président de la République', 'Sénat': 'Président du Sénat', 'Assemblée nationale': 'Président de l’Assemblée nationale'}[m[3]] if m else 'Membre de droit' if 'de droit' in tout else ''
        out.append([propre(unescape(n[2]) + ' ' + '-'.join(' '.join(y.capitalize() for y in x.split()) for x in unescape(n[1]).split('-'))), D[0] if D else None, D[1] if len(D) > 1 else None, iso(m[1].replace(' er', 'er')) if m else None, par, next((x for x in F if x.startswith('Président')), ''), 'https://www.conseil-constitutionnel.fr' + h[1] if h else URL])
    return out


def collecter():
    r = Recolte(); L = lire(texte(telecharger(URL, delai=90))); U = {(x[0], x[1]): x for x in L}
    if len(U) < 80: raise ValueError(f'{len(U)} membres lus')
    r.annexes['membres'] = sorted(U.values(), key=lambda x: x[1] or '', reverse=True); r.notes.append(f"{len(U)} membres depuis 1959, {sum(not x[4] for x in U.values())} sans autorité reconnue"); return r
