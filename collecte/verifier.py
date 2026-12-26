"""Contrôles avant publication. Un seul échec bloque la mise en ligne."""
import json, re, sys
from pathlib import Path
from urllib.parse import urlsplit
R = Path(__file__).resolve().parents[1]
D = R / 'donnees'
pb = []
def exige(c, m):
    if not c: pb.append(m)
index = json.loads((D / 'index.json').read_text(encoding='utf-8'))
lignes = index['lignes'] + json.loads((D / 'index-organisations.json').read_text(encoding='utf-8'))['lignes']
ids = {l[0] for l in lignes}
exige(len(ids) == len(lignes), 'Identifiants en double dans l’index')
n, orphelines = 0, 0
for p in sorted((D / 'fiches').glob('*.json')):
    t = p.read_text(encoding='utf-8')
    for m in re.finditer(r'[\w.+-]+@[\w-]+\.[a-z]{2,}', t): pb.append(f'Courriel dans {p.name} : {m[0]}')
    for m in re.finditer(r'(?<![\d-])0[1-9](?:[ .]\d\d){4}(?!\d)', t): pb.append(f'Téléphone dans {p.name} : {m[0]}')
    for id, f in json.loads(t).items():
        n += 1
        exige(f.get('n') and f.get('s'), f'Fiche sans nom ou résumé : {id}')
        for l in f.get('liens', []): exige(urlsplit(l[1]).scheme in ('https', 'http') and ' ' not in l[1].strip(), f'Lien invalide : {id} {l[1][:80]}')
        for r in f.get('r', []): orphelines += r[2] not in ids
exige(n == len(ids), f'{n} fiches pour {len(ids)} lignes d’index')
exige(not orphelines, f'{orphelines} relations orphelines')
etapes = {'enquête', 'information judiciaire', 'témoin assisté', 'mise en examen', 'renvoi devant un tribunal', 'condamnation non définitive', 'condamnation définitive', 'relaxe', 'non-lieu', 'classement sans suite', 'prescription',
          'convention judiciaire d’intérêt public', 'sanction administrative', 'sanction administrative contestée', 'sanction administrative définitive', 'sanction annulée', 'irrégularité constatée', 'suite inconnue', 'aucune procédure', 'partie plaignante', 'autorité', 'responsabilité retenue, recours possible', 'accord homologué par un juge'}
for p in sorted((D / 'fiches').glob('*.json')):
    for id, f in json.loads(p.read_text(encoding='utf-8')).items():
        # chaque information vient d'un registre nommé ou d'un lien : une fiche sans relation ni lien ni source est refusée
        exige(f.get('liens') or f.get('r') or f.get('gros') or f.get('comptes') or f.get('dossier') or f.get('mandats') or f.get('pres') or f.get('marches'), f'Fiche sans aucune source : {id}')
# lois sur les libertés : chaque phrase a une source lue
x = json.loads((R / 'redaction' / 'libertes.json').read_text(encoding='utf-8'))
for s in x['sources'].values(): exige(s['url'].startswith('https://') and s.get('consulte_le'), 'libertes.json : source incomplète')
for l in x['lois']:
    exige(l['permet'], f"libertes.json : {l['id']} sans contenu")
    for a in l['permet'] + l['retire']: exige(a['s'] and set(a['s']) <= set(x['sources']), f"libertes.json : phrase sans source : {a['t'][:60]}")
