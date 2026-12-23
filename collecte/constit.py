"""Conseil constitutionnel : lois censurées, élections annulées, inéligibilités et déchéances. Fonds CONSTIT de la DILA, lu en entier puis par ajouts.
Seules les personnes qui ont déjà une fiche Nexus et le même siège sont nommées ; les autres candidats ne servent qu'aux totaux."""
import io, re, tarfile
from collections import Counter
from html import unescape

from commun import Recolte, propre, telecharger, texte

B = 'https://echanges.dila.gouv.fr/OPENDATA/CONSTIT/'
SOURCE = {'titre': 'Décisions du Conseil constitutionnel (fonds CONSTIT)', 'editeur': 'Direction de l’information légale et administrative', 'licence': 'Licence Ouverte 2.0', 'url': 'https://www.data.gouv.fr/datasets/constit-les-decisions-du-conseil-constitutionnel', 'frequence': 'à chaque publication'}
VERSION, NATURES = 2, {'DC', 'AN', 'SEN', 'D', 'I', 'PDR'}
champ = lambda x, c: propre(unescape((re.search(rf'<{c}>([^<]*)', x) or ['', ''])[1]))
NOMS = re.compile(r"\b(?:M\.|MM\.|Mme|Mmes|Mlle)\s+((?:[A-ZÉÈÀÂÎÔÇ][\w'’.-]+[ -]?){1,4}?(?:(?:d[eu]s?|l[ae]|d['’]|van|von|el|ben)\s*)*[A-ZÉÈÀÂÎÔÇ][\w'’ -]*?)(?=,| candidat| était| est | a |;|\.|\)| et | ayant| qui | au | dans )")


def lire(x):
    """Une décision : [numéro, nature, date, titre, solution, adresse, personne visée, durée d'inéligibilité]"""
    nat = champ(x, 'NATURE')
    if nat not in NATURES: return None
    so, t, url = champ(x, 'SOLUTION'), champ(x, 'TITRE'), champ(x, 'URL_CC').replace('http://', 'https://')
    corps = propre(unescape(re.sub(r'<[^>]+>', ' ', x[x.find('<CONTENU'):])))
    qui = duree = None
    if nat in ('AN', 'SEN', 'D', 'I'):
        m = re.search(r'(?:situation|candidature|élection|à l.encontre|déchéance|mandat|compte de campagne) (?:de plein droit )?(?:de|d[’\']) ?((?:M\.|Mme|Mlle) [^,;(]{4,60}?)(?=,|;| candidat| en qualité| de sa qualité| \(| dans | lors| enregistr| par | a |\.)', corps) or re.search(r'((?:M\.|Mme|Mlle) [^,;(]{4,60}?), candidate? ', corps)
        qui = propre(re.sub(r'^(?:M\.|Mme|Mlle) ', '', m[1])) if m else None
        d = re.search(r'inéligibles?\b[^.;]{0,160}?(?:durée|pendant)[^.;]{0,25}?\b(un|deux|trois|quatre|cinq|dix|dix-huit|six|\d+) (ans?|mois)\b', corps, re.I)
        duree = propre(f'{d[1].lower()} {d[2].lower()}') if d else None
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
