"""Aides de l'ADEME, additionnées par numéro SIREN. Le nom du bénéficiaire n'est pas gardé : il peut être un particulier. Seules les organisations déjà présentes dans Nexus sont publiées."""
import csv, io, re

from commun import Recolte, propre, telecharger, texte

URL = "https://data.ademe.fr/data-fair/api/v1/datasets/les-aides-financieres-de-l'ademe/convert"
SOURCE = {'titre': 'Aides financières de l’ADEME, dont France 2030 et Fonds vert', 'editeur': 'ADEME', 'licence': 'Licence Ouverte', 'url': 'https://data.ademe.fr/datasets/les-aides-financieres-de-l\'ademe', 'frequence': 'quotidienne'}


def lire(t):
    A, n, total, ans = {}, 0, 0.0, set()
    for x in csv.DictReader(io.StringIO(t)):
        if 'idBeneficiaire' not in x or 'montant' not in x: raise ValueError(f'Colonnes disparues : {list(x)[:14]}')
        s = re.sub(r'\D', '', x['idBeneficiaire'] or '')
        try: m = float((x['montant'] or '0').replace(',', '.'))
        except ValueError: continue
        n += 1; total += m; ans.add(x['dateConvention'][:4])
        if len(s) != 14 or m <= 0: continue
        a = A.setdefault(s[:9], [0, 0.0, []]); a[0] += 1; a[1] += m; a[2].append([round(m), x['dateConvention'][:10], propre(x['objet'])[:170], propre(x['dispositifAide']) or None])
    for a in A.values(): a[1] = round(a[1]); a[2] = sorted(a[2], reverse=True)[:6]
    return {'n': n, 'total': round(total), 'ans': [min(a for a in ans if a), max(ans)], 'A': A}


def collecter():
    r = Recolte(); X = r.annexes['ademe'] = lire(texte(telecharger(URL)))
    if X['n'] < 20000: raise ValueError(f"Volume anormal : {X['n']} aides")
    r.notes.append(f"{X['n']} aides, {len(X['A'])} bénéficiaires avec un numéro SIREN, de {X['ans'][0]} à {X['ans'][1]}")
    return r