# référendums : une source par ligne, et les voix proclamées redonnent les pourcentages publiés par le Conseil constitutionnel
x = json.loads((R / 'redaction' / 'referendums.json').read_text(encoding='utf-8')); S = set(x['sources'])
for s in x['sources'].values(): exige(s['url'].startswith('https://') and s.get('consulte_le') and s.get('nature') in ('officiel', 'media', 'etude'), f"referendums.json : source incomplète : {s['titre']}")
exige({k for m in re.findall(r"liens\(\[([^\]]*)\]", (R / 'app' / 'referendums.js').read_text(encoding='utf-8')) for k in re.findall(r"'(\w+)'", m)} <= set(x['sources']), 'referendums.js cite une source absente de referendums.json')
for l in [(y['t'], y['s']) for n in x['nationaux'] for y in n['suite']] + [(a[1], a[4]) for a in x['avant']] + [(f'{t[1]}, {t[2]}', t[6]) for t in x['territoires']]: exige(l[1] and set(l[1]) <= S, f'referendums.json : ligne sans source : {l[0][:60]}')
if (D / 'referendums.json').exists():
    publie = {'1961-01-08': 74.99, '1962-04-08': 90.81, '1962-10-28': 62.25, '1969-04-27': 47.59, '1972-04-23': 68.32, '1988-11-06': 79.99, '1992-09-20': 51.04, '2000-09-24': 73.21, '2005-05-29': 45.33}
    x = json.loads((D / 'referendums.json').read_text(encoding='utf-8')); N = {n['date']: n for n in x['nationaux']}
    for d, v in publie.items(): exige(d in N and N[d]['voix'] and abs(N[d]['oui'] - v) < .02 and N[d]['url'].startswith('https://www.conseil-constitutionnel.fr/'), f'Référendum absent ou contraire au Conseil constitutionnel : {d}')
    for an, X in x['departements']['resultats'].items(): exige(len(X) == 106 and all(i >= v >= e >= o >= 0 for i, v, e, o in X.values()), f'Référendum de {an} : départements incohérents')
# nouvelles sources : totaux plausibles, aucun nom de soignant, présidentielles cohérentes
lis = lambda n: json.loads((D / n).read_text(encoding='utf-8')) if (D / n).exists() else None
if x := lis('presidentielles.json'):
    elus = {'1965': 'Charles de Gaulle', '1969': 'Georges Pompidou', '1974': 'Valéry Giscard d’Estaing', '1981': 'François Mitterrand', '1988': 'François Mitterrand', '1995': 'Jacques Chirac', '2002': 'Jacques Chirac', '2007': 'Nicolas Sarkozy', '2012': 'François Hollande', '2017': 'Emmanuel Macron', '2022': 'Emmanuel Macron'}
    for an, nom in elus.items():
        exige(an in x and x[an]['2']['C'][0][0] == nom, f'Présidentielle {an} : vainqueur inattendu')
        for t in ('1', '2'): exige(abs(sum(c[3] for c in x[an][t]['C']) - 100) < .1, f'Présidentielle {an}, tour {t} : total différent de 100 %')
if x := lis('laboratoires.json'): exige({b[0] for b in x['B']} <= {'PRE', 'AUS', 'FON', 'APS', 'PMO'}, 'Laboratoires : une catégorie de personnes physiques est publiée')
if x := lis('cada.json'): exige(x['n'] > 50000 and sum(sum(a[1:6]) for a in x['A']) <= x['n'], 'CADA : décomptes incohérents')
if x := lis('entreprises.json'): exige(all(e[3] is None or 0 < e[3] < 1e12 for e in x), 'Comptes : chiffre d’affaires impossible')
if x := lis('rappels.json'): exige(sum(m[1] for m in x['M']) == x['n'] and all(re.match(r'\d{4}-\d\d-\d\d$', m[2]) for m in x['M']), 'Rappels : décomptes incohérents')
# registres : pas de coordonnées dans les textes recopiés, et des résultats électoraux cohérents
for nom in ('deports', 'petitions', 'bruxelles', 'ademe', 'legislatives', 'cada', 'enquetes', 'rappels', 'laboratoires'):
    if not (D / f'{nom}.json').exists(): continue
    t = (D / f'{nom}.json').read_text(encoding='utf-8')
    exige(not re.search(r'[\w.+-]+@[\w-]+\.[a-z]{2,}|(?<![\d-])0[1-9](?:[ .]\d\d){4}(?!\d)', t), f'{nom}.json : coordonnées dans un texte recopié')
    if nom == 'legislatives':
        for x in json.loads(t): exige(0 < x[7] <= 100 and x[8] >= 0 and 0 < x[9] <= x[7] and 0 < x[10] < 100, f'Résultat électoral incohérent : {x[:4]}')
