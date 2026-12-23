"""Autorité de la concurrence : décisions de sanction depuis 2009, montants par entreprise."""
import ast, json
from commun import Recolte, iso, lire_csv, propre, slug, telecharger

API = 'https://www.data.gouv.fr/api/1/datasets/'
SOURCE = {'titre': 'Décisions et entreprises sanctionnées', 'editeur': 'Autorité de la concurrence', 'licence': 'Licence Ouverte 2.0',
          'url': 'https://www.data.gouv.fr/datasets/6137832b5c047eb2ea6c9a34', 'frequence': 'hebdomadaire'}


def fichier(jeu, debut):
    """L'adresse du fichier change à chaque mise à jour : on la relit dans le catalogue."""
    for f in json.loads(telecharger(API + jeu + '/'))['resources']:
        if f['url'].rsplit('/', 1)[-1].startswith(debut) and f['url'].endswith('.csv'):
            return telecharger(f['url'])
    raise ValueError(f'Fichier {debut} absent du catalogue')


def collecter(sanctions=None, meta=None):
    r = Recolte()
    S = lire_csv(sanctions or fichier('6137832b5c047eb2ea6c9a34', 'sanctions-depuis'), ',', ['id_decision', 'Entreprise', 'Montant individuel', 'Montant total', 'Annee'])
    M = {m['id_decision']: m for m in lire_csv(meta or fichier('6571e9dd597d4ef5ee64a1a8', 'metadata-publications'), ',', ['id_decision', 'sous_titre', 'date_decision_datetime', 'liste_secteurs', 'url_site'])}
    groupes = {}
    for s in S:
        groupes.setdefault(s['id_decision'], []).append(s)
    for num, L in groupes.items():
        m = M.get(num, {})
        total = float(L[0]['Montant total'] or 0)
        try: secteurs = [propre(x) for x in ast.literal_eval(m.get('liste_secteurs') or '[]')]
        except (ValueError, SyntaxError): secteurs = []
        objet = propre(m.get('sous_titre'))
        date, url = iso(m.get('date_decision_datetime')), m.get('url_site') or None
        did = f'adlc-{num}'
        lignes = []
        for s in L:
            nom, montant = propre(s['Entreprise']), float(s['Montant individuel'] or 0)
            eid = 'nom-' + slug(nom)
            r.fiche(eid, 'organisation', nom, s='Nommée dans une décision de l’Autorité de la concurrence')
            r.relation(eid, 'sanction', did, date, None, f'{montant:.0f}', url)
            lignes.append([eid, montant])
        r.fiche(did, 'decision', f"Décision {num} : {objet.removeprefix('relative à ').removeprefix('relatif à ') or 'sanction de l’Autorité de la concurrence'}", s='Sanction de l’Autorité de la concurrence', date=date, total=total,
                secteurs=secteurs, montants=lignes, liens=[['Décision officielle', url]] if url else [])
    if sanctions is None and len(groupes) < 100:
        raise ValueError(f'Volume anormal : {len(groupes)} décisions')
    return r
