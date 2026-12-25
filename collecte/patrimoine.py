"""Patrimoine déclaré par les membres du gouvernement, publié par la Haute Autorité. Les déclarations des parlementaires ne sont jamais lues (article L.O. 135-2 du code électoral).
Seuls des totaux par catégorie sont gardés. Ni adresse, ni établissement, ni nom de proche."""
import csv, io
import xml.etree.ElementTree as ET
from datetime import date

from commun import Recolte, propre, telecharger

LISTE, DOSSIER = 'https://www.hatvp.fr/livraison/opendata/liste.csv', 'https://www.hatvp.fr/livraison/dossiers/'
SOURCE = {'titre': 'Déclarations de situation patrimoniale des membres du gouvernement', 'editeur': 'Haute Autorité pour la transparence de la vie publique', 'licence': 'Licence Ouverte 2.0', 'url': 'https://www.hatvp.fr/consulter-les-declarations/', 'frequence': 'quotidienne'}
# rubrique du formulaire → [catégorie affichée, champ du montant, champ de la part détenue]
RUBRIQUES = {'immeubleDto': ('immobilier', 'valeurVenale', None), 'sciDto': ('immobilier', 'valeur', None), 'comptesBancaireDto': ('comptes', 'valeur', None), 'assuranceVieDto': ('comptes', 'valeurRachat', None), 'valeursEnBourseDto': ('placements', 'valeur', None),
             'valeursNonEnBourseDto': ('placements', 'valeurActuelle', None), 'vehiculeDto': ('divers', 'valeur', None), 'fondDto': ('divers', 'valeur', None), 'autreBienDto': ('divers', 'valeur', None), 'bienDiverDto': ('divers', 'valeur', None), 'bienEtrangerDto': ('divers', 'valeur', None), 'passifDto': ('dettes', 'restantDu', None)}


def montant(s):
    try: return float((s or '').strip().replace(' ', '').replace(',', '.'))
    except ValueError: return 0.0


def lire(xml):
    """{'immobilier': [nombre, total], 'comptes': …, 'placements': …, 'divers': …, 'dettes': …}, montants tels que déclarés."""
    T = {k: [0, 0] for k in ('immobilier', 'comptes', 'placements', 'divers', 'dettes')}
    for d in ET.fromstring(xml):
        if d.tag not in RUBRIQUES: continue
        c, champ, _ = RUBRIQUES[d.tag]
        for i in d.findall('items/items'):
            v = montant(i.findtext(champ)); T[c][0] += 1; T[c][1] += v
    return {k: [n, round(v)] for k, (n, v) in T.items()}


def collecter(cache=None):
    r, cache = Recolte(), {k: v for k, v in (cache or {}).items() if k.endswith('.xml')}
    L = list(csv.DictReader(io.StringIO(telecharger(LISTE, delai=90).decode('utf-8', 'replace')), delimiter=';')); G = {}
    for l in L:
        if l['type_mandat'] != 'gouvernement' or not l['type_document'].startswith('dsp'): continue
        g = G.setdefault(l['url_dossier'], {'nom': propre(f"{l['prenom']} {l['nom']}"), 'qualite': propre(l['qualite']), 'page': 'https://www.hatvp.fr' + l['url_dossier'], 'modif': 0, 'etat': 'attente'})
        if l['type_document'] == 'dspm': g['modif'] += 1
        if l['type_document'] == 'dsp' and l['open_data'] and l['statut_publication'] == 'Livrée':
            f = l['open_data']
            if f not in cache: cache[f] = lire(telecharger(DOSSIER + f, delai=60))
            g.update(etat='publie', le=l['date_depot'], T=cache[f])
    if sum(g['etat'] == 'publie' for g in G.values()) < 10: raise ValueError('Volume anormal')
    r.annexes['cache'] = cache; r.annexes['ministres'] = list(G.values()); r.notes.append(f"Patrimoine : {sum(g['etat'] == 'publie' for g in G.values())} déclarations publiées sur {len(G)}")
    return r
