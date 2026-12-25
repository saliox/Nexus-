"""Arrêts de la Cour européenne des droits de l'homme concernant la France. Le nom des requérants n'est pas repris : ce sont le plus souvent des particuliers."""
import json, urllib.parse
from collections import defaultdict
from datetime import date

from commun import Recolte, frais, telecharger

SOURCE = {'titre': 'Base HUDOC, arrêts concernant la France', 'editeur': 'Cour européenne des droits de l’homme', 'licence': 'Réutilisation autorisée avec mention de la source', 'url': 'https://hudoc.echr.coe.int/fre', 'frequence': 'hebdomadaire'}
VERSION, JOURS, PAR, MINI = 1, 6, 500, 1000
RECHERCHE = 'contentsitename:ECHR AND (NOT (doctype=PR OR doctype=HFCOMOLD OR doctype=HECOMOLD)) AND (respondent="FRA") AND (documentcollectionid2:"JUDGMENTS")'
URL = 'https://hudoc.echr.coe.int/app/query/results?query=%s&select=itemid,appno,importance,kpdate,violation,nonviolation,languageisocode,ecli,respondent&sort=kpdate%%20Descending&start=%d&length=%d'


def articles(s):
    """« 6;6-1;14+8 » → ['6', '14'] : le numéro principal, une seule fois."""
    out = []
    for a in (s or '').split(';'):
        a = a.strip().split('+')[0].split('-')
        k = '-'.join(a[:2]) if a[0].startswith('P') and len(a) > 1 else a[0]
        if k and k not in out: out.append(k)
    return out


def reunir(L):
    """Un arrêt par identifiant européen, quelle que soit la langue : [[date, articles violés, articles examinés sans violation, importance, adresse, requête]]"""
    G = defaultdict(list)
    for x in L:
        if x.get('respondent') == 'FRA' and x.get('ecli') and x.get('kpdate'): G[x['ecli']].append(x)
    out = []
    for V in G.values():
        V.sort(key=lambda x: ({'FRE': 0, 'ENG': 1}.get(x['languageisocode'], 2), x['itemid'])); x = V[0]
        v = articles(next((y['violation'] for y in V if y.get('violation')), '')); s = [a for a in articles(next((y['nonviolation'] for y in V if y.get('nonviolation')), '')) if a not in v]
        out.append([x['kpdate'][:10], v, s, int(x.get('importance') or 4), x['itemid'], (x.get('appno') or '').split(';')[0]])
    return sorted(out, reverse=True)


def collecter(cache=None):
    r = Recolte()
    if not frais(cache, VERSION, JOURS):
        L, i, total = [], 0, 1
        while i < total and i < 9000:
            x = json.loads(telecharger(URL % (urllib.parse.quote(RECHERCHE), i, PAR), delai=90)); total = x['resultcount']; L += [y['columns'] for y in x['results']]; i += PAR
        A = reunir(L)
        if len(A) < MINI: raise ValueError(f'Volume anormal : {len(A)}')
        cache = {'version': VERSION, 'le': date.today().isoformat(), 'A': A}
    r.annexes['cache'] = cache; r.notes.append(f"Arrêts européens concernant la France : {len(cache['A'])}, dont {sum(bool(a[1]) for a in cache['A'])} avec au moins une violation")
    return r
