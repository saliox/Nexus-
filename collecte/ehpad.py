"""Prix des maisons de retraite médicalisées, établissement par établissement. Le nom et la commune viennent du fichier officiel des établissements de santé. Ni téléphone ni courriel."""
import csv, io, json, re
from collections import defaultdict
from datetime import date

from commun import Recolte, frais, propre, telecharger, texte, titre_nom

A = 'https://www.data.gouv.fr/api/1/datasets/'
SOURCE = {'titre': 'Prix hébergement et tarifs dépendance des Ehpad', 'editeur': 'Caisse nationale de solidarité pour l’autonomie', 'licence': 'Licence Ouverte 2.0', 'url': 'https://www.data.gouv.fr/datasets/5fc113baffccb502d3fe204e/', 'frequence': 'mensuelle'}
VERSION, JOURS = 2, 20


def nb(x):
    try: return round(float((x or '').replace(',', '.')), 2)
    except ValueError: return None


def prix(t):
    """{finess: [chambre seule, reste au quotidien pour une personne peu dépendante]}. Le prix « aide sociale » n'est pris que si l'autre manque."""
    P = {}
    for l in csv.DictReader(io.StringIO(t), delimiter=';'):
        v = nb(l['prixHebPermCs']) or nb(l['prixHebPermCd']) or nb(l['prixHebPermCsa'])
        if v and 20 < v < 400: P[l['finessEt'].zfill(9)] = [v, nb(l['TARIF_GIR_56']), (l.get('DATE_MAJ') or '')[:10]]
    return P


def lieux(t, voulus):
    """{finess: [nom, commune]} à partir de l'extraction FINESS, sans en-tête : numéro d'ordre des colonnes fixé par sa notice."""
    L = {}
    for l in csv.reader(io.StringIO(t), delimiter=';'):
        if len(l) < 27 or l[0] != 'structureet' or l[1] not in voulus: continue
        code = ('97' if re.fullmatch(r'9[A-F]', l[13]) else l[13]) + l[12]  # la source note « 9A » pour la Guadeloupe, « 9D » pour La Réunion
        L[l[1]] = [titre_nom(propre(l[4] or l[3]))[:80], code if len(code) == 5 else None]
    return L


def collecter(cache=None):
    r = Recolte()
    if not frais(cache, VERSION, JOURS):
        R = {m[1]: x['url'] for x in json.loads(telecharger(A + '5fc113baffccb502d3fe204e/'))['resources'] if (m := re.search(r'prix[-_]ehpad[-_](20\d{4})[^/]*\.csv', x['url'].lower()))}; z = max(R); P = {}
        # chaque fichier ne contient que les déclarations de l'année en cours, qui repart de zéro en janvier : on part du dernier mois de l'année d'avant, puis on complète
        for m in sorted({max((k for k in R if k[:4] == str(int(z[:4]) - 1)), default=z), z}): P.update(prix(texte(telecharger(R[m], delai=120))))
        F = next(x['url'] for x in json.loads(telecharger(A + '53699569a3a729239d2046eb/'))['resources'] if 'cs1100502' in x['url']); L = lieux(texte(telecharger(F, delai=200)), P); C = defaultdict(list)
        for k, v in P.items():
            if k in L and L[k][1]: C[L[k][1]].append([L[k][0], v[0], v[1]])
        n = sum(map(len, C.values()))
        if len(P) < 4000 or n < len(P) * .85: raise ValueError(f'{len(P)} prix, {n} placés')
        V = sorted(v[0] for v in P.values()); cache = {'version': VERSION, 'le': date.today().isoformat(), 'mois': z, 'median': V[len(V) // 2], 'bas': V[len(V) // 10], 'haut': V[len(V) * 9 // 10], 'n': len(P), 'C': {c: sorted(x, key=lambda e: (e[1], e[0])) for c, x in sorted(C.items())}}
    r.annexes['cache'] = cache; r.notes.append(f"{cache['n']} établissements, prix médian {cache['median']} € par jour, fichier de {cache['mois']}"); return r
