"""Tests des collecteurs sur des échantillons au format réel des sources. Les personnes sont fictives."""
import io, json, sys, unittest, zipfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'collecte'))
import assemblee, commun, concurrence, construire, declarations, lobbying, senat  # noqa: E402

NUL = {'@xsi:nil': 'true'}


def zip_an():
    b = io.BytesIO()
    with zipfile.ZipFile(b, 'w') as z:
        z.writestr('json/organe/PO1.json', json.dumps({'organe': {'uid': 'PO1', 'codeType': 'GP', 'libelle': 'Groupe Test', 'libelleAbrev': 'GT', 'libelleAbrege': 'GT', 'viMoDe': {'dateDebut': '2024-07-18', 'dateFin': None}, 'legislature': '17'}}))
        z.writestr('json/organe/PO2.json', json.dumps({'organe': {'uid': 'PO2', 'codeType': 'GE', 'libelle': 'Vigne et vin', 'libelleAbrev': 'GE', 'viMoDe': {}, 'legislature': '16'}}))
        z.writestr('json/organe/PO3.json', json.dumps({'organe': {'uid': 'PO3', 'codeType': 'GE', 'libelle': 'Vigne et vin', 'libelleAbrev': 'GE', 'viMoDe': {}, 'legislature': '17'}}))
        m = lambda t, o, d, f: {'typeOrgane': t, 'dateDebut': d, 'dateFin': f, 'infosQualite': {'libQualite': 'Membre'}, 'organes': {'organeRef': o}, 'legislature': '17'}
        siege = {**m('ASSEMBLEE', 'PO9', '2022-06-22', None), 'election': {'lieu': {'departement': 'Nord', 'numCirco': '1'}}, 'mandature': {'causeFin': None}}
        z.writestr('json/acteur/PA1.json', json.dumps({'acteur': {'uid': {'#text': 'PA1'}, 'etatCivil': {'ident': {'civ': 'Mme', 'prenom': 'Zoé', 'nom': 'Fictive-Dupont'}, 'infoNaissance': {'dateNais': '1970-01-02'}, 'dateDeces': NUL},
            'profession': {'libelleCourant': 'Cadre'}, 'uri_hatvp': NUL, 'adresses': {'adresse': {'valElec': 'zoe@example.org'}}, 'mandats': {'mandat': [siege, m('GP', 'PO1', '2024-07-19', None), m('GE', 'PO2', '2022-10-01', '2024-06-09'), m('GE', 'PO3', '2024-07-20', None)]}}}))
    return b.getvalue()


SENAT = json.dumps({'results': [{'Matricule': '01001A', 'Qualite': 'Mme', 'Nom_usuel': 'Fictive', 'Prenom_usuel': 'Zoé', 'Etat': 'ANCIEN', 'Date_naissance': '1970/01/02 00:00:00', 'Date_de_deces': None, 'Circonscription': 'Nord', 'Description_de_la_profession': 'Cadre'},
                                {'Matricule': '01002B', 'Qualite': 'M.', 'Nom_usuel': 'Fictive', 'Prenom_usuel': 'Zoé', 'Etat': 'ANCIEN', 'Date_naissance': '1931/05/05 00:00:00', 'Date_de_deces': None, 'Circonscription': 'Var', 'Description_de_la_profession': None}]}).encode()
MANDATS = "% commentaire\nMatricule,Date de début de mandat,Date de fin de mandat,Motif fin de mandat\n01001A,2011-10-01 00:00:00.0,2017-09-30 00:00:00.0,Fin de mandat\n".encode('cp1252')
GROUPES = "Matricule,Code du groupe politique,Nom court du groupe politique,Date de début d'appartenance,Date de fin d'appartenance,Nom court fonction\n01001A,GT,Groupe Test,2011-10-01 00:00:00.0,2017-09-30 00:00:00.0,Membre\n".encode('cp1252')


class Outils(unittest.TestCase):
    def test_dates(self):
        for a, b in {'jeudi 8 janvier 1959': '1959-01-08', '30/06/2024': '2024-06-30', '2024/06/30 00:00:00': '2024-06-30', '01-10-2023': '2023-10-01', 'inconnu': None, '': None}.items():
            self.assertEqual(commun.iso(a), b, a)

    def test_colonne_disparue(self):
        with self.assertRaises(ValueError): commun.lire_csv(b'a;b\n1;2', ';', ['c'])

    def test_https(self):
        with self.assertRaises(ValueError): commun.telecharger('http://example.org')

    def test_repartition(self):
        self.assertEqual(construire.part('an-PA1592'), construire.part('an-PA1592')); self.assertRegex(construire.part('é'), '^[0-9a-f]{2}$')