for p in sorted((R / 'redaction' / 'dossiers').glob('*.json')):
    d = json.loads(p.read_text(encoding='utf-8')); S = {s['n'] for s in d['sources']}
    for k in ('titre', 'domaine', 'date', 'accroche', 'resume', 'procedure', 'chronologie', 'acteurs', 'sources', 'limites', 'verifie_le'): exige(d.get(k), f'{p.name} : champ {k} manquant')
    for bloc in d['resume'] + d['chronologie'] + d.get('faits', []) + d.get('reponses', []):
        exige(bloc.get('s') and set(bloc['s']) <= S, f"{p.name} : affirmation sans source : {bloc['t'][:60]}")
    if any('non définitive' in a['etape'] for a in d['acteurs']) and re.search(r'condamn|coupable', d['titre'], re.I): exige(re.search(r'première instance|en appel', d['titre']), f"{p.name} : le titre annonce une condamnation qui n’est pas définitive sans le dire")
    for a in d['acteurs']:
        exige(a['etape'] in etapes, f"{p.name} : étape inconnue {a['etape']}")
        if a['id'].startswith('nom-') and a.get('type') == 'personne': exige(re.fullmatch(r"[A-ZÉÈÀÇ][\w'’-]+(?: (?:de|du|d’[A-ZÉ][\w’-]+|des|la|le|Saint|[A-ZÉÈÀÇ][\w'’-]*[a-zé][\w'’-]*))+", a['nom']) and not re.match(r'(?:Société|Association|Groupe|La|Le|Les)\b', a['nom']), f"{p.name} : {a['nom']} ressemble à une organisation classée comme une personne")
        exige(a.get('type') != 'personne' or not re.search(r'^(?:siren|media|parti|gouv|groupe)-|-rattachement-', a['id']), f"{p.name} : {a['nom']} est une organisation classée comme une personne")
        exige(a.get('type') != 'personne' or d.get('accord_editeur'), f"{p.name} : {a['nom']} est une personne physique, accord de l’éditeur requis")
    for s in d['sources']: exige(s['url'].startswith('https://') and s.get('consulte_le'), f"{p.name} : source {s['n']} incomplète")
# Wikipédia aide à trouver un document, elle ne le remplace pas
for p in (R / 'redaction').rglob('*.json'): exige('wikipedia.org' not in p.read_text(encoding='utf-8'), f'{p.name} : Wikipédia citée comme source')
x = json.loads((R / 'redaction' / 'medias.json').read_text(encoding='utf-8'))
for s in x['sources'].values(): exige(s['url'].startswith('https://') and s.get('consulte_le') and s.get('editeur') and s.get('titre'), f"medias.json : source incomplète : {s.get('titre')}")
exige(all(l[3] in x['sources'] for l in x['liens']) and set(x['retires']) <= set(x['sources']) and set(x['disparus'].values()) <= set(x['sources']), 'medias.json : changement sans source')
# pages rédigées à la main : chaque phrase a une source lue et datée, et un chiffre dit « officiel » vient d'une source officielle
def sourcees(nom, X):
    S = {s['n']: s for s in X['sources']}
    for s in X['sources']: exige(s['url'].startswith('https://') and s.get('consulte_le') and s.get('nature') in ('officiel', 'justice', 'media', 'asso', 'etude'), f"{nom} : source {s['n']} incomplète")
    blocs = [('texte', b) for b in X.get('cadre', [])] + [(k, b) for p in X['parties'] for k in ('texte', 'constats', 'series', 'decisions') for b in p.get(k, [])] + [('tableau', p['tableau']) for p in X['parties'] if p.get('tableau')]
    for genre, b in blocs:
        dit = (b.get('t') or b.get('quoi') or b.get('titre'))[:60]
        exige(b.get('s') and set(b['s']) <= set(S), f'{nom} : affirmation sans source : {dit}')
        if b.get('nature') == 'officiel': exige(any(S[i]['nature'] == 'officiel' for i in b['s']), f'{nom} : chiffre dit officiel sans source officielle : {dit}')
        if genre == 'constats': exige(b.get('nature') in ('officiel', 'media', 'asso'), f'{nom} : nature du chiffre absente : {dit}')
    return len(blocs)
nb = sourcees('usage-force.json', json.loads((R / 'redaction' / 'usage-force.json').read_text(encoding='utf-8')))
for x in json.loads((R / 'redaction' / 'declarations-publiques.json').read_text(encoding='utf-8')):
    exige(x['source']['url'].startswith('https://') and x.get('date') and x['texte'], f"Déclaration publique incomplète : {x['personne']}")
