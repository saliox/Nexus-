"""Qui fait du lobbying sur quoi : regroupe les actions déclarées par sujet. Les sujets et leurs mots sont choisis à la main et affichés ; un domaine vient de la déclaration elle-même."""
import re
from collections import Counter

from commun import norm

SUJETS = [  # identifiant, titre, mots cherchés dans l'objet déclaré (sans accents)
    ('retraites', 'Retraites', r'\bretraites?\b'), ('fiscalite', 'Impôts et taxes', r'fiscal|impot|\btaxe'), ('logement', 'Logement et loyers', r'logement|\bloyers?\b|\blocati'), ('sante', 'Médicaments', r'medicament'),
    ('hopital', 'Hôpital et cliniques', r'hopital|hopitaux|hospitali(?!te)|(?<!essais )(?<!essai )(?<!recherche )(?<!recherches )(?<!biologie )(?<!etudes )(?<!etude )\bcliniques?\b(?! veterinaire)'), ('tabac', 'Tabac et vapotage', r'\btabac|vapot|(?<!neo)(?<!neno)nicotin'), ('alcool', 'Alcool', r'\balcool|viticol|\bvins?\b|spiritueu|\bbiere'), ('sucre', 'Nutri-Score et sucre', r'nutri.?score|\bsucres?\b|\bsoda'),
    ('pesticides', 'Pesticides', r'pesticide|phytopharma|phytosanit|glyphosate|neonicotino|duplomb'), ('pfas', 'PFAS, les polluants éternels', r'\bpfas\b|perfluor|polluants eternels'), ('agriculture', 'Agriculture', r'agricol|agriculteur|egalim'), ('animaux', 'Bien-être animal et chasse', r'\banimal|\banimaux|\bchasse\b'),
    ('eau', 'Eau', r'\beaux?\b'), ('plastique', 'Plastique et emballages', r'plastique|emballage'), ('nucleaire', 'Nucléaire', r'nucleair'), ('renouvelables', 'Éolien et solaire', r'eolien|photovolt|solaire'),
    ('automobile', 'Automobile', r'automobile|vehicule|voiture'), ('aerien', 'Avion et aéroports', r'aerien|aeroport|\bavions?\b'), ('ia', 'Intelligence artificielle', r'intelligence artificielle|\bia\b'), ('plateformes', 'Plateformes en ligne et réseaux sociaux', r'plateformes? (?:numerique|en ligne|de streaming|collaborati|de livraison|digital|de mise en relation|internet)|\bgafa|services numeriques|reseaux sociaux|\bdsa\b|\bdma\b|marketplace|places? de marche en ligne'),
    ('surveillance', 'Caméras et reconnaissance faciale', r'videosurveillance|videoprotection|reconnaissance faciale|\bcameras?\b|biometri|surveillance algorithmique'), ('presse', 'Presse et télévision', r'\bpresse\b|droits? voisins?|audiovisuel'), ('publicite', 'Publicité', r'publicit(?!es? fonciere)'), ('prix', 'Prix et pouvoir d’achat', r'pouvoir d.achat|\bprix\b'),
    ('immigration', 'Immigration et asile', r'immigr|droit d.asile|demandeurs? d.asile|\b(?:les|des|aux|d) etrangers en france|sans.papiers|regularisation des (?:travailleurs|etrangers|personnes)'), ('findevie', 'Fin de vie', r'fin de vie|aide a mourir|soins palliatifs'), ('jeux', 'Jeux d’argent', r'jeux? d.argent|paris sportif|casino'), ('cannabis', 'Cannabis et chanvre', r'cannabis|chanvre|\bcbd\b'),
    ('chomage', 'Assurance chômage', r'assurance.?chomage|unedic'), ('crypto', 'Cryptomonnaies', r'crypto|actifs numeriques')]
CIBLES = [('Députés et sénateurs', r'depute|senateur|parlementaire'), ('Ministres et cabinets', r'membre du gouvernement'), ('Présidence de la République', r'president de la republique'), ('Administrations', r'agent d.administration|agent de l.etat|titulaire d.un emploi'), ('Autorités indépendantes', r'autorite')]


def resume(L, F, publics):
    """[[année, nombre]…], organisations les plus actives, cibles, et dernières actions."""
    O, C, A = Counter(id for id, _ in L), Counter(), Counter(a[0] for _, a in L)
    for _, a in L:
        for n in {n for p in a[3] for n in publics[p]}: C[n] += 1
    der, vus = [], set()
    for id, a in sorted(L, key=lambda x: (x[1][0], x[1][1]), reverse=True):
        if (id, a[1]) in vus or sum(d[2] == id for d in der) > 2: continue
        vus.add((id, a[1])); der.append([a[0], a[1][:400], id, F[id]['n']])
        if len(der) == 40: break
    return {'ans': sorted(A.items()), 'orgs': [[id, F[id]['n'], n] for id, n in O.most_common(60)], 'nb': len(O), 'cibles': [[t, C[t]] for t, _ in CIBLES if C[t]], 'der': der}


def sujets(F, rec, ecrire):
    an = (rec.get('lobbying') or {}).get('annexes') or {}; act, dico = an.get('activites'), an.get('dico')
    if not act: return
    X = [(id, a, norm(a[1])) for id, L in act.items() if id in F for a in L]; publics = [[t for t, m in CIBLES if re.search(m, norm(p))] for p in dico['publics']]; S, D = [], []
    for k, t, m in SUJETS:
        R = re.compile(m)
        if len(L := [(id, a) for id, a, o in X if R.search(o)]) > 30: x = resume(L, F, publics); ecrire(f'lobbying/{k}.json', {'t': t, 'mots': m, **x}); S.append([k, t, len(L), x['nb']])
    for i, t in enumerate(dico['domaines']):
        if len(L := [(id, a) for id, a, _ in X if i in a[2]]) > 150: x = resume(L, F, publics); ecrire(f'lobbying/d{i}.json', {'t': t, **x}); D.append([f'd{i}', t, len(L), x['nb']])
    ecrire('lobbying-sujets.json', {'sujets': S, 'domaines': sorted(D, key=lambda x: norm(x[1])), 'n': len(X)}); print('lobbying par sujet :', len(S), 'sujets,', len(D), 'domaines')
