"""Contrôles d'hygiène alimentaire, commune par commune. Nombres seulement : aucun commerçant n'est nommé. Les cantines et cuisines collectives à corriger le sont, car ce sont des services rendus au public."""
import csv, io
from collections import Counter, defaultdict
from datetime import date
from urllib.parse import quote

from commun import Recolte, frais, propre, telecharger

B = 'https://dgal.opendatasoft.com/api/explore/v2.1/catalog/datasets/export_alimconfiance/exports/csv?delimiter=%3B&select='
CHAMPS = 'code_commune,synthese_eval_sanit,date_inspection,type_activite,app_libelle_activite_etablissement,libelle_etablissement,siret'
SOURCE = {'titre': 'Alim’confiance, résultats des contrôles sanitaires', 'editeur': 'Ministère de l’Agriculture', 'licence': 'Licence Ouverte 2.0', 'url': 'https://www.alim-confiance.gouv.fr/', 'frequence': 'quotidienne'}
VERSION, JOURS = 1, 6
NIVEAUX = {'Très satisfaisant': 0, 'Satisfaisant': 1, 'A améliorer': 2, 'A corriger de manière urgente': 3}
FAMILLES = [('Restaurants', 'restaurants'), ('Restauration collective', 'cantines'), ('Boulangerie', 'bouche'), ('Boucherie', 'bouche'), ('Fromagerie', 'bouche'), ('Poissonnerie', 'bouche'), ('Chocolatier', 'bouche'), ('Glacier', 'bouche'), ('Traiteur', 'bouche'), ('Métier de bouche', 'bouche'), ('Rayon', 'magasins'), ('Libre service', 'magasins'), ('Alimentation générale', 'magasins'), ('Commerce alimentaire', 'magasins')]


def famille(a):
    return next((f for m, f in FAMILLES if m in a), 'autres')


def lire(t):
    """(communes {code: {famille: [4 niveaux]}}, cantines à corriger {code: [[nom, niveau, date]]}, France {famille: [4]}, première et dernière date)."""
    C, K, F, D = defaultdict(lambda: defaultdict(lambda: [0] * 4)), defaultdict(dict), defaultdict(lambda: [0] * 4), []
    for l in csv.DictReader(io.StringIO(t), delimiter=';'):
        n, c, j = NIVEAUX.get(l['synthese_eval_sanit']), (l['code_commune'] or '').zfill(5), (l['date_inspection'] or '')[:10]
        if n is None or c == '00000': continue
        f = famille(l['app_libelle_activite_etablissement'] or l['type_activite'] or ''); C[c][f][n] += 1; F[f][n] += 1; D.append(j)
        if f == 'cantines':  # le contrôle le plus récent d'un même lieu l'emporte : une cantine corrigée sort de la liste
            a = K[c].get(l['siret'])
            if not a or j > a[2]: K[c][l['siret']] = [propre(l['libelle_etablissement'])[:80], n, j]
    K = {c: L for c, x in K.items() if (L := sorted((v for v in x.values() if v[1] > 1), key=lambda v: (-v[1], v[0])))}
    return {c: dict(x) for c, x in sorted(C.items())}, K, dict(F), [min(D), max(D)]


def collecter(cache=None):
    r = Recolte()
    if not frais(cache, VERSION, JOURS):
        C, K, F, D = lire(telecharger(B + quote(CHAMPS), delai=250).decode('utf-8-sig')); n = sum(map(sum, F.values()))
        if n < 30000: raise ValueError(f'{n} contrôles seulement')
        cache = {'version': VERSION, 'le': date.today().isoformat(), 'C': C, 'K': K, 'F': F, 'dates': D}
    r.annexes['cache'] = cache; n = [sum(v[i] for v in cache['F'].values()) for i in range(4)]
    r.notes.append(f"{sum(n)} contrôles du {cache['dates'][0]} au {cache['dates'][1]} : {n[2]} à améliorer, {n[3]} à corriger d’urgence"); return r
