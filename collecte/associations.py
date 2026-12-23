"""Subventions de l'État aux associations et fondations, ligne par ligne, additionnées par numéro SIREN. Annexe budgétaire « effort financier de l'État en faveur des associations »."""
import csv, io, json, re
from collections import Counter, defaultdict
from datetime import date

from commun import Recolte, propre, telecharger, texte

SOURCE = {'titre': 'Effort financier de l’État en faveur des associations', 'editeur': 'Ministère de l’Économie et ministère de l’Éducation nationale', 'licence': 'Licence Ouverte 2.0', 'url': 'https://www.data.gouv.fr/datasets/6b1a23c3a7ba8d23468b6f28', 'frequence': 'annuelle'}
JEUX = {'2025': '6b1a23c3a7ba8d23468b6f28', '2023': '67884ef83b74bb8c78133b6d', '2021': '640bc79dfffaae3af367de74'}
FRAICHEUR, VERSION = 30, 1
PROGRAMMES = {'101': 'Accès au droit et à la justice', '102': 'Accès et retour à l’emploi', '103': 'Mutations économiques et emploi', '104': 'Intégration et accès à la nationalité', '105': 'Action de la France en Europe et dans le monde', '107': 'Administration pénitentiaire', '110': 'Aide économique au développement', '111': 'Qualité de l’emploi et relations du travail', '112': 'Aménagement du territoire', '113': 'Paysages, eau et biodiversité', '119': 'Concours aux collectivités', '122': 'Concours spécifiques aux collectivités', '123': 'Conditions de vie outre-mer', '124': 'Politiques sociales, soutien', '129': 'Coordination du travail gouvernemental', '131': 'Création artistique', '134': 'Développement des entreprises', '135': 'Urbanisme et logement', '137': 'Égalité entre les femmes et les hommes', '138': 'Emploi outre-mer', '140': 'Premier degré public', '141': 'Second degré public', '143': 'Enseignement agricole', '147': 'Politique de la ville', '148': 'Fonction publique', '149': 'Agriculture et forêt', '150': 'Enseignement supérieur et recherche', '151': 'Français à l’étranger', '152': 'Gendarmerie', '155': 'Travail et emploi, soutien', '157': 'Handicap et dépendance', '159': 'Expertise et météorologie', '161': 'Sécurité civile', '162': 'Interventions territoriales de l’État', '163': 'Jeunesse et vie associative', '169': 'Reconnaissance envers les anciens combattants', '172': 'Recherche', '174': 'Énergie et climat', '175': 'Patrimoines', '176': 'Police nationale', '177': 'Hébergement et insertion', '178': 'Armées', '180': 'Presse et médias', '181': 'Prévention des risques', '182': 'Protection judiciaire de la jeunesse', '183': 'Protection maladie', '185': 'Diplomatie culturelle', '190': 'Recherche énergie et mobilité', '191': 'Recherche duale', '192': 'Recherche industrielle', '193': 'Recherche spatiale', '203': 'Transports', '204': 'Prévention et santé', '205': 'Mer et pêche', '206': 'Sécurité sanitaire de l’alimentation', '207': 'Sécurité routière', '209': 'Solidarité avec les pays en développement', '212': 'Défense, soutien', '214': 'Éducation nationale, soutien', '215': 'Agriculture, soutien', '216': 'Intérieur, soutien', '217': 'Écologie, soutien', '218': 'Économie et finances, soutien', '219': 'Sport', '224': 'Culture, soutien', '230': 'Vie de l’élève', '231': 'Vie étudiante', '232': 'Vie politique', '303': 'Immigration et asile', '304': 'Inclusion sociale et protection des personnes', '305': 'Stratégie économique', '310': 'Justice, soutien', '334': 'Livre et industries culturelles', '335': 'Structures de défense', '343': 'France Très Haut Débit', '348': 'Immobilier de l’État', '349': 'Transformation publique', '350': 'Jeux olympiques', '354': 'Administration territoriale', '361': 'Transmission des savoirs et culture', '362': 'Plan de relance, écologie', '363': 'Plan de relance, compétitivité', '364': 'Plan de relance, cohésion', '380': 'Fonds vert', '384': 'Fonds de soutien', '421': 'France 2030, enseignement', '422': 'France 2030, recherche', '424': 'France 2030, investissements', '425': 'France 2030, entreprises', '723': 'Immobilier de l’État'}


def nombre(s):
    try: return float(re.sub(r'[^\d,.-]', '', s or '').replace(',', '.') or 0)
    except ValueError: return 0.0


def lire(b):
    csv.field_size_limit(10_000_000); L = csv.reader(io.StringIO(texte(b)), delimiter=';'); t = [propre(c.replace('\n', ' ')) for c in next(L)]
    if manque := {'Programme', 'SIREN', 'Dénomination', 'Montant'} - set(t): raise ValueError(f'Colonnes disparues : {sorted(manque)}')
    p, s, d, m = (t.index(c) for c in ('Programme', 'SIREN', 'Dénomination', 'Montant')); A, tot, n = defaultdict(lambda: ['', Counter(), 0]), 0.0, 0
    for l in L:
        if len(l) <= m: continue
        v = nombre(l[m]); tot += v; n += 1; sir = l[s].replace(' ', '')
        if not re.fullmatch(r'\d{9}', sir) or not v: continue
        a = A[sir]; a[0] = a[0] or propre(l[d].replace('\n', ' ')); a[1][l[p].strip()] += v; a[2] += 1
    return {'n': n, 'total': round(tot), 'A': {s: [x[0], round(sum(x[1].values())), [[k, round(v)] for k, v in x[1].most_common(6)], x[2]] for s, x in A.items()}}


def collecter(cache=None):
    r = Recolte()
    if not cache or cache.get('version') != VERSION or (date.today() - date.fromisoformat(cache['le'])).days >= FRAICHEUR:
        X = {}
        for an, id in JEUX.items():
            try:
                u = next(x['url'] for x in json.loads(texte(telecharger(f'https://www.data.gouv.fr/api/1/datasets/{id}/')))['resources'] if x['format'] == 'csv'); X[an] = lire(telecharger(u))
                if X[an]['n'] < 40000: raise ValueError(f"{X[an]['n']} lignes")
            except Exception as e:
                X.pop(an, None); r.notes.append(f'Année {an} non lue : {type(e).__name__} {e}'[:160])
                if an == '2025': raise
        cache = {'version': VERSION, 'le': date.today().isoformat(), 'annees': X}
    r.annexes['cache'] = cache
    r.notes.append(', '.join(f"{a} : {x['n']} versements, {len(x['A'])} organismes" for a, x in cache['annees'].items()))
    return r