class Personnes(unittest.TestCase):
    def setUp(self):
        self.a, self.s = assemblee.collecter(zip_an()), senat.collecter(SENAT, MANDATS, GROUPES)

    def test_pas_de_courriel(self): self.assertNotIn('@', json.dumps(self.a.fiches))

    def test_groupes_detudes_reunis(self):
        self.assertEqual(sum(r[1] == 'etudes' for r in self.a.relations), 2)
        R = construire.consolider(self.a.relations)
        self.assertEqual([r[3:5] for r in R if r[1] == 'etudes'], [['2022-10-01', None]])

    def test_fusion_nom_et_naissance(self):
        F, R = {**self.a.fiches, **self.s.fiches}, self.a.relations + self.s.relations
        alias = construire.fusionner_personnes(F, R)
        self.assertEqual(alias, {'senat-01001A': 'an-PA1'})
        self.assertIn('senat-01002B', F, 'un homonyme né un autre jour reste séparé')
        self.assertEqual(len(F['an-PA1']['mandats']), 2)
        construire.resumer(F, R)
        self.assertTrue(F['an-PA1']['s'].startswith('Députée (Nord')); self.assertEqual(F['an-PA1']['naiss'], 1970)


class Lobbying(unittest.TestCase):
    P = {'publications': [
        {'denomination': 'FICTIVE SA', 'typeIdentifiantNational': 'SIREN', 'identifiantNational': '111111111', 'categorieOrganisation': {'label': 'Société commerciale'}, 'emailDeContact': 'x@example.org', 'telephoneDeContact': '0102030405', 'dirigeants': [{'nom': 'NEPASPUBLIER'}],
         'collaborateurs': [{'nom': 'NEPASPUBLIER'}], 'clients': [{'denomination': 'CLIENTE', 'typeIdentifiantNational': 'SIREN', 'identifiantNational': '222222222', 'dateAjout': '20-12-2017 17:53', 'ancienClient': False}], 'affiliations': [], 'activites': {'listSecteursActivites': [{'label': 'Santé'}]},
         'exercices': [{'publicationCourante': {'dateDebut': '01-01-2025', 'dateFin': '31-12-2025', 'montantDepense': '> = 100 000 euros et < 200 000 euros', 'activites': [{'publicationCourante': {'objet': 'Demander <b>une loi</b>', 'domainesIntervention': ['Santé'], 'actionsRepresentationInteret': [{'reponsablesPublics': ['Député'], 'tiers': ['FICTIVE SA (en propre)']}]}}]}}]},
        {'denomination': 'MARTIN PAUL', 'typeIdentifiantNational': 'HATVP', 'identifiantNational': 'H1', 'categorieOrganisation': {'label': 'Travailleur indépendant'}, 'clients': [], 'affiliations': [], 'exercices': []}]}

    def test_confidentialite_et_contenu(self):
        r = lobbying.collecter(json.dumps(self.P).encode()); t = json.dumps(r.etat(), ensure_ascii=False)
        for interdit in ('NEPASPUBLIER', '@', '0102030405', 'MARTIN'): self.assertNotIn(interdit, t)
        self.assertEqual(r.fiches['siren-111111111']['exercices'][0][2:4], ['≥ 100 000 €, < 200 000 €', 100000])
        self.assertEqual(r.relations[0][:3], ['siren-111111111', 'client', 'siren-222222222'])


    def test_adresses(self):
        for a, b in {'http://www.a.fr/x ;': 'http://www.a.fr/x', 'http://www.a.fr - https://b.fr': 'http://www.a.fr', 'http://moi@a.fr': None, 'a.fr': None, None: None}.items(): self.assertEqual(lobbying.site(a), b, a)


class Divers(unittest.TestCase):
    def test_patrimoine_exclu(self):
        c = 'prenom;nom;type_mandat;type_document;date_publication;url_dossier\nZoé;Fictive;depute;dsp;2025-01-01;/pages_nominatives/zoe\nZoé;Fictive;depute;diam;2025-02-01;/pages_nominatives/zoe\n'
        self.assertEqual(declarations.collecter(c.encode()).annexes['declarations']['/pages_nominatives/zoe']['n'], 1)

    def test_concurrence(self):
        s = b'id_decision,Entreprise,Montant individuel,Montant total,Annee\n24-D-00,Fictive SA,10.0,30,2024\n24-D-00,Autre,20.0,30,2024\n'
        m = "id_decision,sous_titre,date_decision_datetime,liste_secteurs,url_site\n24-D-00,relative à des essais,2024-10-29,\"['Énergie']\",https://example.org\n".encode()
        r = concurrence.collecter(s, m)
        self.assertEqual(r.fiches['adlc-24-D-00']['total'], 30); self.assertEqual(len(r.relations), 2)


if __name__ == '__main__': unittest.main()
