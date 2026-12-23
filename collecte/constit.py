"""Conseil constitutionnel : lois censurées, élections annulées, inéligibilités et déchéances. Fonds CONSTIT de la DILA, lu en entier puis par ajouts.
Seules les personnes qui ont déjà une fiche Nexus et le même siège sont nommées ; les autres candidats ne servent qu'aux totaux."""
import io, re, tarfile
from collections import Counter
from html import unescape

from commun import Recolte, propre, telecharger, texte

B = 'https://echanges.dila.gouv.fr/OPENDATA/CONSTIT/'
SOURCE = {'titre': 'Décisions du Conseil constitutionnel (fonds CONSTIT)', 'editeur': 'Direction de l’information légale et administrative', 'licence': 'Licence Ouverte 2.0', 'url': 'https://www.data.gouv.fr/datasets/constit-les-decisions-du-conseil-constitutionnel', 'frequence': 'à chaque publication'}
VERSION, NATURES = 4, {'DC', 'AN', 'SEN', 'D', 'I', 'PDR'}
champ = lambda x, c: propre(unescape((re.search(rf'<{c}>([^<]*)', x) or ['', ''])[1]))
CIV = r"(?:M\.|Mme|Mlle|Monsieur|Madame)"
# la personne visée n'est lue que dans le dispositif, « Article 1er. M. X est déclaré inéligible » : ailleurs, le texte cite aussi le gagnant, l'auteur du recours ou un adversaire
INEL = [re.compile(rf"({CIV} [^,;.()]{{4,70}}?) (?:est|sont) (?:déclarée?s? )?inéligible", re.I), re.compile(rf"pas lieu[^.]{{0,60}}?(?:déclarer|prononcer)[^.]{{0,30}}?({CIV} [^,;.()]{{4,70}}?)(?= inéligible| en application|,|;|\.| pour | à compter|$)", re.I)]
DUREE = re.compile(r"inéligible.{0,220}?(?:durée|pendant)[^.;]{0,20}?\b(un|deux|trois|quatre|cinq|six|dix|dix-huit|\d+) (ans?|mois)\b", re.I)


def dispositif(corps):
    """La partie qui décide, après le dernier « décide »."""
    k = [m.end() for m in re.finditer(r"D ?[ÉE] ?C ?I ?D ?E ?:|\bd[ée]cide ?:?(?= ?(?:Article|Art\.|:))", corps, re.I)]
    return corps[k[-1]:] if k else corps[max(0, corps.rfind('Article premier')):] if 'Article premier' in corps else corps[-1500:]


def lire(x):
    """Une décision : [numéro, nature, date, titre, solution, adresse, personne visée, durée d'inéligibilité]"""
    nat = champ(x, 'NATURE')
    if nat not in NATURES: return None
    so, t, url = champ(x, 'SOLUTION'), champ(x, 'TITRE'), champ(x, 'URL_CC').replace('http://', 'https://')
    qui = duree = None
    if nat in ('AN', 'SEN') and re.search('in[ée]ligibilit', so, re.I):
        d = dispositif(propre(unescape(re.sub(r'<[^>]+>', ' ', x[x.find('<CONTENU'):]))))
        L = [propre(re.sub(rf'^{CIV} ', '', m[1])) for m in INEL[bool(re.match('non', so, re.I))].finditer(d)]
        if len(set(L)) == 1: qui = L[0]
        if qui and not re.match('non', so, re.I) and (m := DUREE.search(d)): duree = f'{m[1].lower()} {m[2].lower()}'
    elif nat == 'D' and re.match('d[ée]ch[ée]ance', so, re.I) and (m := re.search(rf'd[ée]ch[ée]ance (?:de plein droit )?(?:de|d[’\']) ?{CIV} (.{{4,60}}?)(?=,| de | en | du mandat|$)', t, re.I)): qui = propre(m[1])
    return [champ(x, 'NUMERO'), nat, champ(x, 'DATE_DEC'), t, so, url, qui, duree]


def archive(b, D):
    n = 0
    with tarfile.open(fileobj=io.BytesIO(b)) as t:
        for m in t:
            if m.isfile() and m.name.endswith('.xml') and m.size < 5_000_000 and (d := lire(t.extractfile(m).read().decode('utf-8', 'replace'))): D[d[1] + d[0]] = d; n += 1
    return n


def collecter(cache=None):
    r = Recolte(); L = re.findall(r'href="([^"]+\.tar\.gz)"', texte(telecharger(B)))
    entier = max(x for x in L if 'global' in x.lower()); jour = re.search(r'(\d{8}-\d{6})', entier)[1]
    c = cache if cache and cache.get('version') == VERSION and cache.get('entier') == entier else {'version': VERSION, 'entier': entier, 'lus': [], 'D': {}}
    if not c['D']:
        if archive(telecharger(B + entier, delai=400), c['D']) < 4000: raise ValueError('Volume anormal : fonds CONSTIT incomplet')
    for x in sorted(L):
        if 'global' in x.lower() or x in c['lus'] or (re.search(r'(\d{8}-\d{6})', x) or ['', ''])[1] <= jour: continue
        archive(telecharger(B + x), c['D']); c['lus'].append(x)
    N = Counter(d[1] for d in c['D'].values())
    r.annexes.update(cache=c, decisions=sorted(c['D'].values(), key=lambda d: (d[2], d[0]), reverse=True))
    r.notes.append(f"{N['DC']} décisions sur les lois, {N['AN'] + N['SEN']} sur l’élection de parlementaires, {N['D']} sur des déchéances, jusqu’au {max(d[2] for d in c['D'].values())}")
    return r
