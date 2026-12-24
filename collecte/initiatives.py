"""Propositions de loi, propositions de résolution et rapports de chaque député depuis juin 2022 (dossiers législatifs de l'Assemblée)."""
import io, json, re, zipfile
from collections import defaultdict
from datetime import date

from commun import Recolte, liste, propre, telecharger

URL = 'https://data.assemblee-nationale.fr/static/openData/repository/{}/loi/dossiers_legislatifs/Dossiers_Legislatifs.json.zip'
SOURCE = {'titre': 'Dossiers législatifs, propositions et rapports', 'editeur': 'Assemblée nationale', 'licence': 'Licence Ouverte', 'url': 'https://data.assemblee-nationale.fr/travaux-parlementaires/dossiers-legislatifs', 'frequence': 'quotidienne'}
VERSION = 1


def acteurs(x, cle='auteur'): return [(a['acteur'].get('acteurRef'), a['acteur'].get('qualite')) for a in liste((x or {}).get(cle)) if isinstance(a, dict) and isinstance(a.get('acteur'), dict)]


def lire(z, leg):
    """{acteur: [propositions [date, titre, dossier, adoptée, nb de cosignataires, type], nombre de cosignatures, rapports [date, titre, dossier]]}"""
    D, adoptes, docs = defaultdict(lambda: [[], 0, []]), set(), []
    for n in z.namelist():
        if not n.endswith('.json') or '/document/' not in n: continue
        d = json.loads(z.read(n)).get('document') or {}; u = d.get('uid') or ''
        if re.match(rf'(PION|PNRE)ANR5L{leg}BTA', u) or re.match(r'(PION|RION)ANR5L\d+BTA', u): adoptes.add(d.get('dossierRef'))
        if re.match(rf'(PION|PNRE|RAPP|RINF|AVIS)ANR5L{leg}B\d', u): docs.append(d)
    n = 0
    for d in docs:
        t, x = d['uid'][:4], d.get('titres') or {}; titre = propre(x.get('titrePrincipalCourt') or x.get('titrePrincipal')) or ''; quand = (((d.get('cycleDeVie') or {}).get('chrono') or {}).get('dateDepot') or '')[:10]; doss = d.get('dossierRef'); A = acteurs(d.get('auteurs'))
        titre = titre[:1].upper() + titre[1:240]
        if t in ('PION', 'PNRE'):
            C = [a for a, _ in acteurs(d.get('coSignataires'), 'coSignataire')]; premiers = [a for a, q in A if q in ('auteur', None)]
            if not premiers: continue
            n += 1; D[premiers[0]][0].append([quand, titre, doss, int(doss in adoptes), len(set(C) | set(premiers[1:])), 'r' if t == 'PNRE' else 'l'])
            for a in (set(C) | set(premiers[1:])) - {premiers[0]}: D[a][1] += 1
        else:
            for a in {a for a, q in A if a and 'rapporteur' in (q or '')}: D[a][2].append([quand, titre, doss])
    for v in D.values(): v[0].sort(reverse=True); v[2].sort(reverse=True)
    return {'n': n, 'D': dict(sorted(D.items()))}


def collecter(cache=None):
    r = Recolte(); X = {k: v for k, v in (cache or {}).items() if k == f'16-v{VERSION}'}
    for leg in (17, 16):
        if f'{leg}-v{VERSION}' in X: continue  # législature close, déjà lue
        X[f'{leg}-v{VERSION}'] = lire(zipfile.ZipFile(io.BytesIO(telecharger(URL.format(leg)))), leg)
        if X[f'{leg}-v{VERSION}']['n'] < 800: raise ValueError(f"{leg}e législature : {X[f'{leg}-v{VERSION}']['n']} propositions")
    r.annexes['cache'] = X; r.notes.append(', '.join(f"{k[:2]}e législature : {v['n']} propositions, {len(v['D'])} députés" for k, v in X.items()))
    return r
