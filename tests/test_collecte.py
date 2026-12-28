"""Tests des collecteurs sur des échantillons au format réel des sources. Les personnes sont fictives."""
import io, json, re, sys, unittest, zipfile
from datetime import date
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'collecte'))
import amf, assemblee, campagnes, cjip, cnil, commun, concurrence, construire, controle, declarations, entreprises, lobbying, marches, medias, partis, presidentielle, senat, sondages, verifications, votes  # noqa: E402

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


import pathlib
RACINE_COLLECTE = pathlib.Path(__file__).resolve().parent.parent / 'collecte'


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


class Sondages(unittest.TestCase):
    def test_etiquettes(self):
        e = sondages.etiquette('10443 Pres Baromètre image RN VERIAN Le Monde 18 décembre', 2026, 12)
        self.assertEqual([e[k] for k in ('num', 'date', 'theme', 'institut', 'commande', 'objet')], ['10443', '2026-12-18', 'Présidentielle', 'Verian', 'Le Monde', 'Baromètre image RN'])
        e = sondages.etiquette('10041 Mun Paris CLUSTER 17 L&#039;Opinion 23 decembre', 2025, 12)
        self.assertEqual([e[k] for k in ('date', 'theme', 'institut', 'commande', 'objet')], ['2025-12-23', 'Municipales', 'Cluster17', "L'Opinion", 'Paris'])
        e = sondages.etiquette('9266 P. OW Cnews V4', 2021, 12); self.assertEqual([e['institut'], e['commande'], e['date']], ['OpinionWay', 'Cnews', '2021-12'])

    def test_questions(self):
        t = '''Etude Institut réalisée pour Le Journal auprès d'un échantillon de 1 534 personnes. Terrain du 24 au 26 novembre 2026.

Si le 1er tour de l'élection présidentielle avait lieu dimanche prochain, pour quelle candidature
voteriez-vous ? (Hypothèse 1)
• Nathalie Arthaud
• Jean-Luc Mélenchon
• Marine LE PEN
• Abstention

Si le 1er tour de l'élection présidentielle avait lieu dimanche prochain, pour quelle candidature
voteriez-vous ? (Hypothèse 2)
• Jean-Luc Mélenchon
• Bruno Retailleau
• Marine Le Pen

NSP = 3 %'''
        a = sondages.analyser(t)
        self.assertEqual([q[1] for q in a['questions']], [['Nathalie Arthaud', 'Jean-Luc Mélenchon', 'Marine Le Pen'], ['Jean-Luc Mélenchon', 'Bruno Retailleau', 'Marine Le Pen']])
        self.assertTrue(all(q[2] for q in a['questions'])); self.assertEqual([a['n'], a['terrain'], a['sans_avis'], a['pour']], [1534, '24 au 26 novembre 2026', 1, 'Le Journal'])

    def test_sondage_hypotheses(self):
        t = '''Etude réalisée par Ifop-Fiducial pour LCI, Le Figaro et Sud
Radio
Echantillon

L’enquête a été menée auprès d’un échantillon de 1 694 personnes
inscrites sur les listes électorales

A la demande du commanditaire du projet, nous n’avons pas proposé d’item « Ne se prononce pas »

Hypothèse avec quatre candidats
Question :

Si dimanche prochain se déroulait le premier tour, pour lequel des candidats suivants y aurait-il le plus de
chances que vous votiez ?

Jean-Luc Mélenchon
Édouard Philippe
David Lisnard
Marine Le Pen

Nsp N=232
Abstention N=42

Hypothèse sans Edouard Philippe
Question :

Si dimanche prochain se déroulait le premier tour, pour lequel des candidats suivants y aurait-il le plus de
chances que vous votiez ?

Jean-Luc Mélenchon
David Lisnard
Marine Le Pen

Nsp N=263
Abstention N=56

Question :

Si dimanche prochain se déroulait le second tour, pour lequel des candidats suivants y aurait-il le plus de
chances que vous votiez ?

David Lisnard
Marine Le Pen

Nsp N=169

Selon vous, quel candidat remportera l’élection présidentielle 2027 ?

Jean-Luc Mélenchon
David Lisnard
Marine Le Pen'''
        a = sondages.analyser(t); self.assertEqual(a['pour'], 'LCI, Le Figaro et Sud Radio'); self.assertEqual(a['sans_case'], 1)
        self.assertEqual([q[1:] for q in a['questions'] if q[2]], [[['Jean-Luc Mélenchon', 'Édouard Philippe', 'David Lisnard', 'Marine Le Pen'], 1, [232, 'n']], [['Jean-Luc Mélenchon', 'David Lisnard', 'Marine Le Pen'], 1, [263, 'n']], [['David Lisnard', 'Marine Le Pen'], 2, [169, 'n']]])  # même question, deux listes de noms : deux hypothèses ; un pronostic n'est pas une intention de vote
        for x, y in (('Nom du/des commanditaire(s) :\nBFMTV, La Tribune Dimanche\nNombre de personnes interrogées :', 'BFMTV, La Tribune Dimanche'), ('Nom et qualité du/des commanditaire(s) du\nsondage :\nCNews\nNom et qualité', 'CNews'), ('Etude réalisée pour M6, RTL et L’Express\n21 décembre', 'M6, RTL et L’Express'), ('« Enquête Verian pour Le Monde »', 'Le Monde'), ('Aucun nom ici', None)): self.assertEqual(sondages.commanditaires(x), y)

    def test_pauvrete(self):
        import io, zipfile, pauvrete as M
        def z(F):
            b = io.BytesIO()
            with zipfile.ZipFile(b, 'w') as f:
                for n, t in F.items(): f.writestr(n, t)
            return b.getvalue()
        X = M.annee('2021', [z({'FILO2021_DISP_PAUVRES_COM.csv': 'CODGEO;TP5021;TP6021\n06029;12;21\n01001;s;s\n2A004;5;16,0\n', 'FILO2021_DISP_COM.csv': 'CODGEO;TP6021\n06029;99\n', 'meta_FILO2021_DISP_PAUVRES_COM.csv': 'CODGEO;TP6021\n06029;99\n'}), z({'FILO2021_DISP_PAUVRES_METROPOLE.csv': 'CODGEO;TP6021\nFM;14,9\n', 'FILO2021_DISP_PAUVRES_DEP.csv': 'CODGEO;TP6021\n06;16,4\n2A;15,8\n'})])
        self.assertEqual(X, {'com:06029': 21.0, 'com:2A004': 16.0, 'fr': 14.9, 'dep:06': 16.4, 'dep:2a': 15.8})  # secret statistique et dictionnaires écartés
        self.assertEqual(M.taux([['Titre'], [], ['CODGEO', 'LIBGEO', 'TP6014'], ['06029', 'Cannes', 19.0]], '2014'), {'06029': 19.0})

    def test_classeur_xls(self):
        import struct, xls
        r = lambda c, d: struct.pack('<HH', c, len(d)) + d
        txt = lambda s, large=0: struct.pack('<HB', len(s), large) + s.encode('utf-16-le' if large else 'latin-1')
        def classeur(debut):
            tete = r(0x809, b'\0' * 16) + r(0x85, struct.pack('<IH', debut, 0) + bytes([3, 0]) + b'COM') + r(0xFC, struct.pack('<II', 3, 3) + txt('CODGEO') + struct.pack('<HB', 7, 0) + b'Can') + r(0x3C, b'\x01' + 'nesé'.encode('utf-16-le') + txt('ŒUVRE', 1)) + r(0x0A, b'')
            return tete, tete + r(0x809, b'\0' * 16) + b''.join(r(0xFD, struct.pack('<HHHI', 0, k, 0, k)) for k in range(3)) + r(0x203, struct.pack('<HHHd', 1, 0, 0, 14.7)) + r(0xBD, struct.pack('<HHHIHIH', 1, 1, 0, 1901 << 2 | 3, 0, (-7 & 0x3FFFFFFF) << 2 | 2, 2)) + r(0x0A, b'')
        w = classeur(len(classeur(0)[0]))[1].ljust(4096, b'\0'); n = len(w) // 512; vide = 0xFFFFFFFF
        fat = struct.pack('<128I', 0xFFFFFFFD, 0xFFFFFFFE, *range(3, 2 + n), 0xFFFFFFFE, *[vide] * (126 - n))
        dossier = lambda nom, genre, d, t: (nom.encode('utf-16-le')).ljust(64, b'\0') + struct.pack('<HBB', len(nom) * 2 + 2, genre, 1) + b'\xff' * 12 + b'\0' * 36 + struct.pack('<III', d, t, 0)
        tete = b'\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1' + b'\0' * 16 + struct.pack('<HHHHH', 62, 3, 0xFFFE, 9, 6) + b'\0' * 10 + struct.pack('<IIIIIIII', 1, 1, 0, 4096, 0xFFFFFFFE, 0, 0xFFFFFFFE, 0) + struct.pack('<109I', 0, *[vide] * 108)
        b = tete + fat + (dossier('Root Entry', 5, 0xFFFFFFFE, 0) + dossier('Workbook', 2, 2, len(w))).ljust(512, b'\0') + w
        self.assertEqual(xls.feuilles(b), {'COM': {0: {0: 'CODGEO', 1: 'Cannesé', 2: 'ŒUVRE'}, 1: {0: 14.7, 1: 19.01, 2: -7.0}}})  # un texte coupé en deux enregistrements garde ses lettres
        with self.assertRaises(ValueError): xls.feuilles(b'PK\x03\x04' + b'\0' * 600)

    def test_presidentielles_anciennes(self):
        import presidentielles as P
        T = 'Code département,département,circonscription,Inscrits,Votants,Exprimés,Blancs et nuls,POMPIDOU (UDR),POHER (CD)\n'
        C, D, noms = P.scpo(T + '27,EURE,1,300000,240000,235422,4578,223111,213111\n27,EURE,3,53161,42767,42246,521,1623,1079\n14,CALVADOS,1,100,80,70,10,40,30\n', '1969', '1')
        self.assertEqual(C, ['POMPIDOU', 'POHER']); self.assertEqual(D['27'][3:], [22311, 213111]); self.assertEqual(D['14'], [100, 80, 70, 40, 30])  # chiffre en trop corrigé, ligne tronquée écartée
        with self.assertRaises(ValueError): P.scpo(T + '14,CALVADOS,1,100000,80000,70000,10000,400000,30000\n', '1974', '1')

    def test_municipales(self):
        import municipales
        T = '"Code département";"Libellé département";"Code commune";"Libellé commune";"Inscrits";"Votants";"Exprimés";"Nuance liste 1";"Nom candidat 1";"Prénom candidat 1";"Libellé abrégé de liste 1";"Voix 1";"Nuance liste 2";"Nom candidat 2";"Prénom candidat 2";"Libellé abrégé de liste 2";"Voix 2";a;b;c\n'
        R = municipales.lire(T + '"14";"Calvados";"14258";"Falaise";6000;3500;3400;"LDVD";;;"FALAISE ENSEMBLE";1400;"LDVG";"DUPONT";"Anne";"FALAISE AUTREMENT";2000;;;\n')
        self.assertEqual(R['14258'][2:5], [6000, 3500, 3400]); self.assertEqual([c[1:] for c in R['14258'][5]], [['FALAISE AUTREMENT', 'LDVG', 2000], ['FALAISE ENSEMBLE', 'LDVD', 1400]]); self.assertEqual(R['14258'][5][1][0].strip(), '')

    def test_serveur_muet(self):
        import commun
        from unittest.mock import patch
        commun.MUETS.clear()
        with patch.object(commun, 'urlopen', side_effect=OSError('injoignable')) as u, patch.object(commun.time, 'sleep'):
            for _ in range(3):
                with self.assertRaises(OSError): commun.telecharger('https://muet.example/x')
        self.assertEqual(u.call_count, 5); commun.MUETS.clear()  # trois essais, puis un seul à chaque appel

    def test_maintenance_annoncee(self):
        import commun, io
        from unittest.mock import patch
        page = lambda t: commun.HTTPError('https://x.example/', 503, 'Service Unavailable', {}, io.BytesIO(t.encode()))
        amf = "<p>Dans le cadre d'une op&eacute;ration de maintenance pr&eacute;ventive planifi&eacute;e, notre site est ferm&eacute; du 23/12 &agrave; 18h au 28/12 &agrave; 9h.</p>"
        with patch.object(commun, 'aujourdhui', lambda: commun.date(2026, 12, 25)), patch.object(commun.time, 'sleep'):
            with patch.object(commun, 'urlopen', side_effect=lambda *a, **k: (_ for _ in ()).throw(page(amf))) as u, self.assertRaises(commun.Maintenance) as e: commun.telecharger('https://x.example/a')
            self.assertEqual((e.exception.fin, e.exception.code, u.call_count), ('2026-12-28T09:00', 503, 1))  # inutile d'insister pendant une maintenance
            with patch.object(commun, 'urlopen', side_effect=lambda *a, **k: (_ for _ in ()).throw(page('<h1>Service Unavailable</h1>'))) as u, self.assertRaises(commun.HTTPError) as e: commun.telecharger('https://x.example/a')
            self.assertFalse(isinstance(e.exception, commun.Maintenance)); self.assertEqual(u.call_count, 3)  # une vraie panne reste une panne
            self.assertEqual([commun.fin_maintenance(t) for t in ('maintenance du 30/12 au 02/01', 'maintenance en cours', 'fermé du 01/12 au 03/12')], ['2027-01-02T23:59', None, '2026-12-03T23:59'])

    def test_reprise(self):
        import construire, types as T, tempfile, gzip, commun
        n = {'a': 0, 'b': 0, 'c': 0, 'd': 0}; casse = {'b'}
        def source(k):
            def collecter(*_):
                n[k] += 1
                if k in casse: raise OSError('en panne')
                return commun.Recolte()
            return T.SimpleNamespace(SOURCE={'titre': k, 'editeur': 'X', 'licence': '', 'url': 'https://exemple.fr', 'frequence': ''}, collecter=collecter)
        avant = construire.SOURCES, construire.CACHE, construire.sceau, construire.AVEC_RECOLTES, dict(construire.REPRISE)
        with tempfile.TemporaryDirectory() as d:
            try:
                construire.SOURCES, construire.CACHE, construire.AVEC_RECOLTES = {k: source(k) for k in 'abcd'}, Path(d), {'c'}; construire.sceau = lambda mod: 'v1'
                R, E = construire.recolter(); self.assertEqual((n, E['b']['etat']), ({'a': 1, 'b': 1, 'c': 1, 'd': 1}, 'panne'))
                casse.clear(); R, E = construire.recolter(); self.assertEqual(n, {'a': 1, 'b': 2, 'c': 2, 'd': 1})  # seule la source en panne, et celles qui dépendent des autres, sont relues
                self.assertEqual(({k: e['etat'] for k, e in E.items()}, sorted(R)), ({k: 'ok' for k in 'abcd'}, list('abcd')))
                construire.recolter(); self.assertEqual(n, {'a': 1, 'b': 2, 'c': 2, 'd': 1})  # tout est à jour : rien n'est relu
                construire.sceau = lambda mod: 'v2'; construire.recolter(); self.assertEqual(n, {'a': 2, 'b': 3, 'c': 3, 'd': 2})  # code modifié : tout est relu
                construire.REPRISE['complet'] = True; construire.recolter(); self.assertEqual(n['a'], 3)
                f = Path(d) / 'a.json.gz'; x = json.loads(gzip.decompress(f.read_bytes())); x['releve'] = '2020-01-01T00:00Z'; f.write_bytes(gzip.compress(json.dumps(x).encode())); construire.REPRISE['complet'] = False; construire.recolter(); self.assertEqual((n['a'], n['d']), (4, 3))  # relevé de la veille
            finally: construire.SOURCES, construire.CACHE, construire.sceau, construire.AVEC_RECOLTES = avant[:4]; construire.REPRISE.update(avant[4])
        import veille; self.assertEqual([veille.jour(t) for t in ('2026-12-26T03:59Z', '2026-12-26T04:00Z')], ['2026-12-25', '2026-12-26'])
        self.assertNotEqual(construire.sceau(amf), construire.sceau(cnil)); self.assertIsNone(construire.sceau(T.SimpleNamespace()))

    def test_fraiche_ou_relue_meme_forme(self):
        import construire, types as T, tempfile, commun
        def collecter():
            r = commun.Recolte(); r.annexes['resultats'] = {2022: {'A': {1: (5, 1.5), 2: None}}}; return r
        m = T.SimpleNamespace(SOURCE={'titre': 'm', 'editeur': 'X', 'licence': '', 'url': 'https://exemple.fr', 'frequence': ''}, collecter=collecter); avant = construire.SOURCES, construire.CACHE, construire.sceau
        with tempfile.TemporaryDirectory() as d:
            try:
                construire.SOURCES, construire.CACHE, construire.sceau = {'m': m}, Path(d), lambda mod: 'v'
                neuf, relu = construire.recolter()[0], construire.recolter()[0]
            finally: construire.SOURCES, construire.CACHE, construire.sceau = avant
        self.assertEqual(neuf['m'], relu['m']); self.assertEqual(neuf['m']['annexes'], {'resultats': {'2022': {'A': {'1': [5, 1.5], '2': None}}}})  # la mémoire est en JSON : la lecture directe prend la même forme

    def test_memoire_encore_fraiche(self):
        """Une variable créée seulement pendant la lecture d'une source ne doit pas servir quand la mémoire est réutilisée."""
        import ast, ecoles
        fautes = []
        for f in sorted(RACINE_COLLECTE.glob('*.py')):
            for d in ast.walk(ast.parse(f.read_text(encoding='utf-8'))):
                if not (isinstance(d, ast.FunctionDef) and d.name == 'collecter'): continue
                noms = lambda N, c: {n.id for x in N for n in ast.walk(x) if isinstance(n, ast.Name) and isinstance(n.ctx, c)}
                for i, b in enumerate(d.body):
                    if isinstance(b, ast.If) and isinstance(b.test, ast.UnaryOp) and 'frais' in ast.dump(b.test) and not b.orelse:
                        avant = noms(d.body[:i], ast.Store) | {x.arg for x in d.args.args}; apres = d.body[i + 1:]
                        fautes += [f'{f.name} : {n}' for n in sorted((noms(b.body, ast.Store) - avant) & (noms(apres, ast.Load) - noms(apres, ast.Store)))]
        self.assertEqual(fautes, [])
        c = {'version': ecoles.VERSION, 'le': date.today().isoformat(), 'ans': ['2025'], 'ips': [1, 1, 1], 'n': [1, 0, 0], 'X': {'75056': [[0, 'École', 0, 0]]}}
        self.assertEqual(ecoles.collecter(c).annexes['cache'], c)

    def test_colis_piege(self):
        import colis, tarfile, tempfile, io
        def paquet(d, *plus):
            p = Path(d) / 'c.tgz'
            with tarfile.open(p, 'w:gz') as t:
                for n in ['donnees/etat.json', 'dossiers/a.html', 'atom.xml', 'sitemap.xml', *[f'donnees/fiches/{i}.json' for i in range(1100)]]: m = tarfile.TarInfo(n); m.size = 2; t.addfile(m, io.BytesIO(b'{}'))
                for m, c in plus: t.addfile(m, io.BytesIO(c) if c is not None else None)
            return p
        def f(n, c=b'x', type=None, lien=''): m = tarfile.TarInfo(n); m.size = len(c or b''); m.type = type or m.type; m.linkname = lien; return m, c
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(colis.ouvrir(paquet(d), Path(d) / 's')[0], 1104)
            for x in (f('app/app.js'), f('.github/workflows/x.yml'), f('donnees/../app/app.js'), f('/etc/x.json'), f('donnees/x.js'), f('donnees/.json'), f('dossiers/x.html/../../index.html'), f('donnees/x.json', None, tarfile.SYMTYPE, '/etc/passwd'), f('donnees/y.json', None, tarfile.LNKTYPE, 'donnees/etat.json')):
                with self.assertRaises(ValueError, msg=x[0].name): colis.ouvrir(paquet(d, x), Path(d) / 's')
            self.assertFalse((Path(d) / 'app').exists())

    def test_droits_des_taches(self):
        for p in sorted((Path(__file__).resolve().parents[1] / '.github' / 'workflows').glob('*.yml')):
            t = p.read_text(encoding='utf-8'); tete, corps = t.split('\njobs:\n'); self.assertIn('\npermissions:', tete, p.name); self.assertNotIn('contents: write', tete, p.name)
            for u in re.findall(r'uses: (\S+)', t): self.assertRegex(u, r'@[0-9a-f]{40}$', p.name)  # une version peut être remplacée, une empreinte non
            for bloc in re.split(r'(?m)^(?=  [a-z_]+:$)', corps):
                if 'contents: write' in bloc: self.assertFalse(re.search(r'npm |pip |apt-get|construire\.py|sonde\.py', bloc), f'{p.name} écrit dans le dépôt et exécute du code extérieur : {bloc[:40]}')
                elif 'actions/checkout' in bloc: self.assertIn('persist-credentials: false', bloc, p.name)

    def test_veille(self):
        import veille as M
        e = lambda *S, c='2026-12-25T05:26Z': {'construit': c, 'sources': [{'nom': str(i), 'etat': s, **({'fin': f} if f else {})} for i, (s, f) in enumerate(S)]}; ok, panne = ('ok', None), ('panne', None); fermee = ('maintenance', '2026-12-28T09:00')
        d = lambda E, quand, ev='schedule': M.decider(E, quand, ev)[0]
        self.assertEqual([d(e(ok), q) for q in ('2026-12-26T02:00Z', '2026-12-26T04:20Z')], [False, True])  # la journée de collecte commence à 4 h UTC, quand les registres ont été mis à jour dans la nuit
        self.assertTrue(d(e(ok, c='2026-12-24T05:00Z'), '2026-12-26T02:00Z')); self.assertTrue(d(None, '2026-12-26T02:00Z')); self.assertTrue(d(e(ok), '2026-12-25T06:00Z', 'push'))
        self.assertFalse(d(e(ok, ok), '2026-12-25T23:00Z'))
        self.assertEqual([M.decider(e(ok), '2026-12-26T09:00Z', 'schedule', n)[0] for n in (2, 3)], [True, False])  # une erreur qui se répète ne tourne pas en boucle
        self.assertEqual([d(e(ok, panne), q) for q in ('2026-12-25T07:00Z', '2026-12-25T11:30Z')], [False, True])  # une source en panne est retentée six heures plus tard
        self.assertFalse(d(e(ok, fermee), '2026-12-25T23:00Z'))  # fermée jusqu'au 28 : on n'insiste pas
        self.assertEqual([d(e(ok, fermee, c='2026-12-28T04:30Z'), q) for q in ('2026-12-28T07:30Z', '2026-12-28T08:30Z')], [False, True])  # 9 h à Paris, c'est 8 h UTC

    def test_enquetes_senat(self):
        import enquetes
        S = enquetes.senat("""<li><h2><a href="/x/commissions-denquete/marges.html">Marges de la grande distribution : consultez le rapport</a></h2><p>Contrôle</p><time datetime="x">7 juil. 2026</time></li><li><a href="/agenda.html">Agenda</a></li>
            <li>• <a href="/commission/enquete/dopage/index.html">Commission d'enquête sur l'efficacité de la lutte contre le dopage - Rapport de Jean-Jacques LOZACH (17 juillet 2013)</a></li>
            <li>• <a href="/commission/enquete/Farinesanimales/Index.html">Commission d'enquête sur les conditions d’utilisation des farines animales</a> - <a href="/rap/r00.html">Rapport de Gérard DERIOT</a> ( 15 mai 2001)</li>
            <li>• <a href="/commission/enquete/cir.html">Commission d'enquête sur la réalité du détournement du crédit d'impôt recherche - La commission d'enquête n'a pas adopté le projet de rapport.</a></li>""")
        self.assertEqual([x[0] for x in S], ['2026-07-07', '2013-07-17', '2001-05-15', None]); self.assertEqual([x[3] for x in S], [None, 'Jean-Jacques Lozach', 'Gérard Deriot', None])
        self.assertEqual(S[0][1], 'Marges de la grande distribution'); self.assertTrue(S[2][1].endswith('farines animales')); self.assertTrue(S[3][1].endswith('impôt recherche'))

    def test_comptes_aberrants(self):
        import relier_public
        f = lambda *v: relier_public.sans_erreur([[2020 + i, x * 1_000_000 if x else None, None, 'K'] for i, x in enumerate(v)])
        self.assertEqual([l[0] for l in f(15000, 18000, 118000, 22000, 22500)[0]], [2020, 2021, 2023, 2024])  # un chiffre en trop
        self.assertEqual(f(29, 29, 1240, 1277)[1], 0)  # un changement qui dure est gardé
        L = relier_public.sans_erreur([[2023, 22369_000000, 15321_000000, 'K'], [2020, 16659_000000, 614_000000, 'K'], [2019, 17000_000000, 1068_000000, 'K']])[0]; self.assertEqual((L[0][2], L[0][4], L[1][2]), (None, 1, 614_000000))  # résultat impossible : signalé, pas affiché
        self.assertEqual(f(4856, None, None, 628220)[0][0][0], 2020); self.assertEqual(f(707000)[1], 1); self.assertEqual(f(12, 472)[1], 2)

    def test_silence(self):
        from datetime import datetime
        self.assertTrue(sondages.silence(datetime(2027, 4, 10, 9))); self.assertTrue(sondages.silence(datetime(2027, 4, 11, 19, 59))); self.assertFalse(sondages.silence(datetime(2027, 4, 11, 20, 1))); self.assertFalse(sondages.silence(datetime(2027, 4, 9, 23)))
        # le silence suit le calendrier affiché : les dates ont déjà changé une fois
        tours = json.loads((Path(__file__).parent.parent / 'redaction' / 'presidentielle.json').read_text(encoding='utf-8'))['calendrier']['tours']; self.assertEqual([b[:10] for _, b in sondages.SILENCES], tours)