for x in json.loads((R / 'redaction' / 'fuites.json').read_text(encoding='utf-8'))['lignes']:
    n_s = len(x['sources'])
    for s in x['sources']: exige(s['url'].startswith('https://') and s.get('lecture') and s.get('editeur') and not re.search(r'tiktok|instagram|facebook|//(www\.)?x\.com|twitter|youtube', s['url']), f"Fuite {x['id']} : source incomplète ou réseau social : {s['url']}")
    for k in ('montre', 'limites', 'reponses'):
        exige(x.get(k), f"Fuite {x['id']} : rubrique {k} vide")
        for a in x[k]: exige(a.get('s') and all(1 <= i <= n_s for i in a['s']), f"Fuite {x['id']} : affirmation sans source : {a['t'][:60]}")
    exige(x['preuve'] in ('officiel', 'documents', 'allegation') and x.get('pays') and x.get('verifie_le'), f"Fuite {x['id']} incomplète")
    exige(not x.get('personnes') or x.get('accord_editeur'), f"Fuite {x['id']} : elle vise une personne, accord de l’éditeur requis")
# rien de privé ni d'actif, nulle part : ce que Nexus publie vient de dizaines de sites, et l'un d'eux peut se tromper ou être piraté
INTERDITS = (('Courriel', '@', re.compile(r'[\w.+-]{1,64}@[\w-]{1,63}(?:\.[\w-]{1,63}){0,3}\.[a-z]{2,}')), ('IBAN', 'FR', re.compile(r'\bFR\d\d(?: ?[0-9A-Z]{4}){5} ?[0-9A-Z]{3}\b')), ('Balise active', '<', re.compile(r'<\s*/?\s*(?:script|iframe|object|embed|img|svg|form|input|a|link|meta|style|base)\b', re.I)), ('Lien actif', 'cript:', re.compile(r'"\s*(?:java|vb)script:', re.I)),
             ('Téléphone', None, re.compile(r'(?<![\d/_.=-])(?:\+33 ?|0)[1-9](?:[ .-]\d\d){4}(?!\d)')), ('Numéro de sécurité sociale', None, re.compile(r'(?<!\d)[12] \d\d (?:0[1-9]|1[0-2]) \d\d \d{3} \d{3}(?!\d)')))
for p in sorted(D.rglob('*.json')):
    t = p.read_text(encoding='utf-8')
    for quoi, cle, x in INTERDITS:
        if (cle is None or cle in t) and (m := x.search(t)): pb.append(f'{quoi} dans {p.relative_to(D)} : {m[0][:60]}')
# données ajoutées sur les élus : ni contact, ni date de naissance, ni conjoint
for dossier in ('interets', 'locaux', 'locaux/noms', 'reserve', 'questions', 'amendements'):
    for p in sorted((D / dossier).glob('*.json')) if (D / dossier).exists() else []:
        t = p.read_text(encoding='utf-8')
        exige(not re.search(r'[\w.+-]+@[\w-]+\.[a-z]{2,}|(?<![\d-])0[1-9](?:[ .]\d\d){4}(?!\d)|"(?:nom|employeur|activite)?[Cc]onjoint"|"naiss', t), f'Donnée privée dans {dossier}/{p.name}')
        if dossier.startswith('locaux'): exige(not re.search(r'"19\d\d-\d\d-\d\d"', t), f'Date de naissance possible dans {p.name}')
# chaque amendement attribué à une organisation porte la phrase du député, un élu connu et une adresse officielle
sans = 0
for p in sorted((D / 'amendements').glob('o-*.json')) if (D / 'amendements').exists() else []:
    x = json.loads(p.read_text(encoding='utf-8')); exige(x['L'] and (not x['id'] or x['id'] in ids), f'Organisation inconnue ou vide : {p.name}')
    for l in x['L']: exige(l[1] in ids and len(l[7]) > 20, f'Amendement sans élu ou sans phrase : {p.name} {l[0]}'); sans += not l[6]
exige(sans < 200, f'{sans} amendements sans adresse officielle')
if (D / 'constitution.json').exists():
    x = json.loads((D / 'constitution.json').read_text(encoding='utf-8'))
    for l in x['elus']: exige(l[0] in ids and re.match(r'https://www\.conseil-constitutionnel\.fr/', l[6]), f'Décision du Conseil constitutionnel sans élu ou sans adresse : {l[1]} {l[6]}')
