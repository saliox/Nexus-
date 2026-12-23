"""CNCCFP : comptes annuels des partis politiques."""
import json
from commun import Recolte, lire_csv, norm, propre, slug, telecharger

JEU = '53699158a3a729239d203c2f'
SOURCE = {'titre': 'Comptes des partis et groupements politiques', 'editeur': 'Commission nationale des comptes de campagne et des financements politiques', 'licence': 'Licence Ouverte', 'url': f'https://www.data.gouv.fr/datasets/{JEU}', 'frequence': 'annuelle'}
RECETTES = [('Aide publique', ['Aide_publique_1ere_fraction', 'Aide_publique_2nde_fraction']), ('Dons de particuliers', ['Dons_de_personne_physique']), ('Cotisations des adhérents', ['Cotisations_des_adherents']),
            ('Contributions des élus', ['Cotisations_des_elus']), ('Versements d’autres partis', ['Contributions_financieres_de_partis_ou_groupements_politiques'])]
DETTES = [('Banques', 'Emprunts_et_dettes_aupres_d_etablissement_de_credit'), ('Particuliers, taux préférentiel', 'Emprunts_et_dettes_aupres_de_personnes_physiques_a_taux_preferentiel'), ('Particuliers, autres prêts', 'Autres_emprunts_et_dettes_aupres_de_personnes_physiques'), ('Autres partis', 'Emprunts_et_dettes_aupres_de_partis_ou_groupements_politiques')]


def n(l, *cles):
    t = 0.0
    for c in cles:
        v = (l.get(c) or '0').replace('\u202f', '').replace('\xa0', '').replace(' ', '').replace(',', '.')
        t += float(v) if v not in ('', '-') else 0
    return round(t)


def collecter(fichiers=None):
    r = Recolte()
    if fichiers is None:
        fichiers = {f['title'].split('_')[-1][:4]: telecharger(f['url']) for f in json.loads(telecharger(f'https://www.data.gouv.fr/api/1/datasets/{JEU}/'))['resources'] if f['format'] == 'csv' and 'exercice' in f['title']}
    if not fichiers:
        raise ValueError('Aucun fichier annuel trouvé')
    comptes = {}
    for an, octets in fichiers.items():
        for l in lire_csv(octets, ';', ['Nom_du_parti', 'Exercice', 'Aide_publique_1ere_fraction', 'Dons_de_personne_physique', 'Total_des_produits_I_+_III_+_V', 'Total_des_charges_II_+_IV_+VI_+_VII_+_VIII_+_IX']):
            if (l.get('Unite_monetaire') or 'EUR') != 'EUR':
                continue
            nom = propre(l['Nom_du_parti'])
            c = comptes.setdefault(norm(nom), {'nom': nom, 'ans': []})
            c['ans'].append([l['Exercice'], n(l, 'Total_des_produits_I_+_III_+_V'), n(l, 'Total_des_charges_II_+_IV_+VI_+_VII_+_VIII_+_IX'), [n(l, *k) for _, k in RECETTES], [n(l, k) for _, k in DETTES]])
    for k, c in comptes.items():
        c['ans'].sort(reverse=True)
    r.annexes['comptes'], r.annexes['libelles'] = comptes, [[x for x, _ in RECETTES], [x for x, _ in DETTES]]
    r.notes.append(f"Exercices publiés en tableau exploitable : {', '.join(sorted(fichiers))}.")
    return r