class Deuxieme(unittest.TestCase):
    def test_votes(self):
        b = io.BytesIO()
        g = lambda o, maj, **n: {'organeRef': o, 'vote': {'positionMajoritaire': maj, 'decompteNominatif': {k: {'votant': v} for k, v in n.items()}}}
        with zipfile.ZipFile(b, 'w') as z: z.writestr('json/V1.json', json.dumps({'scrutin': {'numero': '1', 'dateScrutin': '2025-01-02', 'titre': 'essai.', 'sort': {'code': 'adopté'}, 'syntheseVote': {'decompte': {'pour': '2', 'contre': '1', 'abstentions': '0'}},
            'ventilationVotes': {'organe': {'groupes': {'groupe': [g('PO1', 'pour', pours=[{'acteurRef': 'PA1'}, {'acteurRef': 'PA2'}], contres={'acteurRef': 'PA3'})]}}}}}))
        v = votes.depouiller(b.getvalue()); self.assertEqual(v['scrutins'][0][:7], [1, '2025-01-02', 'essai', 1, 2, 1, 0]); self.assertEqual(v['votes'], {'an-PA1': 'p', 'an-PA2': 'p', 'an-PA3': 'C'})

    def test_resume_d_un_ancien_elu(self):
        f = lambda **k: {'x': {'t': 'personne', 'n': 'Zoé Fictive', **k}}; M = [['Députée', 'Vienne', '2002-06-19', '2007-06-19', None, None], ['Sénatrice', 'Vienne', '2008-10-01', '2017-09-30', None, None]]
        F = f(mandats=M); construire.resumer(F, []); self.assertEqual(F['x']['s'], 'Ancienne sénatrice et députée (2002–2017)')
        F = f(mandats=M[:1], deces='2010-01-01'); construire.resumer(F, []); self.assertEqual(F['x']['s'], 'Députée (2002–2007)')

    def test_programmes_et_votes(self):
        import relier_programmes
        J = json.loads(relier_programmes.FICHIER.read_text(encoding='utf-8')); V = [v for s in J['sujets'] for v in s['votes']]; out = {}
        S = [[v['num'], v['date'], 'texte', 1, 2, 1, 0, None] for v in V]; G = [[['an-PO845401', 'p', 2, 0, 0, 0], ['an-X', 'c', 0, 1, 0, 0]] for _ in V]
        F = {'an-PO845401': {'t': 'institution', 'n': 'RN', 'gpv': [['an-PO845401', 'RN', '']]}, 'an-X': {'t': 'institution', 'n': 'Non inscrit'}}
        relier_programmes.programmes(F, {'17': {'scrutins': S, 'groupes': G}}, out.__setitem__); x = out['programmes.json']
        self.assertEqual([len(x['sujets']), F['an-PO845401']['prg']], [len(J['sujets']), 'rn']); self.assertEqual(x['sujets'][0]['votes'][0]['G'], [['an-PO845401', 'RN', 2, 0, 0, 'rn']])
        S[0][1] = '2000-01-01'
        with self.assertRaises(ValueError): relier_programmes.programmes(F, {'17': {'scrutins': S, 'groupes': G}}, out.__setitem__)

    def test_amendements_du_senat(self):
        import amendements_senat as A
        t = lambda n, cols, L: f'COPY {n} ({cols}) FROM stdin;\n' + ''.join('\t'.join(l) + '\n' for l in L) + '\\.\n'
        corps = '<body><p>' + 'Le deuxi&#232;me alin&#233;a est ainsi r&#233;dig&#233; mot pour mot ' * 6 + '</p></body>\\r\\n'
        sql = (t('amd', 'id, subid, sorid, irrid, txtid, num, dis, obj, datdep', [['1', '9', 'A', '\\N', '7', 'I-12 rect. bis', corps, '<p>Bla.</p>\\n<p>Cet amendement a &#233;t&#233; travaill&#233; avec la FNSEA.</p>', '2024-11-20 00:00:00'], ['2', '9', '\\N', '\\N', '7', 'COM-3', corps, 'x', '2024-11-21'], ['3', '9', 'R', '\\N', '7', '14', corps, 'x', '2024-11-22'], ['4', '9', 'R', '\\N', '7', '14', 'x', 'x', '2019-11-22'], ['5', '9', 'R', '\\N', '7', '15', 'x', 'x', '\\N']])
               + t('amdsen', 'amdid, senid, rng, qua, nomuse, prenomuse, hom, grpid', [['1', '5', '1', 'M.', 'A', 'B', 'N', '60'], ['1', '6', '0', 'M.', 'A', 'B', 'N', '61'], ['2', '5', '1', 'M.', 'A', 'B', 'N', '60'], ['3', '8', '1', 'M.', 'A', 'B', 'N', '62']])
               + t('sen_ameli', 'entid, grpid, mat', [['5', '1', '1A'], ['6', '1', '2B'], ['8', '1', '3C']]) + t('grppol_ameli', 'entid, lilcou', [['60', 'groupe Un'], ['61', 'groupe Deux'], ['62', 'groupe Trois']])
               + t('ses', 'id, ann', [['3', '2024']]) + t('txt_ameli', 'id, natid, sesinsid, sesdepid, num, inl', [['7', '1', '3', '3', '143', 'de finances pour 2025']]) + t('sor', 'id, lib', [['A', 'Adopté'], ['R', 'Retiré']]) + t('sub', 'id, lic', [['9', 'Article 12']]) + t('nat', 'id, lib', [['1', 'Projet de loi']]))
        x = A.lire(io.BytesIO(sql.encode('cp1252'))); self.assertEqual([x['n'], x['deputes']], [3, {'1A': [1, 0, 0], '2B': [1, 1, 1], '3C': [1, 0, 0]}])  # premier signataire seulement
        o = x['origines'][0]; self.assertEqual(o[2:8], ['2B', 'Sénat : Deux', '7', 'Article 12', 'Adopté', 's/2024-2025/143/Amdt_I-12.html']); self.assertEqual(o[9], ['la FNSEA']); self.assertEqual(x['identiques'][0][1], 3)
        self.assertEqual(A.adresse('COM-3', '2024', '143'), 's/commissions/2024-2025/143/Amdt_COM-3.html')
        with self.assertRaises(ValueError): A.lire(io.BytesIO(sql.replace('datdep', 'autre').encode('cp1252')))

    def test_position_du_groupe_recalculee(self):
        # l'Assemblée note parfois « abstention » un groupe qui a voté pour : le décompte fait foi
        X = {'groupes': [[['an-G', 'a', 2, 0, 1, 0]], [['an-G', 'p', 0, 0, 0, 3]], [['an-G', 'p', 1, 1, 0, 0]]], 'votes': {'an-A': 'Pnp', 'an-B': 'Pnc', 'an-C': 'an.'}, 'appart': {i: [[0, 'an-G']] for i in ('an-A', 'an-B', 'an-C')}}
        self.assertEqual(votes.recompter(X), 2); self.assertEqual([g[0][1] for g in X['groupes']], ['p', '.', '.']); self.assertEqual(X['votes'], {'an-A': 'pnp', 'an-B': 'pnc', 'an-C': 'An.'})
        self.assertEqual(votes.recompter(X), 0)

    def test_medias(self):
        T = {'personnes': 'Nom\trangChallenges2024\tmilliardaireForbes2024\nA B\t3\tx\n', 'medias': 'Nom\tType\tPeriodicite\tEchelle\tPrix\tDisparu\nJournal\tPresse\t\t\t\t\n', 'organisations': 'nom\tcommentaire\nHolding\t\n',
             'personne-media': 'id\torigine\tqualificatif\tvaleur\tcible\n', 'personne-organisation': 'id\torigine\tqualificatif\tvaleur\tcible\tcommentaire\n1\tA B\tégal à\t100.00%\tHolding\t\n', 'organisation-organisation': 'id\torigine\tqualificatif\tvaleur\tcible\tcommentaire\n', 'organisation-media': 'id\torigine\tqualificatif\tvaleur\tcible\n1\tHolding\tégal à\t27.50%\tJournal\n2\tInconnue\tégal à\t1%\tJournal\n'}
        X = {'carte': 'c', 'sources': {'c': {'editeur': 'Carte', 'url': 'https://exemple.fr/carte'}, 'v': {'editeur': 'Vente', 'url': 'https://exemple.fr/vente'}}, 'rangs': {}, 'milliardaires_etrangers': [], 'personnes': [], 'organisations': {}, 'medias': [], 'retires': {}, 'finis': [], 'liens': [], 'disparus': {}, 'vus': ['Journal'], 'acteurs_non_vus': []}
        lire = lambda r: [x[:3] + [x[5]] for x in r.relations]
        r = medias.collecter(T.__getitem__, X); self.assertEqual(lire(r), [['prop-a-b', 'propriete', 'groupe-holding', '100 %'], ['groupe-holding', 'propriete', 'media-journal', '27,50 %']]); self.assertIn('Un lien de propriété sans acteur', r.notes[0])
        r = medias.collecter(T.__getitem__, {**X, 'vus': []}); self.assertEqual(lire(r)[1][3], '27,50 % (en 2024)')  # absent de la carte récente : la date est dite
        r = medias.collecter(T.__getitem__, {**X, 'rangs': {'C D': 7}, 'personnes': ['C D'], 'retires': {'v': ['A B']}, 'liens': [['C D', 'Holding', '100 %', 'v']], 'disparus': {'Journal': 'v'}})
        self.assertEqual(lire(r), [['groupe-holding', 'propriete', 'media-journal', '27,50 %'], ['prop-c-d', 'propriete', 'groupe-holding', '100 %']]); self.assertEqual(r.relations[1][6], 'https://exemple.fr/vente'); self.assertNotIn('prop-a-b', r.fiches)
        self.assertIn('7e fortune de France en 2025', r.fiches['prop-c-d']['s']); self.assertIn('(disparu)', r.fiches['media-journal']['s'])
        with self.assertRaises(ValueError): medias.collecter(T.__getitem__, {**X, 'vus': ['Jornal']})

    def test_partis(self):
        c = 'Nom_du_parti;Unite_monetaire;Exercice;Aide_publique_1ere_fraction;Aide_publique_2nde_fraction;Dons_de_personne_physique;Total_des_produits_I_+_III_+_V;Total_des_charges_II_+_IV_+VI_+_VII_+_VIII_+_IX\nPARTI FICTIF;EUR;2024;10;5;3;20;18\n'
        self.assertEqual(partis.collecter({'2024': c.encode()}).annexes['comptes']['parti fictif']['ans'][0][:4], ['2024', 20, 18, [15, 3, 0, 0, 0]])


    def test_presidentielle(self):
        c = 'nom,parti,famille_politique,statut,date_annonce,source,mis_a_jour\n' + ''.join(f'Zoé Fictive{i},Parti {i},X,Candidature déclarée,récit,https://exemple.fr/{i},2026-12-21\n' for i in range(12))
        t = 'num_tour,cand_nom,cand_prenom,cand_nb_voix,cand_rapport_exprim\n1,FICTIVE1,Zoé,100,12.50\n1,FICTIVE2,Zoé,90,11.50\n1,FICTIVE3,Zoé,80,10.50\n2,FICTIVE1,Zoé,200,60\n2,FICTIVE2,Zoé,150,40\n'
        r = presidentielle.collecter(c.encode(), t.encode()); C = r.annexes['candidats']
        self.assertEqual(C[1], ['Zoé Fictive1', 'Parti 1', 'declaree', 'https://exemple.fr/1', '2026-12-21']); self.assertNotIn('récit', json.dumps(C)); self.assertEqual(r.annexes['resultats']['2022']['Zoé Fictive1'], {'1': [100, 12.5], '2': [200, 60.0]}); self.assertNotIn('2', r.annexes['resultats']['2022']['Zoé Fictive3'])
        with self.assertRaises(ValueError): presidentielle.collecter(c.replace('déclarée', 'surprise').encode(), t.encode())
        F = {'an-1': {'id': 'an-1', 't': 'personne', 'n': 'Zoé Fictive1', 'mandats': [1]}}; tab = {'noms': ['Zoé Fictive1', 'Autre Personne'], 'lignes': [['1', construire.AUJ, 'Présidentielle', 'I', None, 1, 1, [[0, 1]], 0, []]]}
        p = construire.presidentielle_2027(F, {'presidentielle': r.etat()}, tab); x = next(c for c in p['candidats'] if c[0] == 'an-1'); self.assertEqual(x[5], 1); self.assertEqual(p['autres'], [[None, 'Autre Personne', 1]]); self.assertEqual([c[1] for c in p['candidats']], sorted(c[1] for c in p['candidats']))
        fin = {'annexes': {'cache': {'X': {'2022': {'2': [['Zoé Fictive1', 'Zoé Fictive2'], {'01': [500, 400, 340, 199, 141]}, {}]}}}}}  # chiffres définitifs, après contrôle
        p = construire.presidentielle_2027(F, {'presidentielle': r.etat(), 'presidentielles': fin}, tab); self.assertEqual(next(x for x in p['resultats2022'] if x[0] == 'an-1')[2:4], [[100, 12.5], [199, 58.53]])

    def test_verifications(self):
        c = {'@type': 'ClaimReview', 'claimReviewed': 'Une phrase', 'itemReviewed': {'author': {'name': 'Zoé Fictive'}, 'datePublished': '2026-01-01'}, 'reviewRating': {'alternateName': 'Faux'}, 'datePublished': '2026-01-02'}
        page = '<script type="application/ld+json">' + json.dumps([c, {**c, 'itemReviewed': {}}]) + '</script>'; V = verifications.lire(page, 'https://exemple.fr/a')
        self.assertEqual([(v['auteur'], v['verdict'], v['date']) for v in V], [('Zoé Fictive', 'Faux', '2026-01-02')])
        F = {'an-1': {'t': 'personne', 'n': 'Zoé Fictive'}}; rec = {'verifications': {'annexes': {'verifications': V}}}; self.assertEqual(construire.relier_verifications(F, rec)[0][0], 'an-1'); self.assertEqual(len(F['an-1']['verif']), 1)
        F = {'an-1': {'t': 'personne', 'n': 'Zoé Fictive'}, 'an-2': {'t': 'personne', 'n': 'Zoé Fictive'}}; self.assertIsNone(construire.relier_verifications(F, rec)[0][0])  # homonymes : pas de rattachement


    def test_dirigeants(self):
        d = {'type_dirigeant': 'personne physique', 'nom': 'FICTIVE (DUPONT)', 'prenoms': 'ZOÉ MARIE', 'date_de_naissance': '1970-01', 'qualite': 'Président de SAS'}
        x = lambda n, **k: {'siren': '123456789', 'nom_complet': 'SOCIÉTÉ', 'etat_administratif': 'A', 'nature_juridique': n, 'dirigeants': [{**d, **k}]}
        f = lambda *R: entreprises.fonctions(R, 'Fictive', 'Zoé', '1970-01')
        self.assertEqual(f(x('5710')), [['123456789', 'SOCIÉTÉ', 'Président de SAS']]); self.assertEqual(f(x('6540'), x('1000'), x('5710', date_de_naissance='1970-02'), x('5710', prenoms='ANNE ZOÉ'), x('5710', nom='FICTIVE-MARTIN')), [])

    def test_gouvernements(self):
        pers = lambda i, n, M: {'id': i, 't': 'personne', 'n': n, 'naiss': '1970-01-01', 'ministres': M}
        F = {'gouv-1': {'id': 'gouv-1', 't': 'institution', 'n': 'Gouvernement Fictif', 'debut': '2024-12-13'},
             'an-1': pers('an-1', 'Zoé Test', [['MINISTERE', 'Ministère du test', '', 'Ministre', '2024-12-23', '2025-09-09']]), 'an-2': pers('an-2', 'Luc Test', [['MINISTERE', 'Ministère du test', '', 'en mission', '2025-01-10', '2025-07-01']]), 'an-3': pers('an-3', 'Ana Test', [])}
        R = []; rec = {'gouvernement': {'annexes': {'presidents': [], 'fonctions': [['Zoé', 'Test', 'Ministre du test', 'gouv-1', '2024-12-23', None], ['Ana', 'Test', 'Ministre', 'gouv-1', '2024-12-23', None]]}}, 'assemblee': {'annexes': {'gouvernements': [['FICTIF', '2024-12-14', '2025-09-09']]}}}
        construire.gouvernements(F, R, rec)
        self.assertEqual([i for i in F if i.startswith('gouv')], ['gouv-1'])  # une seule fiche pour les deux sources
        self.assertEqual(sorted((r[0], r[4]) for r in R), [('an-1', '2025-09-09'), ('an-3', '2025-09-09')])
        self.assertEqual(F['an-2']['missions'], [['Ministère du test', '2025-01-10', '2025-07-01']])  # en mission : pas ministre

    def test_controle(self):
        from datetime import date
        docs = [('a', {'titre': 'A', 'verifie_le': '2026-01-01', 'procedure': 'Sanction contestée en appel'}), ('b', {'titre': 'B', 'verifie_le': '2026-01-01', 'procedure': 'Condamnation définitive'})]
        self.assertEqual([p['titre'] for p in controle.a_reverifier(docs, date(2026, 2, 15))], ['À revérifier : A'])
        self.assertEqual(len(list(controle.a_reverifier(docs, date(2026, 8, 1)))), 2)
        annonce = [('c', {'titre': 'C', 'verifie_le': '2026-01-01', 'chronologie': [{'d': '2025-12-01', 't': 'Faits.'}, {'d': '2026-02-01', 't': 'Jugement prévu.'}]})]
        self.assertEqual([len(list(controle.echues(annonce, date(2026, *j)))) for j in ((2, 1), (2, 2))], [0, 1])  # le lendemain de la date annoncée
        self.assertEqual(len(list(controle.silencieuses([{'titre': 'S', 'releve': '2026-01-01T03:00Z'}, {'titre': 'T', 'releve': '2026-02-14T03:00Z'}], date(2026, 2, 15)))), 1)
        self.assertEqual(sorted(controle.adresses({'sources': [{'url': 'https://a.fr/x'}], 'k': {'url': 'http://b.fr'}})), ['https://a.fr/x'])

    def test_amf_sans_particuliers(self):
        t = 'SAN-2099-01 - Décision du 20 janvier 2099 à l’égard '
        for suite, attendu in (('de la société Alpha Gestion et de M. Yves Fictif', ['Alpha Gestion']), ('de MM. A Fictif et B Fictif', []), ('des sociétés Alpha, BETA et de…', ['Alpha', 'BETA']), ('de Mme C Fictive et de la société Crédit et Finance', ['Crédit et Finance'])):
            self.assertEqual(amf.societes(t + suite), attendu)
        self.assertEqual(amf.lire(f'<h1>{t}de la société Alpha Gestion et de M. Yves Fictif</h1><p>a formé un recours</p>'), ['2099-01-20', ['Alpha Gestion'], 1, 1])

    def test_cjip(self):
        self.assertEqual(cjip.montants('L’amende d’intérêt public est fixée à 1 234 567 euros. Le chiffre d’affaires : 99 000 000 euros.'), [1234567])
        self.assertEqual(cjip.siren('ALPHA, immatriculée au RCS de Nanterre sous le numéro 552 100 554, dont le siège'), '552100554')
        self.assertEqual([x[0] for x in cjip.conventions('<a href="/a b.pdf">CJIP ALPHA</a><a href="/c.pdf">Communiqué de presse</a>')], ['ALPHA'])

    def test_cnil(self):
        self.assertEqual((cnil.euros('Amende administrative de 27 millions d’euros'), cnil.euros('Amende de 15 000 euros'), cnil.euros('Rappel à l’ordre')), (27000000, 15000, None))
        self.assertEqual(cnil.annees('Année,2012,2013\nTOTAL,36000,33000'), [['2012', 36000], ['2013', 33000]])

    def test_campagnes(self):
        T = ['candidat', 'nom', 'scrutin', 'circonscription', 'département', 'depenses totales retenues', 'recettes totales retenues', 'dons retenus', 'apport retenu', 'apport personnel retenu', 'RFE', 'decision']
        L = campagnes.lire([['', ''], T, ['1', 'M. LE FICTIF-DUPONT Jean Marie', '2', 'Ain - 1re circonscription', 'Ain', '36436', '37000', '100', '0', '200', '300', 'AR'], ['2', 'Mme X Y', '2', 'Ain', 'Ain', '-', '-', '', '', '', '', '']])
        self.assertEqual(L, [['LE FICTIF-DUPONT', 'Jean Marie', 'Ain', 'Ain - 1re circonscription', 36436, 37000, 100, 0, 200, 300, 'AR']])
        F = {'an-1': {'id': 'an-1', 't': 'personne', 'n': 'Jean Marie Le Fictif-Dupont', 'naiss': '1970-01-01', 'mandats': [['Député', 'Ain, 1re circonscription', '2017-06-18', None, None, None]]}}
        self.assertEqual(construire.relier_campagnes(F, {'campagnes': {'annexes': {'campagnes': {'x': ['2017', 'Législatives', L]}}}}), 1)
        F['an-1']['mandats'][0][1] = 'Nord, 1re circonscription'; F['an-1'].pop('camp')
        self.assertEqual(construire.relier_campagnes(F, {'campagnes': {'annexes': {'campagnes': {'x': ['2017', 'Législatives', L]}}}}), 0)

    def test_pages(self):
        import tempfile, xml.dom.minidom, pages
        with tempfile.TemporaryDirectory() as d:
            n = pages.publier(Path(d)); xml.dom.minidom.parse(f'{d}/atom.xml'); xml.dom.minidom.parse(f'{d}/sitemap.xml')
            self.assertEqual(len(list(Path(d, 'dossiers').glob('*.html'))), n + 1); self.assertNotIn('<script', Path(d, 'dossiers', 'index.html').read_text())

    def test_arcom(self):
        import arcom
        self.assertEqual((arcom.genre('Décision du 2 mai 2030 portant sanction à l’encontre de la société TMC', []), arcom.antenne('Décision du 2 mai 2030 portant sanction à l’encontre de la société TMC')), ('sanction', 'TMC'))
        self.assertIsNone(arcom.antenne('Décision mettant en demeure la société Exemple Fictif'))

    def test_senat_votes(self):
        import senat_votes as s
        self.assertEqual(s.liste('<p><a href="2030/scr2030-7.html">Scrutin</a>&nbsp;: sur l\'ensemble du projet de loi fictif - <a href="/d">dossier</a>. <span>Adoption</span></p><p><a href="2030/scr2030-6.html">Scrutin</a>: sur l\'amendement 3 <span>Rejet</span></p>', 2030), [[7, 'projet de loi fictif', 1]])
        h = '<h1>Scrutin n°7 - séance du 1er mai 2030</h1><section>Analyse par groupes<h3>Groupe Fictif : 3 sénateurs</h3><span class="fw-semibold">2</span><span class="fw-semibold">1</span><span class="fw-semibold">0</span></section><section>Analyse détaillée<h3>Ont voté pour</h3><a href="/senateur/dupont_a12345x.html">A</a><h3>Ont voté contre</h3><a href="/senateur/durand_b54321y.html">B</a></section>'
        self.assertEqual(s.scrutin(h), ['2030-05-01', {'senat-12345X': 'p', 'senat-54321Y': 'c'}, [['Groupe Fictif', 2, 1, 0]]])

    def test_49(self):
        import art49, relier
        h = '<table><tr><td rowspan="2">Borne</td><td>Texte A</td><td>19.10.22</td><td>20.10.22</td><td>24.10.22</td><td>289</td><td>239</td></tr><tr><td>Texte B</td><td>20.10.22</td><td></td><td></td><td></td><td></td></tr></table>'
        L = art49.lire(h); self.assertEqual([(x[0], x[1], x[2], x[5]) for x in L], [('Borne', 'Texte B', '2022-10-20', 0), ('Borne', 'Texte A', '2022-10-19', 0)]); out = {}
        F = {'gouv-1': {'id': 'gouv-1', 't': 'institution', 'n': 'Gouvernement Élisabeth Borne', 'debut': '2022-05-20'}, 'an-r': {'id': 'an-r', 't': 'parti', 'n': 'Renaissance'}}
        relier.art49(F, [['p', 'gouvernement', 'gouv-1', None, None, 'Première ministre', None]] , {'art49': {'annexes': {'art49': L}}}, out.__setitem__) if F.setdefault('p', {'id': 'p', 't': 'personne', 'n': 'X'}) else None
        self.assertEqual((F['gouv-1']['a49'], F['an-r']['a49'], F['p']['a49']), ([0, 1], [0, 1], [0, 1]))

    def test_recours(self):
        import recours
        self.assertEqual(recours.suites('<h3>Recours et Pourvois</h3><p>Cette décision est définitive, elle n’a fait l’objet d’aucun recours dans les délais légaux.</p>'), 'definitive')
        self.assertEqual(recours.suites('<h3>Recours et Pourvois</h3><a href="/b c.pdf">Arrêt du 13 mai 2030 : rejet du pourvoi</a><a href="/a.pdf">Arrêt de la Cour d&#039;Appel de Paris du 6 octobre 2028 : réformation partielle.</a><h2>Pour aller plus loin</h2><a href="/x">Arrêt</a>'), [['2028-10-06', "Arrêt de la Cour d'Appel de Paris du 6 octobre 2028 : réformation partielle.", 'https://www.autoritedelaconcurrence.fr/a.pdf'], ['2030-05-13', 'Arrêt du 13 mai 2030 : rejet du pourvoi', 'https://www.autoritedelaconcurrence.fr/b%20c.pdf']])

    def test_source_muette(self):
        import tempfile, time, types, commun
        m = types.SimpleNamespace(SOURCE={'titre': 'Muette', 'editeur': 'X', 'licence': '', 'url': 'https://exemple.fr', 'frequence': ''}, collecter=lambda: time.sleep(5)); b = types.SimpleNamespace(SOURCE=m.SOURCE, collecter=lambda: commun.Recolte()); avant = construire.SOURCES, construire.CACHE, dict(construire.LIMITES)
        with tempfile.TemporaryDirectory() as d:
            construire.SOURCES, construire.CACHE = {'muette': m, 'bonne': b}, Path(d); construire.LIMITES['muette'] = 1
            try: R, E = construire.recolter()
            finally: construire.SOURCES, construire.CACHE = avant[:2]; construire.LIMITES.pop('muette')
        self.assertEqual((E['muette']['etat'], E['bonne']['etat'], list(R)), ('panne', 'ok', ['bonne']))

    def test_calendrier(self):
        import relier
        V = {'17': {'scrutins': [[1, '2030-02-01'], [2, '2030-02-02'], [3, '2030-03-01']], 'seances': ['a', 'b', 'c']}}
        self.assertEqual(relier.calendrier(V, {'agenda': {'annexes': {'cache': {'17': {'a': '2030-02-01T09:00', 'b': '2030-02-02T21:30', 'c': '2030-03-01T15:00'}}}}}), {'17': [2, 3, 0]})

    def test_pays(self):
        from pays import pays
        self.assertEqual([pays(x) for x in ('New-York (USA)', 'FRANCE - SAINT-MALO', 'Doha (QATAR)', 'Paris', 'ISRAËL - TEL AVIV', 'Jérusalem (ISRAËL)', 'Tel Aviv, Jérusalem', 'Jérusalem', 'Ryiad - AlUla', 'Niger', 'Lieu inconnu', '')], ['États-Unis', 'France', 'Qatar', 'France', 'Israël', 'Israël', 'Israël', 'Jérusalem', 'Arabie saoudite', 'Niger', None, None])

    def test_vagues(self):
        import relier
        l = lambda i, d, h: [i, d, 'Présidentielle', 'Ifop', 'Journal', 1000, 2, [h], 0, []]
        T = {'lignes': [l('2', '2030-02-01', [0, 1, 2, 3, 4, 6]), l('1', '2030-01-01', [0, 1, 2, 3, 4, 5])]}; relier.vagues(T, {})
        self.assertEqual(T['lignes'][0][10], ['1', [6], [5], 1, 1]); self.assertIsNone(T['lignes'][1][10])

    def test_sans_contact(self):
        from commun import sans_contact
        self.assertEqual(sans_contact('Travaux (jean.dupont@ville.fr) lot 2'), 'Travaux  lot 2'.replace('  ', ' '))
        self.assertEqual(sans_contact('CICLIC - a.b@ciclic.fr'), 'CICLIC')
        self.assertEqual(sans_contact('Standard 02 31 00 00 00'), 'Standard')
        self.assertEqual(sans_contact('Marché 2024-0123456789 du 01.02.2024'), 'Marché 2024-0123456789 du 01.02.2024')

    def test_marches(self):
        t = 'uid,titulaire_id,titulaire_typeIdentifiant,acheteur_id,acheteur_nom,objet,montant,montant_rationalise,montant_anomalie,techniques,dateNotification,donneesActuelles\n'
        l = 'a1,12345678900011,SIRET,98765432100011,Mairie,Travaux,100,100,,Sans objet,2024-05-01,true\n'; m = l.replace('a1', 'a2').replace(',100,100,,', ',9000000000,9000000000,true,')
        v = l.replace('a1', 'a4').replace('2024-05-01', '2023-02-01')  # même marché, autre version
        M, n = marches.agreger(io.StringIO(t + l + l + m + v + l.replace('a1', 'a3').replace('true', 'false') + l.replace('123456789', '111111111')), {'123456789'})
        x = M['123456789']; self.assertEqual(n, 6); self.assertEqual((x['n'], x['sans'], list(M)), (2, 1, ['123456789'])); self.assertEqual(x['ans'], [['2023', 1], ['2024', 1]]); self.assertEqual(x['acheteurs'], [['987654321', 'Mairie', 2]]); self.assertNotIn('total', x)

    def test_lisible(self):
        import lisible
        D = lisible.apprendre(['La Fédération du crédit en Hérault', 'crédit et industrie', 'réponse de la SNCF', 'la SNCF', 'Conseil et ingénierie'])
        for a, b in {'FEDERATION DU CREDIT DE L INDUSTRIE': "Fédération du Crédit de l'Industrie", 'SNCF CONSEIL SAS': 'SNCF Conseil SAS', 'Déjà lisible': 'Déjà lisible', 'EDF': 'EDF', 'HERAULT 34': 'Hérault 34'}.items(): self.assertEqual(lisible.lisible(a, D), b)
        self.assertEqual(lisible.ministre("Ministre délégué, Ministère délégué auprès du ministre de l'intérieur, chargé de la citoyenneté"), 'Ministre délégué, chargé de la citoyenneté'); self.assertEqual(lisible.ministre('Ministre, Ministère des outre-mer'), 'Ministre des outre-mer'); self.assertEqual(lisible.ministre('Premier ministre'), 'Premier ministre')

    def test_interets(self):
        import interets
        d = lambda typ, corps, jour='29/11/2024': f"<declaration><dateDepot>{jour} 18:54:22</dateDepot><general><typeDeclaration><id>{typ}</id></typeDeclaration><qualiteMandat><codCategorieMandat>PAR</codCategorieMandat></qualiteMandat><declarant><nom>DUPONT</nom><prenom>JEANNE</prenom><dateNaissance>05/04/1980</dateNaissance></declarant></general>{corps}</declaration>"
        pf = lambda *N: '<participationFinanciereDto><items>' + ''.join(f'<items><nomSociete>{n}</nomSociete><evaluation>1 921</evaluation><nombreParts>10</nombreParts></items>' for n in N) + '</items></participationFinanciereDto>'
        conjoint, ben = '<activProfConjointDto><items><items><nomConjoint>Paul</nomConjoint><employeurConjoint>SECRET</employeurConjoint></items></items></activProfConjointDto>', '<fonctionBenevoleDto><items><items><nomStructure>Loge X</nomStructure></items><items><nomStructure>Club de judo</nomStructure></items></items></fonctionBenevoleDto>'
        r = interets.collecter(('<declarations>' + d('DIA', pf('SANOFI', 'SCI FAMILIALE', '[Données non publiées]', 'néant') + conjoint + ben) + d('DI', pf('ANCIENNE'), '01/02/2020') + d('DSP', '<immeubleDto><items><items><valeurVenale>1</valeurVenale></items></items></immeubleDto>') + '</declarations>').encode())
        x = r.annexes['interets']['jeanne dupont|1980-04-05']; self.assertEqual(x['pf'], [['SANOFI', 1921, None, 10]]); self.assertEqual(x['ben'], [['Club de judo', '']]); self.assertNotIn('SECRET', str(r.annexes)); self.assertEqual(len(r.annexes['interets']), 1); self.assertEqual(x['depot'], '2024-11-29')

    def test_locaux_reserve_particuliers(self):
        import elus_locaux, particuliers, relier_elus, reserve
        t = "Code du département;Libellé du département;Code de la collectivité à statut particulier;Libellé de la collectivité à statut particulier;Code de la commune;Libellé de la commune;Nom de l'élu;Prénom de l'élu;Code sexe;Date de naissance;Date de début du mandat;Date de début de la fonction\n01;Ain;;;01002;L'Abergement-De-Varey;MARTIN;Anne Marie;F;1967-07-22;2026-03-15;2026-03-23"
        self.assertEqual(elus_locaux.lire('maires', t.encode()), [['01', "L'Abergement-de-Varey", 'Anne Marie Martin', '1967-07-22', 'Maire', '2026-03-23']])
        N = relier_elus.par_naissance({'a': {'t': 'personne', 'n': 'Anne Martin', 'naiss': '1967-07-22', 'nom': ['Martin', 'Anne']}}); self.assertEqual(relier_elus.reconnaitre(N, 'Anne Marie Martin', '1967-07-22'), 'a'); self.assertIsNone(relier_elus.reconnaitre(N, 'Anne Martin', '1967-07-23'))
        self.assertEqual(reserve.lire('nom;prenom;groupe;beneficiaire;adresse;descriptif;programme_budgetaire;montant\nABAD;Damien;LR;Club;Ici;Aide;1;3000.00'.encode(), 2016, 'an'), [['an', 2016, 'Damien Abad', 'Club', 'Aide', 3000, 'LR']])
        self.assertEqual(reserve.lire('Désignation du destinataire de la subvention;Montant;Sénateur;Dpt (ou pays);Ministère;Programme action;Nature;Groupe;Lien notice;\nAUMETZ;7410.00;ABATE Patrick;Moselle;Intérieur;122-01;un écran;CRC;x;'.encode('cp1252'), 2017, 'senat'), [['senat', 2017, 'ABATE Patrick', 'AUMETZ', 'un écran', 7410, 'CRC']])
        F = {'siren-1': {'t': 'organisation', 'n': 'DURAND PIERRE'}, 'siren-2': {'t': 'organisation', 'n': 'PIERRE FABRE SA'}, 'siren-3': {'t': 'representant', 'n': 'DURAND PIERRE'}}; self.assertEqual(list(particuliers.candidats(F, {'pierre'})), ['siren-1'])

    def test_resume_fonction_la_plus_recente(self):
        F = {'x': {'t': 'personne', 'n': 'Zoé Fictive', 'nom': ['Fictive', 'Zoé'], 'mandats': [['Membre du Parlement européen', 'France', '2009-07-14', '2019-07-01', None, None]]}, 'g': {'t': 'institution', 'n': 'G'},
             'y': {'t': 'personne', 'n': 'Léo Fictif', 'nom': ['Fictif', 'Léo'], 'mandats': [['Député', 'Nord, 1re circonscription', '2007-06-20', '2012-06-19', '', '13']], 'loc': [['Maire', 'Lille', '2026-03-28']]}}
        construire.resumer(F, [['x', 'gouvernement', 'g', '2024-01-11', '2026-02-01', 'Ministre, Ministère de la culture', None]])
        self.assertEqual(F['x']['s'], 'Ministre de la culture (2024–2026)'); self.assertEqual(F['y']['s'], 'Maire (Lille), ancien député (2007–2012)')

    def test_ministre_sans_naissance(self):
        F = {'an-PA9': {'id': 'an-PA9', 't': 'personne', 'n': 'Pap Ndiaye', 'nom': ['Ndiaye', 'Pap'], 'ministres': [['MINISTERE', 'Éducation', '', 'Ministre', '2022-05-20', '2023-07-20']]}, 'an-PA8': {'id': 'an-PA8', 't': 'personne', 'n': 'Jean Homonyme', 'nom': ['Homonyme', 'Jean'], 'ministres': [['MINISTERE', 'X', '', 'Ministre', '2022-05-20', '2023-07-20']]}, 'g': {'t': 'institution', 'n': 'G'}}; R = []
        construire.gouvernements(F, R, {'gouvernement': {'annexes': {'fonctions': [['Pap', 'Ndiaye', "Ministre de l'éducation", 'g', '2022-05-21', '2023-07-20'], ['Jean', 'Homonyme', 'Ministre', 'g', '1970-01-01', '1971-01-01']], 'presidents': []}}})
        self.assertEqual([r[0] for r in R if r[2] == 'g'], ['an-PA9', 'min-jean-homonyme'])

    def test_questions_presences(self):
        import agenda, json, questions, zipfile
        def zipper(L):
            b = io.BytesIO(); z = zipfile.ZipFile(b, 'w'); [z.writestr(f'json/{i}.json', json.dumps(x)) for i, x in enumerate(L)]; z.close(); return b.getvalue()
        corps = 'M. X attire l’attention de Mme la ministre sur ' + 'la situation des artisans du bâtiment ' * 20
        q = lambda n, a, t: {'question': {'uid': f'QANR5L17QE{n}', 'auteur': {'identite': {'acteurRef': a}}, 'indexationAN': {'rubrique': 'artisanat', 'analyses': {'analyse': 'Aides'}}, 'textesQuestion': {'texteQuestion': {'infoJO': {'dateJO': '2025-03-25'}, 'texte': t}}, 'textesReponse': None, 'minInt': {'abrege': 'Économie'}}}
        D = questions.lire(zipper([q(1, 'PA1', corps), q(2, 'PA2', corps.replace('M. X', 'Mme Y'))])); self.assertEqual(D['PA1'][0][:7], ['QANR5L17QE1', 'QE', '2025-03-25', 'artisanat', 'Aides', 'Économie', 0]); self.assertEqual(D['PA1'][0][7], D['PA2'][0][7]); self.assertTrue(D['PA1'][0][7])
        r = {'reunion': {'@xsi:type': 'reunionCommission_type', 'cycleDeVie': {'etat': 'Confirmé'}, 'participants': {'participantsInternes': {'participantInterne': [{'acteurRef': 'PA1', 'presence': 'présent'}, {'acteurRef': 'PA2', 'presence': 'excusé'}]}}}}
        self.assertEqual(agenda.presences(zipper([r, r])), {'reunions': 2, 'elus': {'PA1': [2, 0, 0], 'PA2': [0, 2, 0]}})


    def test_origine_des_amendements(self):
        import amendements, relier_textes
        dit = lambda t: [o for _, o in amendements.origine(t)]
        self.assertEqual(dit("Il faut agir. Cet amendement a été travaillé avec la FNSEA."), ['la FNSEA'])
        self.assertEqual(dit("Cet amendement est issu d’une proposition de Chambres d’agriculture France."), ['Chambres d’agriculture France'])
        self.assertEqual(dit("Cet amendement, proposé par Jeunes Agriculteurs, vise à aider."), ['Jeunes Agriculteurs'])
        for t in ("Cet amendement a été travaillé avec des associations de terrain.", "Cet amendement est proposé par le Gouvernement.", "Cet amendement a été travaillé avec Mme Fictive.", "Cet amendement est issu d’une proposition de nos collègues du groupe Test.", "Le programme agit en lien avec le HCR.", "Propositions formulées par les Socialistes. Cet amendement vise à aider."): self.assertEqual(dit(t), [], t)
        F = {'siren-781565825': {'t': 'representant', 'n': 'FNSEA'}, 'siren-1': {'t': 'representant', 'n': 'Fédération locale', 'al': ["Fédération Nationale des Syndicats d'Exploitants Agricoles"]}, 'siren-2': {'t': 'representant', 'n': 'Armateurs de Fiction'}}
        lire = relier_textes.lecteur(F, lambda n: n)
        self.assertEqual(lire(["la Fédération nationale des syndicats d'exploitants agricoles (FNSEA)"]), {'FNSEA': None})  # jamais une fédération locale, même si le registre lui donne ce nom
        self.assertEqual(lire(['les Armateurs de Fiction et la CFDT']), {'CFDT': None, 'Armateurs de Fiction': 'siren-2'}); self.assertEqual(lire(['la mobilisation de tous']), {})
        self.assertEqual(relier_textes.lien_amendement('AMANR5L17PO1', '1906A', 'CION_FIN', 'I-CF308'), '17/amendements/1906A/CION_FIN/CF308')

    def test_referendums(self):
        import constit
        x = '<NATURE>REF</NATURE><TITRE>Proclamation des résultats du référendum du 1er mars 2031</TITRE><URL_CC>http://www.conseil-constitutionnel.fr/decision/2031/1REF.htm</URL_CC><CONTENU>Vu. Oui : 1. Proclame : Electeurs inscrits : 1.000.000 Votants : 600 000 Suffrages exprimé : 500.000 OUI : 300.000 NON : 200.000 Fait</CONTENU>'
        self.assertEqual(constit.referendum(x), ['REF', '2031-03-01', 'https://www.conseil-constitutionnel.fr/decision/2031/1REF.htm', [1000000, 600000, 500000, 300000, 200000]])
        with self.assertRaises(ValueError): constit.referendum(x.replace('NON : 200.000', 'NON : 210.000'))  # des voix qui ne s'additionnent pas arrêtent la lecture
        self.assertIsNone(constit.referendum(x.replace('Proclamation des résultats', 'Observations')))
        y = '<NATURE>RIP</NATURE><TITRE>Proposition de loi fictive</TITRE><DATE_DEC>2031-01-02</DATE_DEC><NUMERO>2031-1</NUMERO><SOLUTION>Non conformité</SOLUTION><URL_CC>https://a</URL_CC><CONTENU>Elle a recueilli le soutien de 1 093 030 électeurs</CONTENU>'
        self.assertEqual(constit.referendum(y)[3:], ['2031-1', 'Proposition de loi fictive', 'Non conformité', 1093030])

    def test_conseil_constitutionnel(self):
        import constit, relier_textes
        x = '<NATURE>AN</NATURE><TITRE>A.N., Vienne (1ère circ.), Mme Zoé FICTIVE</TITRE><DATE_DEC>2025-02-14</DATE_DEC><NUMERO>2024-1</NUMERO><SOLUTION>Inéligibilité</SOLUTION><URL_CC>http://www.conseil-constitutionnel.fr/decision/x</URL_CC><CONTENU>Au vu de la situation de Mme Zoé FICTIVE, candidate. Article 1er. Mme Zoé FICTIVE est déclarée inéligible à tout mandat pour une durée d’un an.</CONTENU>'
        d = constit.lire(x); self.assertEqual(d[6:], ['Zoé FICTIVE', 'un an']); self.assertTrue(d[5].startswith('https://')); self.assertIsNone(constit.lire(x.replace('>AN<', '>QPC<')))
        f = lambda lieu, an: {'t': 'personne', 'n': 'Zoé Fictive', 'camp': [[an, 'Législatives', lieu, 0, 0, 0, 0, 0, 0, 'R', '']]}
        self.assertTrue(relier_textes.meme_siege(f('Vienne - 1re circonscription', '2024'), 'vienne', '1', '2025-02-14', 'AN')); self.assertFalse(relier_textes.meme_siege(f('Vienne - 2e circonscription', '2024'), 'vienne', '1', '2025-02-14', 'AN')); self.assertFalse(relier_textes.meme_siege(f('Vienne - 1re circonscription', '2012'), 'vienne', '1', '2025-02-14', 'AN'))

        g = lambda fin: {'t': 'personne', 'n': 'Zoé Fictive', 'mandats': [['Députée', 'Vienne, 1re circonscription', '2024-07-07', fin, None, '17']]}
        self.assertTrue(relier_textes.siege_garde(g(None), '2025-02-14')); self.assertFalse(relier_textes.siege_garde(g('2025-02-14'), '2025-02-14'))  # elle a gardé son siège : la décision vise une homonyme
        self.assertEqual(constit.lire(x.replace('>Inéligibilité<', ">Non lieu à prononcer l'inéligibilité<").replace('Article 1er. Mme Zoé FICTIVE est déclarée inéligible à tout mandat pour une durée d’un an.', 'Décide : Article 1er.- Il n’y a pas lieu, pour le Conseil constitutionnel, de déclarer Mme Zoé FICTIVE inéligible.'))[6:], ['Zoé FICTIVE', None])
        self.assertIsNone(constit.lire(x.replace('Mme Zoé FICTIVE est déclarée inéligible', 'Les opérations électorales sont annulées').replace('>Inéligibilité<', '>Annulation<'))[6])  # une annulation ne nomme personne dans ce qu'elle décide

    def test_subventions(self):
        import associations
        b = 'Programme;SIREN;SIRET;Dénomination;Montant\n163;111111111;x;ASSO TEST;100,50\n101;111111111;x;ASSO TEST;900.0\n163;"NR\nCHORUS";x;SANS NUMERO;50.0\n'.encode()
        self.assertEqual(associations.lire(b)['A'], {'111111111': ['ASSO TEST', 1000, [['101', 900], ['163', 100]], 2]})


    def test_registre_europeen(self):
        import bruxelles, relier_registres
        x = b'<?xml version="1.0"?><r><interestRepresentative><identificationCode>1-2</identificationCode><goals>a&#1;b&#x1F;c&#xd;</goals><name><originalName>Test\x02 SA</originalName></name></interestRepresentative></r>'
        self.assertEqual([bruxelles.organisation(e)[0] for e in bruxelles.elements(x, 'interestRepresentative')], ['Test SA'])
        self.assertEqual(relier_registres.service('Cabinet of Executive Vice-President Zoé Fictive'), 'Cabinet de Zoé Fictive'); self.assertEqual(relier_registres.service('Energy'), 'Énergie'); self.assertEqual(relier_registres.service('Inconnu'), 'Inconnu')
        org = lambda nom, ville: [nom, None, 'Companies & groups', ville, '2010-01-01', None, None, 1, 0]
        F = {'a': {'t': 'representant', 'n': 'Fictive SA', 'ville': 'PARIS'}, 'b': {'t': 'representant', 'n': 'Jumelle', 'ville': 'LYON'}, 'c': {'t': 'organisation', 'n': 'Jumelle SAS', 'ville': 'Lyon'}}
        relier_registres.bruxelles(F, {'bruxelles': {'annexes': {'organisations': {'1': org('Fictive', 'Paris Cedex 08'), '2': org('Fictive', 'Nantes'), '3': org('Jumelle', 'Lyon')}, 'reunions': {}, 'commissaires': {}, 'totaux': [3, 0]}}}, lambda n, o: None)
        self.assertEqual(F['a']['bru'][0], '1'); self.assertNotIn('bru', F['b']); self.assertNotIn('bru', F['c'])  # même nom dans une autre ville, ou deux fiches possibles : rien n'est relié
        G = {'g': {'t': 'representant', 'n': 'Totalfictif SE', 'ville': 'PARIS LA DEFENSE', 'liens': [['Site officiel', 'https://www.totalfictif.com/fr']]}, 'h': {'t': 'representant', 'n': 'Autre', 'liens': [['Site officiel', 'https://autre.fr']]}}
        rec = {'bruxelles': {'annexes': {'organisations': {'9': [*org('Totalfictif', 'Courbevoie'), 'https://totalfictif.com'], '8': [*org('Sans rapport', 'Lille'), 'http://autre.fr']}, 'reunions': {}, 'commissaires': {}, 'totaux': [2, 0]}}}
        relier_registres.bruxelles(G, rec, lambda n, o: None); self.assertEqual(G['g']['bru'][0], '9'); self.assertNotIn('bru', G['h'])  # même site mais aucun mot commun : non relié

    def test_resultats_electoraux(self):
        import relier_registres
        elu = lambda circ, an: {'t': 'personne', 'n': 'Zoé Fictive', 'mandats': [['Députée', f'Vienne, {circ}', f'{an}-07-07', None]]}
        F = {'x': elu('1re circonscription', 2024), 'y': elu('2e circonscription', 2024), 'z': elu('1re circonscription', 2017)}; sorties = {}
        D = {'1': {'Vienne|1': [1000, 600, 500, [['DVG', 'Autre', 'Ana', 220], ['DVD', 'FICTIVE', 'Zoé', 200], ['DIV', 'Tiers', 'Léo', 80]]]}, '2': {'Vienne|1': [1000, 700, 640, [['DVD', 'FICTIVE', 'Zoé', 400], ['DVG', 'Autre', 'Ana', 240]]]}}
        relier_registres.elections(F, {'elections': {'annexes': {'cache': {'X': {'2024': D}, 'S': {}}}}}, sorties.__setitem__)
        self.assertEqual(F['x']['sco'], [['2024', 'DVD', 2, 400, 62.5, 40.0, 30.0, [['DVG', 'Ana Autre', 240, 37.5]], 40.0, 2, 3]]); self.assertNotIn('sco', F['y']); self.assertNotIn('sco', F['z'])
        self.assertEqual(sorties['legislatives.json'][0][8], 160)

    def test_deports(self):
        d = lambda **k: assemblee.deport({'datePublication': '2025-01-02T00:00:00', 'legislature': '17', 'cible': {'referenceTextuelle': k.get('objet', 'Projet de loi test')}, 'explication': k.get('mot')})
        self.assertEqual(d(mot='<p>J’ai travaillé pour cette entreprise</p>')[4:6], ['J’ai travaillé pour cette entreprise', 0])
        for m in ('Mon épouse y travaille', 'Je suis en arrêt maladie'): self.assertEqual(d(mot=m)[4:6], [None, 1])
        self.assertEqual(d(objet='Entreprise de mon mari')[5], 1); self.assertNotIn('mari', d(objet='Entreprise de mon mari')[1] or '')

    def test_nom_anglais(self):
        import lisible
        D = {'american': 'américain', 'commerce': 'commerce', 'defense': 'défense'}
        self.assertEqual(lisible.lisible('AMERICAN CHAMBER OF COMMERCE IN FRANCE', D), 'American Chamber of Commerce in France'); self.assertEqual(lisible.lisible('AGENCE DE DEFENSE', D), 'Agence de Défense')

    def test_medias_possedes(self):
        import relier_registres
        F = {'p': {'t': 'proprietaire', 'n': 'P'}, 's': {'t': 'organisation', 'n': 'S'}, 'm': {'t': 'media', 'n': 'M'}, 'n': {'t': 'media', 'n': 'N'}}
        self.assertEqual(relier_registres.medias_possedes(F, [['p', 'propriete', 's'], ['s', 'propriete', 'm'], ['m', 'propriete', 's'], ['p', 'client', 'n']]), {'p': [['m', 'M']]})

    def test_argent_europeen(self):
        import argent_ue
        self.assertTrue(argent_ue.luhn('542051180')); self.assertFalse(argent_ue.luhn('542051181'))
        self.assertEqual(argent_ue.siren('FR43775685019', ''), '775685019'); self.assertEqual(argent_ue.siren('', '775685019'), '775685019'); self.assertIsNone(argent_ue.siren('BE0672423992', '123456789'))
        T = ['Name of beneficiary', 'Main registration number of beneficiary', 'VAT number of beneficiary', 'Beneficiary country', 'Beneficiary’s contracted amount (EUR)', 'Subject of grant or contract', 'Responsible department', 'Programme name', 'Beneficiary type']
        L = [T, ['LABO FICTIF', '775685019', 'FR43775685019', 'France', '1000.4', '101218811 - PROJET TEST', 'X - Service', '1.0.11 - Horizon Europe', 'Private Companies'], ['LABO FICTIF', '775685019', '', 'France', '500', 'AUTRE', '', '1.0.11 - Horizon Europe', 'Private Companies'],
             ['ZOE FICTIVE', '', '', 'France', '90000', 'EXPERT', '', '', 'Natural persons'], ['AILLEURS', '775685019', '', 'Belgium', '7', '', '', '', '']]
        x = argent_ue.annee(iter(L)); self.assertEqual((x['tot'], x['sans'], x['n']), (91500, 90000, 3)); self.assertEqual(list(x['S']), ['775685019'])  # une personne physique compte dans le total, jamais dans la liste
        self.assertEqual(x['S']['775685019'][2:4], [1500, 2]); self.assertEqual(x['S']['775685019'][4][0][1], 'PROJET TEST')
        import relier_argent; self.assertEqual(relier_argent.PROG('1.0.11 - Horizon Europe'), 'Horizon Europe')

    def test_emissions(self):
        import climat, relier_argent
        l = {'siren_principal': 542051180, 'raison_sociale': 'Fictive', 'annee_de_reporting': 2024, 'date_de_publication': '2025-01-02', 'emissions_publication_p11': 10, 'emissions_publication_p12': 5, 'emissions_publication_p21': 3}
        A = climat.ranger([l, {**l, 'date_de_publication': '2025-06-01', 'emissions_publication_p11': 20}, {**l, 'annee_de_reporting': 2020, 'emissions_publication_p11': None, 'emissions_publication_p12': None, 'emissions_publication_p21': None}])
        self.assertEqual(A['542051180'][3], [[2024, 25, 3, None, '2025-06-01']])  # le dernier bilan publié d'une année remplace les autres
        self.assertEqual([b[0] for b in relier_argent.bilans('X', 'Logiciels', [[2024, 910346734, 1, 1, ''], [2021, 0, 264, 11298, '']])], [2021])  # kilos au lieu de tonnes
        self.assertEqual(relier_argent.bilans('X', 'Logiciels', [[2024, 2e6, 1, 1, '']])[0][4], 1); self.assertEqual(relier_argent.bilans('X', 'Production de ciment', [[2024, 2e6, 1, 1, '']])[0][4], 0)

    def test_communes(self):
        import communes, relier_argent
        self.assertEqual(communes.insee('014', '258'), ('14', '14258')); self.assertEqual(communes.insee('02A', '001'), ('2A', '2A001')); self.assertEqual(communes.insee('101', '101'), ('971', '97101'))
        champs = ['an', 'dep', 'icom', 'inom', 'pop1', 'nomsst1', 'nomsst2', 'dette'] + [x + p for p in communes.POSTES for x in 'fm']
        t = ';'.join(champs) + '\n' + ';'.join(['2025', '014', '258', 'FALAISE', '7976', 'communes test', 'groupe', '1858.2'] + ['10.4', '20.6'] * 8) + '\n'; A = communes.lire(t)
        self.assertEqual(A['2025']['14']['14258'][3:], [1858, [[10, 21]] * 8]); S = {}
        rec = {'communes': {'annexes': {'cache': {'A': A}}}, 'ccomptes': {'annexes': {'cache': {'L': {'/fr/publications/a': ['2026-01-01', 'Chambre', 'Commune de Falaise (Calvados)', '/fr/publications/a', ''], '/fr/publications/b': ['2026-01-01', 'Chambre', 'Commune de Falaise (Ardennes)', '/fr/publications/b', '']}}}}}
        relier_argent.rapports_et_communes({}, rec, {'locaux.json': {'deps': [['14', 'Calvados'], ['08', 'Ardennes']]}}, S.__setitem__)
        self.assertEqual(S['communes/14.json']['14258'][6], [['2026-01-01', 'Commune de Falaise (Calvados)', 'a']])  # même nom dans un autre département : non rattaché

    def test_operateurs(self):
        import operateurs
        l = lambda m, v: {'operateur': 'CNRS', 'mission': m, 'ministere': 'M', 'plf_n_cp_scsp_32': v}
        self.assertEqual(operateurs.principale([l('Outre-mer', 10), l('Recherche', 3000)]), {'CNRS': ['Recherche', 'M']})  # la mission qui paie le plus, pas la première lue

    def test_rapports(self):
        import ccomptes
        t = '<ul><li class="search-result">\n<a href="/fr/publications/essai">\n<h2 class="title"> L&#039;essai (Jura) </h2></a><div class="result-date"><p><span class="title-hover w" > CRC BRETAGNE </span></p><span class="text-thematic"><a href="/publications?f%5B1%5D=thematic%3A17181"><div>Environnement</div></a></span><time class="d" datetime="2026-12-22">22.12</time></div></li></ul>'
        self.assertEqual(ccomptes.lire(t), [['2026-12-22', 'Chambre régionale Bretagne', "L'essai (Jura)", '/fr/publications/essai', 'Environnement']])

    def test_accords(self):
        import relier_argent
        F = {'g1': {'n': 'Un'}, 'g2': {'n': 'Deux'}, 'g3': {'n': 'Non inscrit'}}; S = {}
        V = {'17': {'scrutins': [[1, '2025-01-01', 'l’ensemble du projet'], [2, '2025-01-02', 'un amendement'], [3, '2025-01-03', 'la motion de censure déposée']], 'groupes': [[['g1', 'p', 1], ['g2', 'c', 1], ['g3', 'p', 1]], [['g1', 'p', 1], ['g2', 'p', 1], ['g3', '.', 0]], [['g1', 'p', 1], ['g2', 'p', 1], ['g3', '.', 0]]]}}
        relier_argent.accords(F, V, [[17, 'Texte', 0, '2025-01-01', [[1, '2025-01-01', 1, 1, 1, 0]]]], S.__setitem__); X = S['votes/accords.json']['17']
        self.assertEqual([g[1] for g in X['g']], ['Deux', 'Un']); self.assertEqual(X['n'], 2); self.assertEqual(len(X['M']), 1); self.assertEqual(sorted(X['M'][0][2:4]), [1, 2]); self.assertEqual(X['M'][0][4:6], [0, 1])  # la motion de censure n'est pas comptée


    def test_partis(self):
        import relier_partis as M
        n = 60; S = [[i + 1, '2024-07-01' if i < 30 else '2025-01-01', 'un amendement' if i else 'la motion de censure'] for i in range(n)]
        F = {'g1': {'n': 'Rassemblement National'}, 'g2': {'n': 'Socialistes et apparentés'}, 'g3': {'n': 'Non inscrit'}}; G = [[['g1', 'p', 9], ['g2', 'c', 9], ['g3', 'p', 2]]] * n
        x = M.rubans(F, [], {'17': {'scrutins': S, 'groupes': G, 'votes': {}}})['17']; self.assertEqual(set(x['P']), {'rn', 'ps'}); self.assertEqual(x['P']['rn'][:3], '-pp'); self.assertEqual(x['ans'], [['2024', 0], ['2025', 30]])
        R = [(f'd{i}', 'rattachement', 'an-rattachement-front-national', '2024-09-01', None, '', '') for i in range(6)]; V = {f'd{i}': ('P' if i < 4 else 'c') * n for i in range(6)}; F.pop('g1')
        x = M.rubans(F, R, {'15': {'scrutins': S, 'groupes': [[g for g in L if g[0] != 'g1'] for L in G], 'votes': V}})['15']; self.assertEqual((x['P']['rn'][:3], x['s']), ('-pp', {'rn': 6}))  # sans groupe : majorité des députés rattachés
        self.assertNotIn('rn', M.rubans(F, R[:3], {'15': {'scrutins': S, 'groupes': [[g for g in L if g[0] != 'g1'] for L in G], 'votes': V}})['15']['P'])  # trois députés ne suffisent pas
        self.assertEqual(M.majorite(__import__('collections').Counter({'p': 2, 'c': 2})), '.')

    def test_logement_social(self):
        import logement_social as M
        e = 'code_insee;commune;nombre_LLS;taux_SRU;taux_cible;deficitaire;carencee;exemptee;prelevement_net'
        A = M.lire(e + '\n1004;Un;1 250;18,42%;25%;1;0;0;12 500,40 €\n01005;Deux;;NC;25%;;;;\n')
        self.assertEqual(A, {'01004': [18.42, 25.0, 1250, 1, 0, 0, 12500]})  # sans taux, la commune est écartée
        self.assertRaises(ValueError, M.lire, 'code_insee;autre\n1;2')  # une colonne disparue arrête la collecte

    def test_probite(self):
        import probite as M
        l = lambda vue, **k: {'vue': vue, 'periode_reference': '2021-2025', 'annee_reference': '2025', **k}
        J = M.decisions([l('total_annee', nombre_affaires=10), l('total_periode', nombre_affaires=50), l('infractions_annee_libelle', libelle_afa='Corruption', nombre_affaires=None)])
        self.assertEqual((J['ans'], J['total'], J['types']), ({'2025': 10}, 50, [['Corruption', '2025', None]]))  # un nombre masqué par la source reste masqué
        self.assertEqual(M.police([{'famille_natinf': 'Corruption', 'annee': '2024', 'nombre_infraction': 3}, {'famille_natinf': 'Corruption', 'annee': '2023', 'nombre_infraction': None}]), {'Corruption': {'2024': 3}})

    def test_casier(self):
        import casier as M
        c = lambda a, parti='Grand parti', j='Délit', t=('Fraude et affaires',): {'annee': a, 'parti': parti, 'juridiction': j, 'categories': list(t)}
        P = [{'nom': f'Personne {i}', 'condamnations': [c(2001 + i)]} for i in range(5)] + [{'nom': 'Nom à ne pas garder', 'condamnations': [c(2010, 'Petit parti')] * 9}, {'nom': 'Ancien', 'condamnations': [c(1995)]}, {'nom': 'Autre', 'condamnations': [c(2003, None, None)]}]
        X = M.compter(P); self.assertEqual((X['total'], X['personnes'], X['partis'], X['autres'], X['penal']), (15, 7, [['Grand parti', 5, 5]], [2, 10], 14))
        self.assertEqual((X['ans']['2000'], X['ans']['2010'], len(X['ans'])), (0, 9, 11))
        t = json.dumps(X, ensure_ascii=False)
        self.assertFalse(any(p['nom'] in t for p in P) or 'Petit parti' in t)  # neuf condamnations d'une seule personne : on pourrait la reconnaître

    def test_collectivites(self):
        import collectivites as M, relier_france
        l = lambda a, m, x=2025: {'exer': str(x), 'dep_code': '14', 'dep_name': 'Calvados', 'siren': '1', 'agregat': a, 'montant': m, 'ptot': 100}
        X = M.ranger([l('Encours de dette', 500.4), l('Encours de dette', 100, 2024), l('Allocations RSA', 50)], 'dep'); self.assertEqual(X['14'][2]['2025'], [100, {'4': 500, '5': 50}]); S = {}
        relier_france.france({'collectivites': {'annexes': {'cache': {'X': {'dep': X}}}}}, S.__setitem__); L = S['collectivites.json']['dep']
        self.assertEqual((L['an'], L['L'][0][3][4], L['L'][0][4], L['moy'][0]), ('2025', 5, [['2024', 1], ['2025', 5]], None))

    def test_insee(self):
        import insee
        b = '<Series IDBANK="010777608" TITLE_FR="Dette"><Obs TIME_PERIOD="2026-Q1" OBS_VALUE="115.1"/><Obs TIME_PERIOD="2025-Q4" OBS_VALUE="114.0"/><Obs TIME_PERIOD="1950-Q1" OBS_VALUE="NaN"/></Series>'
        self.assertEqual(insee.lire(b), {'dette': ['Dette', [['2025-Q4', 114.0], ['2026-Q1', 115.1]]]})

    def test_eau(self):
        import eau as M
        self.assertEqual([M.depasse(*x) for x in (('0,12', '<=0,1 µg/L'), ('0,1', '<=0,1 µg/L'), ('9.5', '>=6,5 et <=9 unité pH'), ('5', '>=6,5 et <=9 unité pH'), ('<0,1', '<=0,1 µg/L'), ('3', ''))], [True, False, True, True, False, False])
        b = io.BytesIO()
        with zipfile.ZipFile(b, 'w') as z:
            z.writestr('DIS_PLV_2025.txt', 'cdreseau,referenceprel,dateprel,plvconformitebacterio,plvconformitechimique\nR1,A,2025-03-01,C,N\nR1,B,2025-04-01,C,C\nR2,D,2025-02-01,N,C\n')
            z.writestr('DIS_RESULT_2025.txt', 'cddept,referenceprel,libminparametre,limitequal,valtraduite\n01,A,Atrazine,"<=0,1 µg/L",0.3\n01,A,Nitrates,<=50 mg/L,20\n01,B,Atrazine,"<=0,1 µg/L",0.3\n')
            z.writestr('DIS_COM_UDI_2025.txt', 'inseecommune,cdreseau\n01001,R1\n01002,R1\n01002,R2\n01003,R9\n')
        A, der = M.annee(zipfile.ZipFile(b)); self.assertEqual((A, der), ({'01001': [2, 0, 1, [('Atrazine', 1)], 1], '01002': [3, 1, 1, [('Atrazine', 1)], 2]}, '2025-04-01'))  # une commune sans contrôle n'a pas de ligne

    def test_delinquance(self):
        import delinquance as M
        A, I, ans = M.communes(io.StringIO('"CODGEO_2025";"annee";"indicateur";"nombre";"est_diffuse"\n01001;2024;Vols;3;diff\n01001;2025;Vols;NA;ndiff\n01002;2025;Vols;7;diff\n'))
        self.assertEqual((dict(A), I, ans), ({'01001': {0: [[2024, 3]]}, '01002': {0: [[2025, 7]]}}, ['Vols'], ['2024', '2025']))  # un nombre caché par la source n'est jamais estimé
        self.assertEqual(M.departements('Code_departement;annee;indicateur;nombre;taux_pour_mille;insee_pop\n01;2025;Vols;7;0,5;14000\n'), {'01': {'Vols': {'2025': [7, .5, 14000]}}})

    def test_vote_commune(self):
        import vote_commune as M
        self.assertEqual([M.insee(*x) for x in (('01', '4'), ('ZA', '105'), ('2A', '004'), ('ZD', '411'))], ['01004', '97105', '2A004', '97411'])

    def test_voisins(self):
        import voisins as M
        x = {'id': ['age', 'geo', 'time'], 'size': [2, 2, 2], 'value': {'4': 1.5, '5': 2, '7': 3}, 'dimension': {'age': {'category': {'index': {'Y1': 0, 'TOTAL': 1}}}, 'geo': {'category': {'index': {'DE': 0, 'FR': 1}}}, 'time': {'category': {'index': {'2024': 0, '2025': 1}}}}}
        self.assertEqual(M.valeurs(x), {'DE': {'2024': 1.5, '2025': 2}, 'FR': {'2025': 3}}); x['dimension']['age']['category']['index'] = {'Y1': 0, 'Y2': 1}
        self.assertRaises(ValueError, M.valeurs, x)  # une dimension ambiguë arrête la lecture

    def test_elus_de_la_commune(self):
        import relier_communes as M
        f = lambda n, m, actif=1: {'t': 'personne', 'n': n, 'actif': actif, 'fac': 'Groupe', 'mandats': m}
        F = {'a': f('Zoé', [['Députée', 'Réunion, 2e circonscription', '2024-07-07', None]]), 'b': f('Yves', [['Député', 'Nord, 1re circonscription', '2017-06-01', '2022-06-01']]), 'c': f('Xavier', [['Sénateur', 'Nord', '2020-10-01', None]]), 'd': f('Wanda', [['Sénatrice', 'Nord', '2020-10-01', None]], 0)}
        D, S = M.elus(F, [('59', 'Nord'), ('974', 'La Réunion')]); self.assertEqual(({k: dict(v) for k, v in D.items()}, S), ({'974': {'2': [['a', 'Zoé', 'Groupe']]}}, {'59': [['c', 'Xavier', 'Groupe']]}))  # un mandat terminé ne compte pas

    def test_lobbying_par_sujet(self):
        import relier_lobbying as M
        act = {'o1': [['2025', 'Réforme des retraites', [0], [0], [], [], []]] * 40, 'o2': [['2024', 'Autre chose', [0], [1], [], [], []]]}; F = {i: {'n': i} for i in act}; S = {}
        M.sujets(F, {'lobbying': {'annexes': {'activites': act, 'dico': {'domaines': ['Travail'], 'publics': ['Député ; sénateur', 'Membre du Gouvernement']}}}}, S.__setitem__)
        self.assertEqual([x[:4] for x in S['lobbying-sujets.json']['sujets']], [['retraites', 'Retraites', 40, 1]]); X = S['lobbying/retraites.json']
        self.assertEqual((X['cibles'], X['ans'], len(X['der'])), ([['Députés et sénateurs', 40]], [('2025', 40)], 1))  # la même action répétée n'est citée qu'une fois

    def test_mots_des_sujets(self):
        import relier_lobbying as M, re
        R = {k: re.compile(m) for k, _, m in M.SUJETS}; ou = lambda t: sorted(k for k in R if R[k].search(commun.norm(t)))
        self.assertEqual([ou(t) for t in ('Interdire les néonicotinoïdes', 'Retraitement des déchets', 'Déployer la fibre', 'Télésurveillance médicale', 'Essais cliniques', 'Sachets de nicotine', 'Réforme des retraites', 'Encadrement des loyers', 'Investissements étrangers en France', 'Accueil des étrangers en France')],
                         [['pesticides'], [], [], [], [], ['tabac'], ['retraites'], ['logement'], [], ['immigration']])  # un mot contenu dans un autre ne classe pas l'action

    def test_memes_noms(self):
        F = {'a': {'n': 'Bayer SAS'}, 'b': {'n': 'Même nom'}}
        self.assertEqual(construire.memes_noms({'L': [['a', 'BAYER SAS', 3], ('Autre', 'b', 'Même nom'), ['a', 'FNEDT']]}, {'a': 'BAYER SAS', 'b': 'Même nom'}, F), {'L': [['a', 'Bayer SAS', 3], ['Autre', 'b', 'Même nom'], ['a', 'FNEDT']]})

    def test_vie_locale(self):
        import vie_locale as M
        S, an = M.services([{'GEO': '14258', 'GEO_OBJECT': 'COM', 'FACILITY_TYPE': 'D265', 'BPE_MEASURE': 'FACILITIES', 'OBS_VALUE': '14', 'TIME_PERIOD': '2025'}, {'GEO': 'X1', 'GEO_OBJECT': 'ARR', 'FACILITY_TYPE': 'D265', 'BPE_MEASURE': 'FACILITIES', 'OBS_VALUE': '99', 'TIME_PERIOD': '2025'}])
        self.assertEqual((dict(S), an), ({'com:14258': [14] + [0] * (len(M.SERVICES) - 1)}, '2025'))
        P, an = M.habitants([{'GEO': '14', 'GEO_OBJECT': 'DEP', 'POPREF_MEASURE': m, 'TIME_PERIOD': a, 'OBS_VALUE': v} for m, a, v in (('PSDC', '1968', '5'), ('PMUN', '2015', '7'), ('PMUN', '2025', '8'))]); self.assertEqual((P, an), ({'dep:14': [5, None, 7, 8]}, '2025'))
        e = 'code_geo,echelle_geo,nb_ventes_whole_appartement,med_prix_m2_whole_appartement,nb_ventes_whole_maison,med_prix_m2_whole_maison\n'
        self.assertEqual(M.prix(e + '14258,commune,239,1809.4,,\n14258000,section,9,9,9,9\n01001,commune,,,,\n'), {'com:14258': [239, 1809, 0, 0]})

    def test_ecoles(self):
        import ecoles as M
        E = [{'numero_ecole': 'E1', 'code_commune_insee': '14700', 'denomination_principale': 'ECOLE PRIMAIRE', 'patronyme': '-', 'secteur': 'PUBLIC', 'rep': '1', 'rep_plus': '0', 'nombre_total_classes': 4, 'nombre_total_eleves': 90}]
        C = [{'uai': 'C1', 'nom_de_l_etablissement': 'COLLEGE X', 'secteur': 'PR', 'taux_de_reussite_g': 88, 'va_du_taux_de_reussite_g': '-1'}, {'uai': 'C2', 'nom_de_l_etablissement': 'SANS LIEU', 'secteur': 'PU', 'taux_de_reussite_g': 80, 'va_du_taux_de_reussite_g': 0}]
        L = [{'uai': 'L1', 'libelle_uai': 'LYCEE Y', 'secteur': 'public', 'code_commune': '14258', 'taux_reu_total': 96, 'va_reu_total': 1}]
        X = M.assembler({'C1': ['Collège X', '14258'], 'E1': ['École X', '14258']}, E, [{'numero_ecole': 'E1', 'nombre_total_eleves': 100}], {'E1': 99.5}, C, {'C1': 110.3}, L, [], {})
        self.assertEqual(X, {'14258': [[0, 'École X', 0, 1, 90, 100, 4, 99.5, None, None], [1, 'Collège X', 1, 0, None, None, None, 110.3, [88.0, -1.0], None], [2, 'LYCEE Y', 0, 0, None, None, None, None, [96.0, 1.0], None]]})  # un collège dont la commune est inconnue n'est pas placé au hasard ; le code postal du jeu des écoles n'est pas un code de commune

    def test_cedh(self):
        import cedh as M
        self.assertEqual(M.articles('6;6-1;14+8;P1-1;P1-1-1'), ['6', '14', 'P1-1'])
        x = lambda i, l, v='', n='': {'respondent': 'FRA', 'ecli': 'E1', 'kpdate': '2026-01-02T00:00', 'languageisocode': l, 'itemid': i, 'violation': v, 'nonviolation': n, 'importance': '3', 'appno': '1/20;2/20', 'docname': 'AFFAIRE DUPONT'}
        self.assertEqual(M.reunir([x('b', 'ENG', '6', '8;6'), x('a', 'FRE'), {**x('c', 'FRE'), 'respondent': 'ITA'}]), [['2026-01-02', ['6'], ['8'], 3, 'a', '1/20']])  # deux langues, un seul arrêt ; aucun nom de requérant

    def test_patrimoine(self):
        import patrimoine as M
        T = M.lire('<d><immeubleDto><items><items><valeurVenale>200 000</valeurVenale><adresse>12 rue X</adresse></items></items></immeubleDto><passifDto><items><items><restantDu>50000,4</restantDu></items></items></passifDto><conjointDto><items><items><nom>Y</nom></items></items></conjointDto></d>')
        self.assertEqual(T, {'immobilier': [1, 200000], 'comptes': [0, 0], 'placements': [0, 0], 'divers': [0, 0], 'dettes': [1, 50000]})  # des totaux, jamais une adresse ni un proche

    def test_application_des_lois(self):
        import application_lois as M
        loi = {'Identifiant Légifrance de la loi': 'J1', 'Date de publication de la loi': '2026-01-01', 'Titre de la loi': 'LOI X', 'Présidence': 'P', "Libellé de la commission de l'Assemblée saisie au fond": 'C', 'Chemin Assemblée du dossier législatif': 'x'}
        champs = {k: '' for k in ('Articles', 'Objet', 'Base légale', 'Objectif initial de publication, observations', "Délai d'application (en jours)")}
        m = lambda e, j='': {**champs, 'Identifiant loi': 'J1', 'État': e, "Délai d'application (en jours)": j, 'Objet': 'Décret'}
        try: L = M.assembler([loi], [m('appliqué', '90'), m("en attente d'application"), m('sans objet')])
        except KeyError as e: self.fail(f'champ de la source absent du test : {e}')
        self.assertEqual((L[0][3:6], len(L[0][9])), ([2, 1, 90], 1))  # une mesure sans objet n'est ni attendue ni prise
        self.assertRaises(ValueError, M.assembler, [loi], [m('état nouveau')])

    def test_niches(self):
        import niches as M
        x = lambda c, v: {'code_depense': c, 'libelle': 'N' + c, 'impot_si_depense_fiscale': 'TVA', 'plf_2026_cp_ou_prevision_2026_si_depense_fiscale': v}
        self.assertEqual([(g[0], g[6]) for g in M.lire([x('1', 80), x('2', 500), x('1', 20), x('3', None)])], [('2', 500), ('1', 100), ('3', None)])

    def test_portrait_et_reponses(self):
        import relier_vie as M
        self.assertEqual(M.annees([['Députée', '', '2002-06-19', '2012-06-19'], ['Sénatrice', '', '2010-01-01', None], ['Maire', '', '1980-01-01', None]], '2022-06-19'), (20.0, '2002'))  # périodes qui se chevauchent comptées une fois, mandat local exclu
        self.assertEqual([M.metier(x) for x in ('Avocat', 'Agricultrice', 'Professeur des écoles', '', 'Ingénieure')], ['Professions libérales', 'Agriculteurs', 'Enseignants et chercheurs', 'Sans profession ou non déclarée', 'Cadres et ingénieurs'])
        q = lambda pose, rep='', clos='': ['1', 'a', pose, '', '', 'Santé', 'oui' if rep else '', '', '', rep, clos]
        L = [q('2026-01-01', '2026-03-02')] * 30 + [q('2026-01-01')] * 20 + [q('2026-12-01')] * 10 + [q('2026-01-01', '', 'Fin de mandat')] * 9
        self.assertEqual(M.reponses({'questions': {'annexes': {'cache': {'17ecrites-v3': {'x': L}}}}}, '2026-12-25'), [['Santé', 60, 30, 60, 20]])  # une question retirée n'est pas comptée, une question récente n'est pas en retard
        self.assertEqual([M.ville(c) for c in ('75112', '69383', '13201', '14258')], ['75056', '69123', '13055', '14258'])

    def test_nouveautes(self):
        import relier_vie as M
        S = {}; V = {'17': {'scrutins': [[9, '2026-12-14', "la motion de censure déposée par M. X", 0, 125, 0, 0], [8, '2026-12-13', "l'ensemble du projet de loi", 1, 9, 0, 0], [7, '2026-10-01', 'la motion de censure ancienne', 1, 300, 0, 0]]}}
        M.nouveau({'dossier-a': {'n': 'Passé : titre entier'}}, {}, V, {'lignes': []}, [['2027', 'affaire', 'Tard', '', ''], ['2027-02', 'affaire', 'Février', '', ''], ['2027-01-03', 'affaire', 'Janvier', '', ''], ['2026-12-20', 'affaire', 'Passé', '', '#/fiche/dossier-a']], '2026-12-25', S.__setitem__); X = S['nouveau.json']
        self.assertEqual([x[3:] for x in X['censure']], [[0, 125]])  # le résultat vient du registre, pas du nombre de voix
        self.assertEqual([e[2] for e in X['venir']], ['Janvier', 'Février', 'Tard']); self.assertEqual([e[2] for e in X['affaires']], ['Passé : titre entier'])  # une date imprécise passe après les autres

    def test_tableur_et_prisons(self):
        import prisons as M
        def feuille(L): return '<worksheet><sheetData>' + ''.join('<row r="%d">%s</row>' % (i + 1, ''.join(f'<c r="{chr(65 + j)}{i + 1}" t="inlineStr"><is><t>{c}</t></is></c>' if not isinstance(c, int) else f'<c r="{chr(65 + j)}{i + 1}"><v>{c}</v></c>' for j, c in enumerate(l) if c != '')) for i, l in enumerate(L)) + '</sheetData></worksheet>'
        F = {'T1': [['Tableau 1 : total'], ['Date', 'Prévenus', 'Condamnés', 'Sous-Total'], ['01/07/2026', 20, 60, 80], ['01/10/2026', 25, 65, 90]], 'T4': [['Tableau 4 : nationalité'], ['Statut', 'Date', 'Français', 'Étrangers', 'Total'], ['Détenus', '01/10/2026', 70, 20, 90], ['Non détenus', '01/10/2026', 5, 1, 6], ['Détenus', '01/07/2026', 60, 20, 80]],
             'T7': [['Tableau 7 : peines'], ['Statut', 'Date', 'Un an', 'Dix ans'], ['Condamnés détenus', '01/10/2026', 40, 25]], 'T9': [['Tableau 9 : infractions'], ['Statut', 'Date', 'Vol', 'Viol'], ['Condamnés détenus', '01/10/2026', 30, 35], ['Condamnés non détenus', '01/10/2026', 3, 3]]}
        b = io.BytesIO()
        with zipfile.ZipFile(b, 'w') as z:
            z.writestr('xl/workbook.xml', '<sheets>' + ''.join(f'<sheet name="{n}" sheetId="{i}" r:id="rId{i}"/>' for i, n in enumerate(F)) + '</sheets>'); z.writestr('xl/_rels/workbook.xml.rels', ''.join(f'<Relationship Id="rId{i}" Type="x" Target="worksheets/{n}.xml"/>' for i, n in enumerate(F)))
            for n, L in F.items(): z.writestr(f'xl/worksheets/{n}.xml', feuille(L))
        X = M.lire(b.getvalue()); self.assertEqual(X['total'], [['2026-07-01', 80, 20, 60], ['2026-10-01', 90, 25, 65]]); self.assertEqual(X['nations'], ['2026-10-01', [['Français', 70], ['Étrangers', 20]]]); self.assertEqual(X['infractions'][1], [['Vol', 30], ['Viol', 35]])

    def test_acces_aux_soins(self):
        import medecins as M
        L = [{'annee': a, 'nom_mat': 'CH TEST', 'type': '2', 'fi_et': '1', 'com': '14258', 'nomcom': 'Falaise', 'acctot': n} for a, n in (('2013', 400), ('2015', 380))]
        self.assertEqual(M.maternites(L)[0][2:], ['14258', 2, 2013, 2015, 380]); self.assertEqual([M.nombre(x) for x in ('3.456', 'NS')], [3.46, None])

    def test_taxe_fonciere(self):
        import impots_locaux as M
        C, M2 = M.lire('exercice;insee_com;mpoid;e12vote;e32vote;taux_global_tfb;taux_plein_teom;h12vote;thsurtaxrstau\n2025;14001;300;40;5;45;10;12;\n2025;14002;100;20;5;25;;;\n')
        self.assertEqual(C['14001']['2025'], [45, 40, 5, 10, 12, None]); self.assertEqual((M2['2025']['14'], M2['2025']['fr']), (40.0, 40.0))  # moyenne pondérée par la population

    def test_police_municipale(self):
        import proximite as M
        P, t = M.police([['Titre'], ['Code', 'Nom des communes', 'Habitants', 'Nombre d’agents de police municipale', 'ASVP', 'Gardes'], ['14', 'FALAISE (ville)', '8000', '3', '1', ''], ['TOTAL NATIONAL', '', '', '28846', '7776', '614']])
        self.assertEqual((P, t), ({('14', 'falaise'): [3, 1, 0]}, [28846, 7776, 614]))

    def test_acpr(self):
        import acpr as M
        h = lambda qui: f'<h1>Titre</h1><p>Par une décision du 12 mars 2024, la Commission des sanctions a prononcé à l’encontre de {qui}, un blâme et une sanction pécuniaire de 2,5 millions d’euros.</p><p>Cette décision sanctionne des manquements graves dans la lutte contre le blanchiment.</p>'
        self.assertEqual(M.lire(h('la société Banque Test'))[:4], ['2024-03-12', 'Banque Test', 'un blâme', 2500000]); self.assertIsNone(M.lire(h('M. X')))  # un particulier n'est jamais repris

    def test_montants_en_lettres(self):
        import acpr as M
        for t, n in (('vingt millions d’euros', 20000000), ('quatre cent mille euros', 400000), ('2,5 millions d’euros', 2500000), ('100 000 euros', 100000), ('un million deux cent mille euros', 1200000), ('soixante-quinze mille euros', 75000), ('quatre-vingt-dix mille euros', 90000), ('un montant non précisé en euros', None)): self.assertEqual(M.montant(f'a prononcé un blâme et une sanction pécuniaire de {t} à l’encontre de'), n)

    def test_votes_passes(self):
        import votes_passes as M
        self.assertEqual([M.liste('2024', x) for x in ('LA FRANCE FIERE, MENEE PAR QUELQU’UN ET SOUTENUE PAR UN AUTRE', 'REVEIL EUR', 'PARTI INCONNU')], ['Reconquête', 'Parti socialiste, Place publique', 'PARTI INCONNU'])

    def test_sages(self):
        import sages as M
        a = lambda n, p, f, d, i: f'<article{i} class="node node--type-membre"><a href="/membres/x"><article class="media"></article><div class="title" data-nom="{n}" data-prenom="{p}">{p} {n}</div><div class="field field--name-field-texte-fonction">{f}</div><div class="field field--name-field-texte-nomination">{d}</div></a></article>'
        L = M.lire(a('FICTIF', 'Paul', 'En fonction du 11 mars 1992 au 11 mars 2001', 'Nommé le 25 février 1992 par le Président de la République', ' data-date-prise-fonction="1992-03-11"') + a('D&#039;ESSAI', 'Zoé', 'En fonction depuis le 1er mars 2022', 'Membre de droit', ''))
        for t, d, par in (('Nommée le 31 août 2010 et renommée le 12 février 2013 par le Président de l\'Assemblée Nationale', '2010-08-31', 'Président de l’Assemblée nationale'), ('Nommé le mars 1965 par le Président de la République', None, 'Président de la République'), ('Nommé membre le 22 Février 1995 par le président du Sénat', '1995-02-22', 'Président du Sénat')):
            x = M.lire(a('X', 'Y', 'En fonction du 1 mars 2010 au 1 mars 2019', t, ''))[0]; self.assertEqual((x[3], x[4]), (d, par))
        x = M.lire(a('X', 'Y', 'En fonction de mai 1981 au 2 décembre 2020', 'Membre de droit en tant qu’ancien Président de la République', ''))[0]; self.assertEqual((x[1], x[2], x[4]), (None, '2020-12-02', 'Membre de droit'))
        self.assertEqual(L[0][:5], ['Paul Fictif', '1992-03-11', '2001-03-11', '1992-02-25', 'Président de la République']); self.assertEqual((L[1][1], L[1][2], L[1][4]), ('2022-03-01', None, 'Membre de droit'))

    def test_nominations(self):
        import nominations as M, tempfile
        a = lambda cid, t, c: f'<ARTICLE><CONTEXTE><TEXTE cid="{cid}" date_publi="2026-12-20"><TITRE_TXT debut="x">{t}</TITRE_TXT></TEXTE></CONTEXTE><BLOC_TEXTUEL><CONTENU>{c}</CONTENU></BLOC_TEXTUEL></ARTICLE>'.encode()
        C, D = {}, {}
        for x in (a('J1', 'Arrêté du 18 décembre 2026 portant nomination au cabinet du ministre des essais', '<p>Mme Zoé Fictive est nommée conseillère énergie au cabinet du ministre des essais.</p>'), a('J2', 'Décret du 18 décembre 2026 portant nomination du préfet du Test - M. FICTIF (Paul)', '<p>Par décret du Président de la République en date du 18 décembre 2026, M. Paul FICTIF est nommé préfet du Test.</p>'), a('J3', 'Décret du 18 décembre 2026 portant nomination dans l’armée active', '<p>M. Autre Fictif est nommé.</p>')): M.trier(x, C, D)
        self.assertEqual(C, {'J1': ['2026-12-20', 'Cabinet du ministre des essais', [[1, 'Zoé Fictive', 'conseillère énergie']]]}); self.assertEqual(D, {'J2': ['2026-12-20', [['Paul Fictif', 'est nommé préfet du Test']]]})
        for c, attendu in (("Il est mis fin, à compter du 2 juin 2020, aux fonctions de M. Paul FICTIF, chef de cabinet, appelé à d'autres fonctions. Mme Zoé FICTIVE est nommée, à compter du 3 juin 2020, conseillère presse au cabinet du ministre, en remplacement de M. Jean AUTRE.", [[-1, 'Paul Fictif', 'chef de cabinet'], [1, 'Zoé Fictive', 'conseillère presse']]),
                           ("Sont nommés au cabinet du ministre : Directeur du cabinet : M. Paul FICTIF. Conseillère technique : Mme Zoé DE LA FICTIVE.", [[1, 'Paul Fictif', 'Directeur du cabinet'], [1, 'Zoé De La Fictive', 'Conseillère technique']]),
                           ("Il est mis fin aux fonctions de conseillère parlementaire exercées au cabinet du ministre par Mme Zoé FICTIVE.", [[-1, 'Zoé Fictive', 'conseillère parlementaire']])): self.assertEqual(M.cabinet('Arrêté portant cessation de fonctions et nomination au cabinet', c), attendu)
        self.assertEqual(M.decret('', 'Mme Zoé FICTIVE est renouvelée dans cet emploi pour une durée de deux ans.'), [])  # le poste n'est pas dit
        with tempfile.TemporaryDirectory() as t:  # ce qui est publié suffit à tout reprendre
            t = pathlib.Path(t); M.publier({'C': C, 'D': D, 'lu': '20261220-010000'}, lambda k, v: ((t / k).parent.mkdir(exist_ok=True), (t / k).write_text(json.dumps(v)))); X = M.relire(t); self.assertEqual((X['C'], X['D'], X['lu']), (C, D, '20261220-010000'))

    def test_carburants(self):
        import carburants as M
        t = 'cp;adresse;ville;prix_nom;prix_valeur;prix_maj;com_arm_code\n14000;1 rue A;X;Gazole;1.9;2026-12-20T08:00;14118\n14000;1 rue A;X;E10;1.8;2026-12-21T08:00;14118\n14000;2 rue B;X;Gazole;1.7;2026-12-20T08:00;14118\n14000;3 rue C;X;Gazole;17.1;2026-12-20T08:00;14118\n14000;4 rue D;X;Gazole;1.5;2026-01-01T08:00;14118\n97100;5 rue E;Y;Gazole;1.6;2026-12-20T08:00;97105\n'
        C = M.lire(t, '2026-12-22'); self.assertEqual([x[0] for x in C['14118']], ['2 rue B', '1 rue A']); self.assertEqual(C['14118'][1][1:], [[1.9, 1.8, None, None, None, None], '2026-12-21'])  # faute de frappe et prix trop ancien écartés
        X = M.moyennes(C); self.assertEqual((X['14'][0], X['fr'][0], X['971'][0]), (1.8, 1.8, 1.6))  # l'outre-mer, où l'État fixe les prix, n'entre pas dans la moyenne

    def test_hygiene(self):
        import hygiene as M
        t = 'code_commune;synthese_eval_sanit;date_inspection;type_activite;app_libelle_activite_etablissement;libelle_etablissement;siret\n14118;Satisfaisant;2026-10-01;R;Restaurants;CHEZ PAUL FICTIF;1\n14118;A améliorer;2026-10-01;C;Restauration collective;CANTINE A;2\n14118;Satisfaisant;2026-11-01;C;Restauration collective;CANTINE A;2\n14118;A corriger de manière urgente;2026-11-01;C;Restauration collective;CANTINE B;3\n'
        C, K, F, D = M.lire(t); self.assertEqual(C['14118'], {'restaurants': [0, 1, 0, 0], 'cantines': [0, 1, 1, 1]}); self.assertEqual(K, {'14118': [['CANTINE B', 3, '2026-11-01']]}); self.assertNotIn('FICTIF', json.dumps([C, K, F]))  # une cantine corrigée sort de la liste, un commerçant n'est jamais nommé

    def test_route(self):
        import route as M
        self.assertEqual(M.fichiers([{'title': 'Caract_2025.csv', 'url': 'a'}, {'title': 'Usagers_2025.csv', 'url': 'b'}, {'title': 'carcteristiques-2021.csv', 'url': 'c'}, {'title': 'usagers_2016.csv', 'url': 'd'}]), {2025: {'c': 'a', 'u': 'b'}})
        C, T = M.lire('Num_Acc;mois;com\n1;5;1004\n2;6;14118\n', 'Num_Acc;grav;catu\n1;2;3\n1; 3;1\n2;4;1\n9;2;1\n'); self.assertEqual(C, {'01004': [1, 1, 1], '14118': [1, 0, 0]}); self.assertEqual(T[:4], [2, 1, 1, 1]); self.assertEqual(T[4][4], 1)

    def test_territoire(self):
        import ehpad, fibre, sols, vacants
        C, A = vacants.lire('CODGEO_26;pp_vacant_26;pp_vacant_plus_2ans_26;ff_pp_total_25;pp_vacant_20\n01001;16;s;361;20\n01002;s;s;90;s\n'); self.assertEqual((C, A), ({'01001': [16, None, 361, 20]}, [2020, 2026]))
        self.assertEqual(sols.lire('idcom,naf11art21,naf21art22,naf21art25,art21hab25,art21act25,surfcom2025\n1001,30,2,40,10,5,1000\n'), ({'01001': [30, 40, 10, 5, 1000]}, 2025))
        self.assertEqual(fibre.lire('code_insee;nbr;type;elig_ftth;date\n1001;108;all;97;2026-09-30\n1001;8;pro;7;2026-09-30\n'), ({'01001': [108, 97]}, '2026-09-30'))
        l = lambda f, c, d: ';'.join(['structureet', f, '', 'EHPAD X', '', '', '', '', '', '', '', '', c, d] + [''] * 14); self.assertEqual({k: v[1] for k, v in ehpad.lieux(l('1', '451', '01') + '\n' + l('2', '105', '9A') + '\n' + l('3', '1', '01'), {'1', '2'}).items()}, {'1': '01451', '2': '97105'})
        self.assertEqual(ehpad.prix('finessEt;prixHebPermCs;prixHebPermCd;prixHebPermCsa;TARIF_GIR_56;DATE_MAJ\n10002228;100,5;92;;5,89;2025-12-03 10:45\n10002229;;;72,81;;\n10002230;3;;;;\n'), {'010002228': [100.5, 5.89, '2025-12-03'], '010002229': [72.81, None, '']})

    def test_eurostat(self):
        import eurostat
        x = {'id': ['r', 'time'], 'size': [2, 2], 'dimension': {'r': {'category': {'index': {'B': 1, 'A': 0}}}, 'time': {'category': {'index': {'2024': 0, '2025': 1}}}}, 'value': {'1': 5, '2': 7}}
        self.assertEqual(list(eurostat.lignes(x)), [({'r': 'A', 'time': '2025'}, 5), ({'r': 'B', 'time': '2024'}, 7)])

    def test_onu(self):
        import onu as M
        h = 'undl_id,ms_code,ms_vote,date,resolution,draft,title,subjects,total_yes,total_no,total_abstentions\n'; l = lambda i, c, v, s='NUCLEAR WEAPONS': f'{i},{c},{v},2025-12-05,A/RES/80/{i},,"Texte {i} : resolution / adopted by the General Assembly",{s},146.0,6.0,23.0\n'
        n, T, V = M.lire(io.StringIO(h + l(1, 'FRA', 'N') + l(1, 'USA', 'N') + l(1, 'XXX', 'Y') + l(2, 'FRA', 'X') + l(3, 'FRA', 'Y', 'PALESTINE QUESTION') + l(3, 'USA', 'N')))
        self.assertEqual((n, T['1'][2:8], V['3']), (6, ['Texte 1', 2, 'N', 146, 6, 23], {'FRA': 'Y', 'USA': 'N'})); X = M.resumer(T, V); self.assertEqual(X['ans'], {'2025': [1, 1, 0]}); self.assertEqual(X['themes'], [['Proche-Orient', 1, 0, 0], ['Armes nucléaires', 0, 1, 0]])

    def test_prisons_lieux(self):
        import prisons_lieux as M
        F = {'A': [['Tableau'], ['Champ : Direction X'], ['Etablissement', 'Quartier (1)', 'Capacité norme circulaire', 'Capacité opérationnelle', 'Ecroués détenus', 'Densité carcérale'], ['CP TEST', 'CD/QCD', '10', '10', '9', '90 %'], ['Total', 'CD/QCD', '10', '10', '9', ''], ['CP TEST', 'MA/QMA', '1 020', '1 000', '1 900', ''], ['CP CACHE', 'MA/QMA', '5', '5', 'NC', 'NC'], ['Direction Interrégionale', 'Total', '1 030', '1 010', '1 909', '']]}
        W = type('W', (), {'noms': lambda s: list(F), 'lignes': lambda s, n: F[n]})(); E, t = M.lieux(W); self.assertEqual(t, [1010, 1909]); self.assertEqual(E, {'CP TEST': {'zone': 'Direction X', 'Q': {'CD/QCD': [10, 9], 'MA/QMA': [1000, 1900]}}}); self.assertEqual(M.nommer('MA TEST'), ['Maison d’arrêt', 'TEST'])

    def test_conventions_environnement(self):
        import cjip as K, cjip_env as C
        h = '<div class="fr-callout__text"><p><strong>17/07/2026</strong> - Convention judiciaire d’intérêt public validée le 20 juillet 2026 par la vice-présidente du tribunal judiciaire de Saint-Pierre (974) et conclue entre la substitute du procureur de la République et la Société Exemple.</p></div><a href="https://a/CJIP_EX.pdf">Télécharger la convention <span>PDF – 2 Mo</span></a><a href="https://a/CP%20EX.pdf">Communiqué</a>' + '<div class="fr-callout__text"><p>Convention judiciaire validée le 1er juin 2024 et conclue entre le procureur de la République et la GAEC Dupont</p></div><a href="https://a/CJIP_GAEC.pdf">x</a>'
        L = C.conventions(h); self.assertEqual(len(L), 2); self.assertEqual(len(L[0]['pdf']), 2)
        x = C.lire(L[0]); self.assertEqual(x[:4], ['CJIP_EX', 'Société Exemple', '2026-07-20', 'Saint-Pierre (974)'])
        self.assertEqual([C.titre(t) for t in ('20/07/2026 - Ordonnance de validation - X', 'Communiqué de presse', 'Amende d\'intérêt public', 'CJIP_X.pdf')], ['Décision du juge', 'Communiqué du parquet', 'Avis d’amende', 'Document'])
        self.assertIsNone(C.lire(L[1]))  # une exploitation agricole porte souvent un nom de famille
        self.assertEqual(K.montants('verser une amende d’intérêt public d’un montant de 12 millions d’euros.'), [12_000_000])
        self.assertEqual(K.montants('une amende d’intérêt public de 508 482 964 euros'), [508_482_964])

    def test_ehpad_annees(self):
        import ehpad as E
        t = '"finessEt";"prixHebPermCs";"prixHebPermCd";"prixHebPermCsa";"TARIF_GIR_56";"DATE_MAJ"\n"010002228";"100,5";"92";;"6,1";"2025-06-01"\n'
        self.assertEqual(E.prix(t), {'010002228': [100.5, 6.1, '2025-06-01']})

    def test_trains(self):
        import trains as M
        X, m = M.par_an([{'date': '2026-11', 'r': 'Test', 'p': '100', 'a': '5', 'e': '10'}, {'date': '2026-10', 'r': 'Test', 'p': '50', 'a': '', 'e': '1'}], lambda l: l['r'], 'p', 'a', 'e'); self.assertEqual((X['Test'], m), ({'2026': [150, 5, 11]}, {'2026': 2}))

    def test_autour(self):
        import relier_autour as M
        S = {}; c = lambda x: {'annexes': {'cache': x}}
        M.autour({'carburants': {'annexes': {'C': {'75101': [['r', [1.9] + [None] * 5, 'd']], '75102': [['s', [1.8] + [None] * 5, 'd']]}, 'M': {}, 'le': 'd', 'n': 2}}, 'fibre': c({'date': 'd', 'C': {'75056': [100, 90]}}), 'vacants': c({'ans': [2020, 2026], 'C': {'14118': [10, 5, 100, 8]}})}, S.__setitem__)
        x = S['communes/autour/75.json']['75056']; self.assertEqual((x[0][0], x[0][1][0][0], x[5], x[6]), (2, 's', [100, 90], None)); self.assertEqual(S['autour.json']['vacants']['part'], 10.0)

    def test_noms_uniques(self):
        import construire, types as T
        texte = (RACINE_COLLECTE / 'construire.py').read_text(encoding='utf-8'); mods = {n.split(' as ')[-1].strip() for l in texte.split('\n') if l.startswith('import ') for n in l[7:].split(',') if '.' not in n}
        self.assertEqual([m for m in mods if not isinstance(getattr(construire, m), T.ModuleType)], [])  # une fonction qui porte le nom d'un module l'efface


if __name__ == '__main__': unittest.main()