# argent public, émissions, communes : identifiants connus, aucune coordonnée, valeurs plausibles
for nom, rang in (('argent-ue', 1), ('climat', 1), ('operateurs', 6)):
    if (D / f'{nom}.json').exists():
        t = (D / f'{nom}.json').read_text(encoding='utf-8'); x = json.loads(t); L = x if isinstance(x, list) else x['L']; exige(L and all(not l[rang] or l[rang] in ids for l in L), f'{nom}.json : vide ou lié à une fiche inconnue')
        exige(not re.search(r'[\w.+-]+@[\w-]+\.[a-z]{2,}|(?<![\d-])0[1-9](?:[ .]\d\d){4}(?!\d)', t), f'{nom}.json : coordonnées dans un texte recopié')
if (D / 'climat.json').exists(): exige(all((l[5] or 0) + (l[6] or 0) <= 4.5e7 for l in json.loads((D / 'climat.json').read_text(encoding='utf-8'))['L']), 'Émissions impossibles : erreur d’unité non écartée')
if (D / 'communes.json').exists():
    x = json.loads((D / 'communes.json').read_text(encoding='utf-8')); exige(x['n'] > 33000, f"Budgets de communes : {x['n']}")
if (D / 'votes' / 'accords.json').exists():
    for leg, x in json.loads((D / 'votes' / 'accords.json').read_text(encoding='utf-8')).items(): exige(all(0 <= m[2] <= m[3] <= x['n'] and 0 <= m[4] <= m[5] <= x['ne'] for m in x['M']) and all(g[0] in ids for g in x['g']), f'Accord entre groupes incohérent : {leg}')
if (D / 'votes' / 'partis.json').exists():
    x = json.loads((D / 'votes' / 'partis.json').read_text(encoding='utf-8')); exige(len(x['noms']) >= 9 and all(not n[2] or n[2] in ids for n in x['noms']), 'Partis absents de la comparaison')
    for leg, y in x['L'].items(): exige(len({len(t) for t in y['P'].values()}) == 1 and all(set(t) <= set('pca.-') for t in y['P'].values()), f'Rubans de partis incohérents : {leg}')
# programmes et votes : mêmes sujets et mêmes champs pour les quatre programmes, une page citée pour chaque mesure, un vrai scrutin pour chaque vote
J = json.loads((R / 'redaction' / 'programmes.json').read_text(encoding='utf-8')); cles = {p['id'] for p in J['programmes']}
for p in J['programmes']: exige(p['url'].startswith('https://') and p['groupes'], f"Programme sans adresse ou sans groupe : {p['id']}")
for s in J['sujets']:
    exige(set(s['positions']) == cles and any(s['positions'].values()) and s['votes'], f"Sujet qui ne traite pas tous les programmes : {s['id']}")
    for k, x in s['positions'].items(): exige(x is None or x.get('page') and len(x['dit']) > 10, f"Mesure sans page : {s['id']} {k}")
    exige(not re.search(r'trahi|menti|renié|contredit|parole tenue|promesse non', json.dumps(s, ensure_ascii=False), re.I), f"Verdict interdit : {s['id']}")
if (D / 'programmes.json').exists():
    x = json.loads((D / 'programmes.json').read_text(encoding='utf-8')); exige(len(x['sujets']) == len(J['sujets']) and sum(len(s['votes']) for s in x['sujets']) == sum(len(s['votes']) for s in J['sujets']), 'Un vote du tableau « programmes et votes » a disparu')
# la position affichée d'un groupe suit toujours son décompte
if (D / 'votes' / 'groupes.json').exists():
    for g, V in json.loads((D / 'votes' / 'groupes.json').read_text(encoding='utf-8'))['groupes'].items():
        for v in V: exige(v[1] == '.' or v['.pca'.index(v[1]) + 1] == max(v[2:5]), f'Position de groupe contraire au décompte : {g} {v}')
P = D / 'presidentielle.json'
if P.exists():
    X = json.loads(P.read_text(encoding='utf-8')); T = X['resultats2022']
    exige(len(T) == 12 and all(l[2] and l[2][0] > 0 for l in T) and sum(bool(l[3]) for l in T) == 2, 'Présidentielle 2022 : douze candidats au premier tour et deux au second attendus')
    for c in X['candidats']: exige(c[4].startswith('https://') and c[0] in ids, f'Candidature sans source ou sans fiche : {c[1]}')
print(f'{nb} affirmations rédigées contrôlées sur l’usage de la force')
print(f'{n} fiches contrôlées, {len(pb)} problème(s)')
for x in pb[:40]: print(' -', x)
sys.exit(bool(pb))
