"""Assemble les récoltes en fichiers publiables. Une source en panne garde sa dernière version valide.
Une source déjà lue aujourd'hui avec le même code n'est pas relue : seules celles qui manquent le sont. `--complet` relit tout."""
import gzip, hashlib, json, random, re, shutil, signal, sys, time, traceback, urllib.parse
from collections import Counter, defaultdict
from difflib import SequenceMatcher
from datetime import date
from pathlib import Path

import casier, pauvrete, carburants, ehpad, fibre, hygiene, immigration, onu, prisons_lieux, prix, route, sols, trains, vacants, relier_autour, acpr, impots_locaux, medecins, nominations, prisons, proximite, relier_proche, sages, votes_passes, application_lois, cedh, eau, ecoles, niches, patrimoine, relier_vie, veille, vie_locale, ademe, agenda, argent_ue, cada, ccomptes, climat, collectivites, communes, egapro, enquetes, finances, insee, logement_social, municipales, operateurs, presidentielles as presidentielles_passees, probite, rappels, relier_argent, relier_france, relier_partis, relier_public, sante, amendements, amendements_senat, amf, arcom, art49, assemblee, associations, bruxelles, cadeaux, campagnes, carte, cjip, cjip_env, cnil, concurrence, conseil, constit, declarations, elections, elus_locaux, entreprises, europe, europe_votes, exception, gouvernement, influence, initiatives, interets, lisible, lobbying, marches, medias, mises_au_point, parole, parrainages, particuliers, partis, petitions, presidentielle, presse, questions, recours, relier, relier_elus, relier_programmes, relier_referendums, relier_registres, relier_textes, reserve, senat, senat_votes, sondages, verifications, votes, delinquance, vote_commune, voisins, relier_communes, relier_lobbying
from commun import WINDOWS, Maintenance, iso, maintenant, norm, propre, slug, titre_nom

RACINE = Path(__file__).resolve().parents[1]
SORTIE, CACHE = RACINE / 'donnees', RACINE / '.cache-collecte'
SOURCES = {'assemblee': assemblee, 'senat': senat, 'gouvernement': gouvernement, 'europe': europe, 'lobbying': lobbying, 'concurrence': concurrence, 'parrainages': parrainages, 'declarations': declarations,
           'medias': medias, 'sondages': sondages, 'partis': partis, 'votes': votes, 'presidentielle': presidentielle, 'verifications': verifications, 'entreprises': entreprises, 'conseil': conseil, 'marches': marches, 'carte': carte, 'campagnes': campagnes, 'cjip': cjip, 'cjip_env': cjip_env, 'amf': amf, 'cnil': cnil, 'parole': parole, 'europe_votes': europe_votes, 'senat_votes': senat_votes, 'art49': art49, 'cadeaux': cadeaux, 'arcom': arcom, 'agenda': agenda, 'influence': influence, 'mises_au_point': mises_au_point, 'recours': recours, 'interets': interets, 'elus_locaux': elus_locaux, 'reserve': reserve, 'questions': questions, 'amendements': amendements, 'amendements_senat': amendements_senat, 'constit': constit, 'presse': presse, 'associations': associations, 'exception': exception, 'elections': elections, 'initiatives': initiatives, 'petitions': petitions, 'ademe': ademe, 'bruxelles': bruxelles, 'cada': cada, 'sante': sante, 'egapro': egapro, 'rappels': rappels, 'enquetes': enquetes, 'presidentielles': presidentielles_passees, 'municipales': municipales, 'finances': finances, 'argent_ue': argent_ue, 'climat': climat, 'operateurs': operateurs, 'communes': communes, 'ccomptes': ccomptes, 'particuliers': particuliers, 'insee': insee, 'probite': probite, 'casier': casier, 'collectivites': collectivites, 'logement_social': logement_social, 'voisins': voisins, 'delinquance': delinquance, 'eau': eau, 'vote_commune': vote_commune, 'vie_locale': vie_locale, 'pauvrete': pauvrete, 'ecoles': ecoles, 'cedh': cedh, 'patrimoine': patrimoine, 'application_lois': application_lois, 'niches': niches, 'medecins': medecins, 'impots_locaux': impots_locaux, 'proximite': proximite, 'votes_passes': votes_passes, 'prisons': prisons, 'nominations': nominations, 'sages': sages, 'acpr': acpr, 'carburants': carburants, 'hygiene': hygiene, 'route': route, 'vacants': vacants, 'sols': sols, 'fibre': fibre, 'ehpad': ehpad, 'prix': prix, 'immigration': immigration, 'trains': trains, 'onu': onu, 'prisons_lieux': prisons_lieux}
AVEC_CACHE, AVEC_RECOLTES = {'casier', 'pauvrete', 'cjip_env', 'hygiene', 'route', 'vacants', 'sols', 'fibre', 'ehpad', 'prix', 'immigration', 'trains', 'onu', 'prisons_lieux', 'nominations', 'medecins', 'impots_locaux', 'proximite', 'votes_passes', 'prisons', 'acpr', 'europe', 'sondages', 'votes', 'verifications', 'campagnes', 'cjip', 'amf', 'europe_votes', 'senat_votes', 'arcom', 'agenda', 'mises_au_point', 'reserve', 'questions', 'amendements', 'amendements_senat', 'constit', 'associations', 'elections', 'initiatives', 'cada', 'sante', 'egapro', 'enquetes', 'presidentielles', 'municipales', 'argent_ue', 'climat', 'operateurs', 'communes', 'ccomptes', 'insee', 'probite', 'collectivites', 'logement_social', 'voisins', 'delinquance', 'eau', 'vote_commune', 'vie_locale', 'ecoles', 'cedh', 'patrimoine', 'niches'}, {'entreprises', 'marches', 'recours', 'finances', 'particuliers'}  # ceux-là partent d'acteurs ou de décisions déjà récoltés
TYPES = ['personne', 'representant', 'organisation', 'parti', 'institution', 'decision', 'dossier', 'proprietaire', 'media', 'sondage']
AUJ = date.today().isoformat()
PARTS = 256


def ecrire(chemin, objet):
    if chemin.name.startswith('.'): return print('fichier sans nom écarté :', chemin.parent.name, len(objet))
    chemin.parent.mkdir(parents=True, exist_ok=True)
    chemin.write_text(json.dumps(objet, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')


def part(id):
    """FNV-1a 32 bits, même calcul côté navigateur."""
    h = 0x811c9dc5
    for o in id.encode():
        h = ((h ^ o) * 0x01000193) & 0xffffffff
    return f'{h % PARTS:02x}'


# secondes accordées à une source : un site qui ne répond pas ne doit pas bloquer les autres
LIMITES = {'pauvrete': 600, 'cjip_env': 400, 'onu': 900, 'route': 700, 'ehpad': 400, 'trains': 300, 'vacants': 300, 'sols': 300, 'hygiene': 300, 'nominations': 600, 'medecins': 500, 'impots_locaux': 500, 'votes_passes': 900, 'proximite': 300, 'acpr': 400, 'vie_locale': 900, 'ecoles': 600, 'cedh': 400, 'patrimoine': 400, 'eau': 900, 'delinquance': 600, 'vote_commune': 400, 'argent_ue': 1500, 'climat': 400, 'communes': 600, 'ccomptes': 700, 'cada': 500, 'sante': 900, 'egapro': 400, 'rappels': 300, 'enquetes': 600, 'presidentielles': 400, 'municipales': 300, 'finances': 700, 'bruxelles': 700, 'elections': 500, 'initiatives': 700, 'ademe': 400, 'amendements': 1200, 'amendements_senat': 1200, 'constit': 700, 'associations': 600, 'agenda': 500, 'questions': 1200, 'reserve': 500, 'interets': 500, 'particuliers': 900, 'entreprises': 2400, 'europe_votes': 1200, 'senat_votes': 1500, 'recours': 700, 'arcom': 500, 'lobbying': 500, 'sondages': 700, 'europe': 700, 'campagnes': 500, 'cjip': 500, 'amf': 500}
class Depassement(BaseException): pass  # hors de Exception : aucun « except » de collecteur ne doit l'avaler
def sonner(*_): raise Depassement('la source a mis trop de temps à répondre')


REPRISE = {'complet': False}


def sceau(mod):
    """Empreinte du code d'un collecteur, des outils communs et des collecteurs qu'il utilise : s'il change, la source est relue."""
    if not getattr(mod, '__file__', None): return None
    ici = Path(mod.__file__).parent; F, reste = set(), [Path(mod.__file__), ici / 'commun.py']
    while reste:
        f = reste.pop()
        if f in F: continue
        F.add(f); noms = {n.split(' as ')[0].strip() for l in re.findall(r'^import (.+)$', f.read_text(encoding='utf-8'), re.M) for n in l.split(',')} | set(re.findall(r'^from (\w+) import', f.read_text(encoding='utf-8'), re.M))
        reste += [ici / f'{n}.py' for n in noms if (ici / f'{n}.py').exists()]
    F |= {t for f in list(F) for n in re.findall(r"'redaction' / '([\w-]+\.json)'", f.read_text(encoding='utf-8')) if (t := RACINE / 'redaction' / n).exists()}  # un texte rédigé que le collecteur applique
    return hashlib.sha1(b''.join(f.read_bytes() for f in sorted(F))).hexdigest()[:12]


def recolter():
    signal.signal(signal.SIGALRM, sonner)
    CACHE.mkdir(exist_ok=True)
    recoltes, etat, relues = {}, {}, 0
    for nom, mod in SOURCES.items():
        f, t = CACHE / f'{nom}.json.gz', time.time()
        e = {'nom': nom, **mod.SOURCE, 'releve': None, 'etat': 'ok', 'notes': []}
        ancien = json.loads(gzip.decompress(f.read_bytes()).decode().translate(WINDOWS)) if f.exists() else None; marque = sceau(mod)
        if ancien and marque and not REPRISE['complet'] and ancien.get('sceau') == marque and veille.jour(ancien['releve']) == veille.jour(maintenant()) and not (nom in AVEC_RECOLTES and relues):
            e.update(releve=ancien['releve'], notes=ancien['notes'][:5], fiches=len(ancien['fiches']), relations=len(ancien['relations'])); recoltes[nom], etat[nom] = ancien, e
            print(f'{nom:14} déjà lue aujourd’hui à {ancien["releve"][11:16]} UTC'); continue
        relues += 1
        try:
            memoire = ancien['annexes'].get('cache') if ancien else None; signal.alarm(LIMITES.get(nom, 240))
            r = (mod.collecter(memoire, recoltes) if nom in AVEC_RECOLTES else mod.collecter(memoire) if nom in AVEC_CACHE else mod.collecter()).etat()
            r['releve'], r['sceau'] = maintenant(), marque
            r = json.dumps(r, ensure_ascii=False).translate(WINDOWS); f.write_bytes(gzip.compress(r.encode())); r = json.loads(r)  # même forme que relue depuis la mémoire : pas de clé numérique ni de tuple
        except Maintenance as x:
            print(f'{nom} : {x}'); e.update(etat='maintenance', fin=x.fin, erreur=str(x)[:300]); r = ancien
        except (Exception, Depassement) as x:
            traceback.print_exc()
            e.update(etat='panne', erreur=f'{type(x).__name__}: {x}'[:300])
            r = ancien
        finally: signal.alarm(0)
        if r is None:
            print(f'{nom} : aucune version valide'); etat[nom] = e
            continue
        e.update(releve=r['releve'], notes=r['notes'][:5], fiches=len(r['fiches']), relations=len(r['relations']))
        recoltes[nom], etat[nom] = r, e
        print(f"{nom:14} {e['etat']:6} {len(r['fiches']):6} fiches {len(r['relations']):6} relations {time.time() - t:5.0f} s", flush=True)
    return recoltes, etat


# ---------- personnes ----------
# même personne, mais date de naissance absente ou écrite différemment d'une source à l'autre. Cas vérifiés un par un : mandats successifs connus,
# identifiants réunis par Wikidata (Q2977355, Q3120121, Q4556137, Q61861497, Q954006) ou biographie officielle (info.gouv.fr, mer.gouv.fr)
MEMES = {'pe-1977': 'senat-95064M', 'pe-1490': 'senat-96003C', 'pe-28162': 'an-PA588886', 'pe-4359': 'senat-77053G', 'pe-2319': 'senat-95066P',
         'pe-876': 'senat-86025D', 'pe-30123': 'an-PA719946', 'senat-18153G': 'an-PA610830', 'pe-256894': 'an-PA841075', 'pe-197628': 'an-PA267424',
         'pe-197502': 'an-PA873628', 'pe-197505': 'an-PA873630', 'pe-197499': 'an-PA791658'}


def fusionner_personnes(F, R):
    """Même personne = même date de naissance ET même nom. Le nom seul ne suffit jamais."""
    par_naissance, alias = defaultdict(list), {}
    ordre = {'an': 0, 'senat': 1, 'pe': 2}
    for id in sorted((i for i, f in F.items() if f['t'] == 'personne'), key=lambda i: (ordre.get(i.split('-')[0], 9), i)):
        f = F[id]
        if not f.get('naiss'):
            continue
        nom, prenom = norm(f['nom'][0]), norm(f['nom'][1])
        for autre in par_naissance[f['naiss']]:
            g = F[autre]
            a, b = set(norm(g['nom'][0]).split()), set(nom.split())
            if (a <= b or b <= a) and norm(g['nom'][1])[:3] == prenom[:3]:
                alias[id] = autre
                g['mandats'] = g.get('mandats', []) + f.get('mandats', [])
                g['liens'] = g.get('liens', []) + f.get('liens', [])
                for k in ('prof', 'deces', 'hatvp', 'ue', 'ministres', 'siege'):
                    if f.get(k) and not g.get(k): g[k] = f[k]
                break
        else:
            par_naissance[f['naiss']].append(id)
    for id, autre in MEMES.items():
        if id in F and autre in F and id not in alias and SequenceMatcher(None, norm(F[id]['nom'][0]), norm(F[autre]['nom'][0])).ratio() > .8:
            f, g = F[id], F[autre]; alias[id] = autre
            g['mandats'], g['liens'] = g.get('mandats', []) + f.get('mandats', []), g.get('liens', []) + f.get('liens', [])
            for k in ('naiss', 'fem', 'prof', 'deces', 'hatvp', 'ue', 'ministres', 'siege'):
                if f.get(k) and not g.get(k): g[k] = f[k]
    for id in alias: del F[id]
    for r in R:
        r[0], r[2] = alias.get(r[0], r[0]), alias.get(r[2], r[2])
    return alias


def annuaire(F):
    A = defaultdict(list)
    for id, f in F.items():
        if f['t'] == 'personne': A[norm(f['n'])].append(id)
    return A


def trouver(A, F, nom, quand, test=lambda f: True):
    """Rapprochement par nom ET période : une seule personne possible, d'âge plausible à cette date."""
    an = int((quand or AUJ)[:4])
    c = [i for i in A.get(norm(nom), []) if F[i].get('naiss') and 20 <= an - int(F[i]['naiss'][:4]) <= 95 and test(F[i])]
    return c[0] if len(c) == 1 else None


# ministres dont la fiche d'élu porte un nom un peu différent. Identité confirmée par Wikidata : identifiant du Parlement européen ou de l'Assemblée, et fonction de ministre à la même date
# (Q3573659, Q1096420, Q3559456, Q3175531, Q296386, Q223949, Q366016, Q436173, Q153425, Q728645) ou même nom complet (Q3372638, Q112079050)
MINISTRES = {'min-yves-galland': 'pe-1084', 'min-claude-allegre': 'pe-1171', 'min-vincent-ansquer': 'pe-937', 'min-jean-de-lipkowski': 'pe-786', 'min-michel-debre': 'pe-888', 'min-maurice-druon': 'pe-874', 'min-philippe-douste-blazy': 'pe-1028',
             'min-roselyne-bachelot-narquin': 'an-PA332', 'min-jacques-delors': 'pe-885', 'min-bernard-tapie': 'pe-2127', 'min-paulette-guinchard-kunstler': 'an-PA1587', 'min-sabrina-agresti-roubache': 'an-PA793278'}


def gouvernements(F, R, rec):
    g, an = rec.get('gouvernement'), rec.get('assemblee')
    if not g: return
    A = annuaire(F)
    for prenom, nom, fonction, gid, deb, fin in g['annexes']['fonctions']:
        nom_c = f'{prenom} {nom}'
        id = trouver(A, F, nom_c, deb)
        if not id:  # ministre jamais élu : l'Assemblée a sa fiche, sans date de naissance. Même nom ET une fonction ministérielle à la même période.
            M = [i for i in A.get(norm(nom_c), []) if not F[i].get('naiss') and any(m[0] == 'MINISTERE' and m[4] and deb and m[4] <= (fin or AUJ) and (m[5] or AUJ) >= deb for m in F[i].get('ministres', []))]
            id = M[0] if len(M) == 1 else None
        if not id and (autre := MINISTRES.get('min-' + slug(nom_c))) in F:
            id = autre
            if F[id]['n'] != nom_c: F[id]['al'] = sorted({*F[id].get('al', []), F[id]['n']} - {nom_c}); F[id]['n'] = nom_c
        if id:
            confirme = any(m[0] == 'MINISTERE' and m[4] and deb and abs((date.fromisoformat(m[4]) - date.fromisoformat(deb)).days) < 45 for m in F[id].get('ministres', []))
            if not confirme and not F[id].get('ministres'): F[id]['rappro'] = 1
            if not fin:
                fin = max((m[5] for m in F[id].get('ministres', []) if m[4] and deb and m[4] <= deb and m[5] and m[5] > deb), default=None)
        else:
            id = 'min-' + slug(nom_c)
            F.setdefault(id, {'id': id, 't': 'personne', 'n': nom_c, 'nom': [nom, prenom]})
        R.append([id, 'gouvernement', gid, deb, fin, fonction, None])
    for prenom, nom, deb, fin in g['annexes']['presidents']:
        nom_c = f'{prenom} {nom}'
        id = trouver(A, F, nom_c, deb) or 'min-' + slug(nom_c)
        f = F.setdefault(id, {'id': id, 't': 'personne', 'n': nom_c, 'nom': [nom, prenom]})
        f.setdefault('mandats', []).append(['Président de la République', 'France', deb, fin, None, None])
    # suite du fichier historique : l'Assemblée publie les gouvernements récents. Le dernier gouvernement commun aux deux sources n'a qu'une fiche.
    ecart = lambda a, b: abs((date.fromisoformat(a) - date.fromisoformat(b)).days)
    suite, ids = sorted([x for x in (an or {'annexes': {}})['annexes'].get('gouvernements', []) if x[1] and x[1] > '2024-12-13'], key=lambda x: x[1]), {}
    for lib, deb, fin in suite:
        meme = next((i for i, f in F.items() if i.startswith('gouv-') and f.get('debut') and ecart(f['debut'], deb) < 5), None)
        ids[lib, deb] = gid = meme or f'gouv-{slug(lib)}-{deb[:4]}'
        F.setdefault(gid, {'id': gid, 't': 'institution', 'n': 'Gouvernement ' + re.sub(r'\b(Ii|Iii|Iv)\b', lambda m: m[0].upper(), titre_nom(lib)), 's': f'Gouvernement formé en {deb[:4]}', 'debut': deb})['fin'] = fin
    N = []
    for id, f in list(F.items()):
        for genre, lib, _, qual, deb, fin in f.pop('ministres', []) if f['t'] == 'personne' else []:
            if genre != 'MINISTERE': continue
            if 'en mission' in (qual or '').lower():  # un parlementaire en mission aide un ministre, il n'est pas membre du gouvernement
                f.setdefault('missions', []).append([lib, deb, fin]); continue
            cible = [x for x in suite if deb and x[1] <= deb <= (x[2] or AUJ)]
            if cible: N.append([id, 'gouvernement', ids[cible[-1][0], cible[-1][1]], deb, fin, lib if not qual or qual.lower() in lib.lower() else f'{qual}, {lib}', None])
        if f.get('missions'): f['missions'].sort(key=lambda m: m[1] or '', reverse=True)
    deja = {(r[0], r[2]) for r in N}  # à fiche égale, l'Assemblée donne les dates de fin que le fichier historique n'a plus
    R[:] = [r for r in R if r[1] != 'gouvernement' or (r[0], r[2]) not in deja] + N
    for r in R:
        if r[1] == 'gouvernement' and not r[4] and F[r[2]].get('fin'): r[4] = F[r[2]]['fin']


def presidentielles(F, R, rec):
    p = rec.get('parrainages')
    if not p: return {}
    A, cand = annuaire(F), {}
    def candidat(brut, an):
        mots = brut.split()
        nom = ' '.join(m for m in mots if m == m.upper()); prenom = ' '.join(m for m in mots if m != m.upper())
        id = trouver(A, F, f'{prenom} {nom}', f'{an}-01-01') or 'cand-' + slug(f'{prenom} {nom}')
        F.setdefault(id, {'id': id, 't': 'personne', 'n': f'{prenom} {titre_nom(nom)}', 'nom': [titre_nom(nom), prenom], 'liens': [[f'Source : parrainages de {an}, Conseil constitutionnel', parrainages.FICHIERS[int(an)][2]]]})
        return id
    totaux = {}
    for an, L in p['annexes']['totaux'].items():
        totaux[an] = []
        for brut, n in L:
            id = cand[(an, brut)] = candidat(brut, an)
            F[id].setdefault('pres', []).append([int(an), n])
            totaux[an].append([id, n])
    role = {'an': 'Député', 'senat': 'Sénat', 'pe': 'Membre du Parlement'}
    perdus = 0
    for an, ch, nom, prenom, dep, brut, quand, page in p['annexes']['parrainages']:
        actif = lambda f: any(m[0].startswith(role[ch]) and (ch == 'pe' or 'europ' not in m[0]) and (not m[2] or m[2] <= quand) and (not m[3] or m[3] >= quand) for m in f.get('mandats', []))
        id = trouver(A, F, f'{prenom} {nom}', quand, actif)
        if id: R.append([id, 'parrainage', cand[(str(an), brut)], quand, None, f'Présidentielle {an}', page])
        else: perdus += 1
    print(f'parrainages de parlementaires non rapprochés : {perdus}')
    return totaux


def declarations_interets(F, rec):
    D = (rec.get('declarations') or {'annexes': {}})['annexes'].get('declarations', {})
    par_nom, A = defaultdict(list), annuaire(F)
    for u, d in D.items(): par_nom[norm(f"{d['prenom']} {d['nom']}")].append(u)
    n = 0
    for id, f in F.items():
        if f['t'] != 'personne': continue
        lien = str(f.pop('hatvp', '') or '')
        u = '/pages_nominatives/' + lien.rstrip('/').rsplit('/', 1)[-1] if lien else None
        u = u if u in D else None
        if not u and f.get('mandats') and any(not m[3] for m in f['mandats']) and len(A[norm(f['n'])]) == 1:
            c = [x for x in par_nom.get(norm(f['n']), []) if re.search('depute|senat|europ|gouvernement', norm(' '.join(D[x]['mandats'])))]
            u = c[0] if len(c) == 1 else None
        if u:
            n += 1
            f['liens'].append(['Déclarations d’intérêts (HATVP)', 'https://www.hatvp.fr' + u])
            if D[u]['n']: f['di'] = [D[u]['n'], D[u]['date']]
    print('déclarations reliées :', n)


# ---------- médias, sondages, partis, votes ----------
ALIAS_MEDIAS = {'france tv': 'France Télévisions', 'france tele': 'France Télévisions', 'france2': 'France 2', 'france3': 'France 3', 'france5': 'France 5', 'c news': 'CNews', 'lopinion': 'L’Opinion', 'libe': 'Libération', 'bfm': 'BFM TV', 'bfmtv': 'BFM TV', 'jdd': 'Le Journal du dimanche', 'huffpost': 'Le HuffPost', 'huffington post': 'Le HuffPost', 'nouvel obs': 'L’Obs', 'obs': 'L’Obs', 'franceinfo': 'France Info', 'itele': 'CNews', 'i tele': 'CNews', 'tribune dimanche': 'La Tribune', 'figaro magazine': 'Le Figaro', 'vdn': 'La Voix du Nord', 'dna': 'Dernières Nouvelles d’Alsace', 'aujourd hui en france': 'Le Parisien'}
sans_article = lambda s: re.sub(r'^(le|la|les|l|un|une) ', '', norm(s))


def relier_sondages(F, R, rec):
    S = (rec.get('sondages') or {'annexes': {}})['annexes'].get('sondages', {})
    noms = {sans_article(f['n']): i for i, f in F.items() if f['t'] == 'media' and len(sans_article(f['n'])) > 1}
    noms |= {a: noms[sans_article(n)] for a, n in ALIAS_MEDIAS.items() if sans_article(n) in noms and a not in noms}
    motif = re.compile(r'\b(' + '|'.join(sorted(map(re.escape, noms), key=len, reverse=True)) + r')\b') if noms else None
    table, sans = [], Counter()
    for i, s in S.items():
        id = f'sondage-{i}'
        com, pour = s.get('commande') or s.get('pour'), s.get('pour')
        lus = lambda t: list(dict.fromkeys(noms[m] for m in motif.findall(norm(t)))) if motif and t else []
        if pour and len(lus(pour)) > len(lus(com)): com = pour  # la notice nomme tous les commanditaires, le titre souvent un seul
        quand = s['date'] + ('-01' if len(s['date']) == 7 else '')
        F[id] = {'id': id, 't': 'sondage', 'n': f"{'Intentions de vote' if (s['objet'] or '').strip().upper() == 'IV' else s['objet'] or 'Sondage'} ({s['institut'] or 'institut non reconnu'}, {'/'.join(reversed(s['date'].split('-')))})", 's': f"Sondage {s['institut'] or ''}{' pour ' + com if com else ''}, {s['theme'].lower()}".replace('  ', ' '), 'date': s['date'], 'liens': [['Notice officielle', s['url']]], 'sd': {k: v for k, v in s.items() if k not in ('url', 'date', 'titre') and v is not None}}
        if s['institut']:
            iid = 'institut-' + slug(s['institut'])
            F.setdefault(iid, {'id': iid, 't': 'organisation', 'n': s['institut'], 's': 'Institut de sondage'})
            R.append([iid, 'realise', id, quand, None, None, s['url']])
        cibles = list(dict.fromkeys(lus(com) + lus(pour)))
        for m in cibles: R.append([m, 'commande', id, quand, None, None, s['url']])
        if com and not cibles: sans[com] += 1
        vote = [q[1] for q in s.get('questions', []) if q[2] == 1]
        table.append([i, s['date'], s['theme'], s['institut'], com, s.get('n'), len(s.get('questions', [])), vote, s.get('sans_avis', -1) if s.get('questions') else -1, cibles])
    print('commanditaires sans média reconnu :', sans.most_common(25))
    noms_c = sorted({n for t in table for h in t[7] for n in h})
    for t in table: t[7] = [[noms_c.index(n) for n in h] for h in t[7]]
    return {'noms': noms_c, 'lignes': sorted(table, key=lambda t: (t[1], int(t[0])), reverse=True)}


def comptes_partis(F, rec):
    p = rec.get('partis')
    if not p: return
    par_nom = {norm(f['n']): i for i, f in F.items() if f['t'] == 'parti'}
    for k, c in p['annexes']['comptes'].items():
        id = par_nom.get(k) or 'cnccfp-' + slug(c['nom'])
        F.setdefault(id, {'id': id, 't': 'parti', 'n': titre_nom(c['nom']), 's': 'Parti ou groupement politique'})['comptes'] = c['ans']


def relier_votes(F, rec):
    V, par_elu = (rec.get('votes') or {'annexes': {}})['annexes'].get('cache', {}), defaultdict(dict)
    for leg, x in V.items():
        for id, ruban in x['votes'].items():
            if id in F and any(c in ruban for c in 'pcaPCA'):
                par_elu[id][leg] = ruban
                F[id].setdefault('votes', []).append([leg, sum(ruban.count(c) for c in 'pcaPCA'), sum(ruban.count(c) for c in 'PCA')])
    for id in par_elu: F[id]['votes'].sort(key=lambda v: -int(v[0]))
    return V, par_elu


# ---------- relations et résumés ----------
def consolider(R):
    """Réunit les périodes successives d'une même relation et supprime les doublons."""
    G = defaultdict(list)
    for de, t, vers, deb, fin, det, url in R:
        G[(de, t, vers, det)].append((deb or '', fin or '9999', url))
    out = []
    for (de, t, vers, det), P in G.items():
        P.sort(key=lambda p: p[:2])
        cur = list(P[0])
        for p in P[1:]:
            if p[0] <= cur[1] or (cur[1] != '9999' and p[0] and (date.fromisoformat(p[0]) - date.fromisoformat(cur[1])).days < 60):
                cur[1] = max(cur[1], p[1])
            else:
                out.append([de, t, vers, cur[0] or None, None if cur[1] == '9999' else cur[1], det, cur[2]]); cur = list(p)
        out.append([de, t, vers, cur[0] or None, None if cur[1] == '9999' else cur[1], det, cur[2]])
    return sorted(out, key=lambda r: tuple(x or '' for x in r))


def duree(a, b):
    a, b = (a or '?')[:4], b[:4] if b else ''
    return a if a == b else f'{a}–{b}' if b else f'depuis {a}'


def resumer(F, R):
    sortants = defaultdict(list)
    for r in R: sortants[r[0]].append(r)
    for id, f in F.items():
        if f['t'] != 'personne': continue
        M = f['mandats'] = sorted(f.get('mandats', []), key=lambda m: (m[2] or '', m[0]), reverse=True)
        gvt = sorted([r for r in sortants[id] if r[1] == 'gouvernement'], key=lambda r: r[3] or '', reverse=True)
        en_cours = [m for m in M if not m[3] and m[2] and not f.get('deces') and (m[0] != 'Membre du Parlement européen' or f.get('ue')) and (not m[0].startswith('Sénat') or f.get('siege'))]
        f.pop('siege', None)
        if f.pop('ue', None) and not any(m[0] == 'Membre du Parlement européen' for m in en_cours): en_cours.append(['Membre du Parlement européen', 'France', None, None, None, None])
        groupe = next((F[r[2]] for r in sorted(sortants[id], key=lambda r: r[3] or '', reverse=True) if r[1] == 'groupe' and not r[4]), None)
        ministre = [r for r in gvt if not r[4] and (r[3] or '') > '2025-06']
        if ministre: s, f['actif'] = ministre[0][5], 1
        elif en_cours:
            m = en_cours[0]; f['actif'] = 1
            s = m[0] + (f' ({m[1]})' if m[1] and m[1] != 'France' else '') + (f", {(groupe.get('al') or [groupe['n']])[0] if len(groupe['n']) > 34 else groupe['n']}" if groupe else '')
        elif any(m[0].startswith('Président de la Rép') for m in M):
            P = [m for m in M if m[0].startswith('Président de la Rép')]; s = f"Président de la République ({duree(min(m[2] for m in P), None if not P[0][3] else max(m[3] for m in P))})"
            if not P[0][3]: f['actif'] = 1
        elif any((r[5] or '').lower().startswith('premier ministre') for r in gvt):
            P = [r for r in gvt if (r[5] or '').lower().startswith('premier ministre')]; s = f"Premier ministre ({duree(min(r[3] for r in P), max(r[4] or '' for r in P) or None)})"
        elif gvt and (not M or (gvt[0][4] or '') > max((m[3] or '' for m in M), default='')):  # ministre après son dernier mandat ; même fonction dans plusieurs gouvernements de suite : une seule période
            G2 = [r for r in gvt if norm(r[5]) == norm(gvt[0][5])]; s = f"{gvt[0][5]} ({duree(min(r[3] for r in G2 if r[3]), gvt[0][4])})"
        elif M:
            deb, fin = min((m[2] for m in M if m[2]), default=None), max((m[3] for m in M if m[3]), default=None)
            noms = list(dict.fromkeys(m[0] for m in M))
            s = noms[0] + (f' et {noms[1][:1].lower()}{noms[1][1:]}' if len(noms) > 1 else '') + (f' ({duree(deb, fin)})' if deb else '')
        elif f.get('cand'): s = ('Candidature déclarée' if f['cand'][0] == 'declaree' else 'Candidature évoquée') + ' à la présidentielle de 2027'
        elif f.get('pres'): s = 'Proposé au parrainage présidentiel en ' + ' et '.join(str(p[0]) for p in sorted(f['pres']))
        else: s = f.get('s') or 'Personnalité politique'  # qualité écrite dans un dossier
        # un ancien élu national qui dirige une ville, un département ou une région : sa fonction actuelle vient d'abord
        if not f.get('actif') and not f.get('deces') and (l := min((x for x in f.get('loc', []) if re.match('Maire$|Présidente? du conseil (?:départemental|régional)', x[0])), key=lambda x: x[0] == 'Maire', default=None)):
            s = f"{l[0].split(',')[0]} ({l[1]}), {'ancienne ' if re.match('Députée|Sénatrice', s) else 'ancien ' if re.match('Premier ministre|Député|Sénateur|Membre du', s) else ''}{s[:1].lower() + s[1:]}"
        elif not f.get('actif') and not f.get('deces') and (m := re.match('(Députée|Sénatrice)|Député|Sénateur', s)): s = ('Ancienne ' if m[1] else 'Ancien ') + s[:1].lower() + s[1:]
        f['s'] = (lambda x: x[:1].upper() + x[1:])(lisible.ministre(s))
        if f.get('fem') and ministre: f['s'] = re.sub(r'^Ministre délégué\b', 'Ministre déléguée', f['s']).replace(', chargé d', ', chargée d', 1)
        if groupe and en_cours: f['fac'] = groupe['n']
        if f.get('prof'): f['prof'] = re.sub(r'^\(\d+\)\s*-\s*', '', f['prof'])
        if f.get('naiss'): f['naiss'] = int(f['naiss'][:4])
        if f.get('deces'): f['deces'] = int(f['deces'][:4])


def voir_aussi(F):
    """Signale les organisations de même nom sans les réunir : à confirmer par un identifiant."""
    formes = re.compile(r'\b(sa|sas|sasu|sarl|sca|snc|se|scs|gie|france|groupe|societe|ste)\b')
    G = defaultdict(list)
    for id, f in F.items():
        if f['t'] in ('organisation', 'representant') and (k := re.sub(' +', ' ', formes.sub('', norm(f['n']))).strip()) and len(k) > 2: G[k].append(id)
    for L in G.values():
        if 1 < len(L) < 9:
            for i in L: F[i]['voir'] = [[j, F[j]['n']] for j in L if j != i]


def dossiers(F, R):
    D = []
    for p in sorted((RACINE / 'redaction' / 'dossiers').glob('*.json')):
        d = json.loads(p.read_text(encoding='utf-8'))
        id = 'dossier-' + p.stem
        for a in d['acteurs']:
            F.setdefault(a['id'], {'id': a['id'], 't': a.get('type', 'organisation'), 'n': a['nom'], 's': a.get('qualite', 'Citée dans un dossier')})
            R.append([a['id'], 'dossier', id, d['date'], None, a['role'].rstrip('.') + (f" ({a['etape']})" if a.get('type') == 'personne' else ''), None])  # pour une personne, l'étape exacte suit partout le rôle
        for a in d['acteurs']:  # la même synthèse, en tête de fiche, pour toute personne, tout parti et toute entreprise
            moi = norm(a['nom']); court = moi.split(' ')[-1]
            dit = [f"{x['de']} : {x['t']}" for x in d.get('reponses', []) if moi in norm(x['de']) or a.get('type') == 'personne' and re.search(rf'\b{re.escape(court)}\b', norm(x['de']))]
            F[a['id']].setdefault('aff', []).append([id, d['titre'], d['domaine'], d['date'], a['role'].rstrip('.'), a['etape'], a.get('montant') or 0, dit[:2], len(d['sources']), d['verifie_le']])
        F[id] = {'id': id, 't': 'dossier', 'n': d['titre'], 's': d['domaine'], 'date': d['date'], 'dossier': d}
        D.append({k: d[k] for k in ('titre', 'domaine', 'date', 'accroche', 'procedure', 'verifie_le')} | {'id': id, 'nacteurs': len(d['acteurs']), 'nsources': len(d['sources']), 'f': d.get('formations', []), 'e': sorted({a['etape'] for a in d['acteurs']}), 'q': ', '.join(a['nom'] for a in d['acteurs'])} | ({'c': d['collection']} if d.get('collection') else {}))
    p = RACINE / 'redaction' / 'declarations-publiques.json'
    for x in json.loads(p.read_text(encoding='utf-8')) if p.exists() else []:
        if x['personne'] in F: F[x['personne']].setdefault('dits', []).append({k: x[k] for k in ('sujet', 'texte', 'date', 'source')})
        else: print('déclaration sans fiche :', x['personne'])
    return sorted(D, key=lambda d: d['verifie_le'] + d['date'], reverse=True)


def indicateurs(F, rel):
    """Ce que le site couvre, et ce qu'il couvre mal. Les écarts sont publiés, pas corrigés à la main."""
    D = [f['dossier'] for f in F.values() if f['t'] == 'dossier']; force = json.loads((RACINE / 'redaction' / 'usage-force.json').read_text(encoding='utf-8'))
    jours = lambda d: date.fromisoformat((d + '-01-01')[:10] if len(d) == 4 else (d + '-01')[:10])
    S = [s for d in D for s in d['sources']]; media = Counter(re.split(r', avec | \(', s['editeur'])[0] for s in S if not s.get('primaire')); media.update(s['editeur'] for s in force['sources'] if s.get('nature') == 'media')
    etapes = Counter(a['etape'] for d in D for a in d['acteurs'])
    durees = sorted((round((jours(d['date']) - jours(min(c['d'] for c in d['chronologie']))).days / 365.25, 1), d['titre'].split(' : ')[0], 'dossier-' + i[8:]) for i, f in F.items() if f['t'] == 'dossier' for d in [f['dossier']] if len(d['chronologie']) > 1)
    elus = [i for i, f in F.items() if f['t'] == 'personne' and f.get('actif')]
    ecrire(SORTIE / 'indicateurs.json', {
        'dossiers': len(D), 'domaines': Counter(d['domaine'] for d in D).most_common(), 'formations': sorted(Counter(x for d in D for x in d.get('formations', [])).items()), 'periodes': sorted(Counter(d['date'][:4] for d in D).items()),
        'etapes': etapes.most_common(), 'sources': len(S) + len(force['sources']), 'primaires': sum(bool(s.get('primaire')) for s in S) + sum(s.get('nature') in ('officiel', 'justice') for s in force['sources']), 'medias': media.most_common(30),
        'affirmations': sum(len(d['resume']) + len(d.get('faits', [])) + len(d['chronologie']) + len(d.get('reponses', [])) for d in D), 'relus': sum(bool(d.get('relu')) for d in D), 'verifies': [[d['titre'].split(' : ')[0], d['verifie_le'], d['procedure'], 'dossier-' + i[8:]] for i, f in F.items() if f['t'] == 'dossier' for d in [f['dossier']]],
        'corrections': (RACINE / 'pages' / 'corrections.html').read_text(encoding='utf-8').count('<li>'), 'durees': [d for d in durees if d[0] >= 0],
        'dirigeants': [sum(any(r[0] == 'dirige' and not r[1] for r in rel[i]) for i in elus), len(elus)], 'campagnes': [sum(len(f.get('camp', [])) for f in F.values()), sum(1 for f in F.values() if f.get('camp'))]})


LOI = re.compile(r"((?:projet|proposition) de (?:loi|résolution)\b.*)", re.I)
def nom_loi(titre):
    """Nom du texte tel que l'Assemblée l'écrit, sans la lecture ni la mention entre parenthèses."""
    m = LOI.search(titre)
    if not m: return None
    t = re.sub(r'\s*\((?:première|deuxième|nouvelle|lecture|texte|procédure|suite|seconde|troisième).*$', '', m[1], flags=re.I).strip(' .,')
    return t[0].upper() + t[1:]


def sujet_loi(titre):
    """Sujet du texte sans la formule d'usage, pour les étiquettes courtes."""
    t = nom_loi(titre) or titre
    t = re.sub(r"^(?:projet|proposition) de (?:loi|résolution)(?: organique| constitutionnelle| européenne)?,? *(?:adoptée? par le sénat,? *(?:après engagement de la procédure accélérée,? *)?)?(?:visant (?:à |au |aux )?|relati(?:f|ve)s? (?:à |au |aux )|portant |tendant (?:à |au )|pour )?", '', t, flags=re.I).strip(' ,') or t
    return t[0].upper() + t[1:]


def lois(V):
    """Un enregistrement par texte : le vote sur l'ensemble quand il existe, et le nombre de scrutins publics."""
    out = []
    for leg, x in V.items():
        T = {}
        for i, s in enumerate(x['scrutins']):
            n = nom_loi(s[2])
            if not n: continue
            t = T.setdefault(norm(n)[:150], [int(leg), n, 0, s[1], []])
            t[2] += 1; t[3] = max(t[3], s[1])
            if re.match(r"l['’]ensemble", s[2], re.I): t[4].append([s[0], s[1], s[3], s[4], s[5], s[6]])
        out += T.values()
    return sorted(out, key=lambda t: (t[3], t[1]), reverse=True)


def presidentielle_2027(F, rec, tab):
    """Candidatures annoncées, résultats et comptes de 2022. Mêmes champs pour tous, ordre alphabétique."""
    p = rec.get('presidentielle')
    if not p: return None
    red = json.loads((RACINE / 'redaction' / 'presidentielle.json').read_text(encoding='utf-8'))
    A = annuaire(F)
    def fiche_de(nom):
        c = A.get(norm(nom), [])
        if len(c) == 1: return c[0]
        if c: print('candidature homonyme, fiche séparée :', nom)
        id = 'cand-' + slug(nom)
        F.setdefault(id, {'id': id, 't': 'personne', 'n': nom, 'nom': [nom.split(' ', 1)[-1], nom.split(' ')[0]]})
        return id
    limite = f'{int(AUJ[:4]) - 1}{AUJ[4:]}'
    recents = [l for l in tab['lignes'] if l[1] >= limite and l[7] and l[2] == 'Présidentielle']
    presence = Counter(norm(tab['noms'][h]) for l in recents for h in {h for q in l[7] for h in q})
    C, vus = [], set()
    for nom, parti, statut, source, maj in p['annexes']['candidats']:
        id = fiche_de(nom); vus.add(norm(nom))
        if not F[id].get('mandats'): F[id]['n'] = nom  # le fichier des gouvernements écrit « De Villepin »
        F[id]['cand'] = [statut, parti, source, maj]
        F[id].setdefault('liens', []).append(['Annonce de la candidature', source])
        C.append([id, F[id]['n'], statut, parti, source, presence.get(norm(nom), 0)])
    cle = lambda c: (norm(' '.join(c[1].split(' ')[1:])), c[1])
    noms_c = {norm(n): n for n in tab['noms']}
    autres = []
    for n, k in presence.items():
        if n in vus: continue
        c = A.get(n, [])
        autres.append([c[0] if len(c) == 1 else None, noms_c[n], k])
    comptes = red['comptes']['2022']['lignes']
    R = []
    # second tour : le fichier commun date du soir du vote. Les chiffres définitifs, après contrôle, sont dans le fichier par département.
    X = (((rec.get('presidentielles') or {}).get('annexes', {}).get('cache') or {}).get('X') or {}).get('2022', {}).get('2'); fin = {}
    if X:
        ex = sum(v[2] for v in X[1].values()); fin = {norm(n): [sum(v[3 + j] for v in X[1].values()), round(sum(v[3 + j] for v in X[1].values()) / ex * 100, 2)] for j, n in enumerate(X[0])}
    for nom, t in p['annexes']['resultats']['2022'].items():
        if '2' in t and norm(nom) in fin: t = {**t, '2': fin[norm(nom)]}
        id = fiche_de(nom); c = next((v for k, v in comptes.items() if norm(k) == norm(nom)), None)
        F[id]['pr22'] = [t['1'], t.get('2'), c]
        F[id].setdefault('liens', [])
        R.append([id, F[id]['n'], t['1'], t.get('2'), c])
    return {'maj': max(c[4] or '' for c in p['annexes']['candidats']), 'recents': len(recents), 'candidats': sorted(C, key=cle), 'autres': sorted(autres, key=cle), 'calendrier': red['calendrier'],
            'resultats2022': sorted(R, key=cle), 'colonnes': red['comptes']['2022']['colonnes'], 'source_comptes': red['comptes']['2022']['source']}


def relier_verifications(F, rec):
    """Rattache une vérification à la personne ou au parti dont l'affirmation est vérifiée, jamais aux personnes seulement citées."""
    V = (rec.get('verifications') or {'annexes': {}})['annexes'].get('verifications', [])
    noms = defaultdict(list)
    for id, f in F.items():
        if f['t'] in ('personne', 'parti'): noms[norm(f['n'])].append(id)
    out = []
    for v in V:
        L = noms.get(norm(v['auteur']), [])
        id = L[0] if len(L) == 1 else None
        if id: F[id].setdefault('verif', []).append({k: v[k] for k in ('dit', 'verdict', 'media', 'date', 'url')})
        out.append([id, v['auteur'], v['dit'], v['verdict'], v['media'], v['date'], v['url'], v.get('dit_le')])
    for f in F.values():
        if f.get('verif'): f['verif'].sort(key=lambda v: v['date'], reverse=True)
    return sorted(out, key=lambda v: (v[5], v[6]), reverse=True)


def relier_marches(F, R, rec):
    """Marchés par entreprise, et une relation avec les acheteurs publics qui lui en ont attribué le plus."""
    M = (rec.get('marches') or {'annexes': {}})['annexes'].get('marches', {})
    for s, m in M.items():
        id = f'siren-{s}'
        if id not in F or 'derniers' not in m: continue
        F[id]['marches'] = m
        for a, nom, n in m['acheteurs'][:5]:
            if not nom or a == s or not a.isdigit(): continue
            aid = f'siren-{a}'
            F.setdefault(aid, {'id': aid, 't': 'institution', 'n': titre_nom(nom), 's': 'Acheteur public', 'liens': [['Annuaire des entreprises', f'https://annuaire-entreprises.data.gouv.fr/entreprise/{a}']]})
            R.append([id, 'marche', aid, None, None, f"{n} marché{'s' if n > 1 else ''}", None])
    return len(M)


def relier_campagnes(F, rec):
    """Compte de campagne rattaché si le nom est unique dans le registre et si un mandat existe dans le même département."""
    E, n = (rec.get('campagnes') or {'annexes': {}})['annexes'].get('campagnes', {}), 0
    A = annuaire(F); cle = lambda s: re.sub(r'\b0?1 ?ere\b|\bdepartement (?:de|du|des|d|de la)\b', '', norm(s)).strip()
    for id, (an, genre, L) in E.items():
        for nom, prenom, dept, circo, dep, recettes, dons, partis, perso, rfe, dec in L:
            C = A.get(norm(f'{prenom} {nom}'), [])
            if len(C) != 1: continue
            f = F[C[0]]
            if genre == 'Européennes':
                if not any('europ' in m[0] for m in f.get('mandats', [])) and not f.get('cand') and not f.get('pres'): continue
                lieu = 'Tête de liste'
            else:
                if not any(m[1] and cle(dept) and cle(m[1].split(',')[0]) == cle(dept) for m in f.get('mandats', [])): continue
                lieu = circo or dept
            f.setdefault('camp', []).append([an, genre, lieu, dep, recettes, dons, partis, perso, rfe, dec, f'https://www.data.gouv.fr/datasets/{id}']); n += 1
    for f in F.values():
        if f.get('camp'): f['camp'].sort(key=lambda x: x[0], reverse=True)
    return n


FAMILLES = {'rassemblement national': ('rassemblement national',), 'la france insoumise': ('la france insoumise',), 'parti socialiste': ('socialiste', 'nouvelle gauche'), 'les republicains': ('les republicains', 'droite republicaine', 'union pour un mouvement populaire', 'rassemblement union pour un mouvement populaire'),
            'renaissance': ('renaissance', 'la republique en marche', 'ensemble pour la republique'), 'la republique en marche': ('la republique en marche', 'renaissance'), 'mouvement democrate': ('mouvement democrate', 'democrate', 'les democrates'), 'horizons': ('horizons',), 'parti communiste francais': ('gauche democrate et republicaine',),
            'europe ecologie les verts': ('ecologiste',), 'les ecologistes': ('ecologiste',)}
PARTIS_UE = {'rassemblement national': ('RN',), 'la france insoumise': ('LFI',), 'parti socialiste': ('PS',), 'les republicains': ('Les Républicains', 'LR'), 'renaissance': ('Ren', 'LaREM/MoDEM'), 'la republique en marche': ('LaREM/MoDEM', 'Ren'), 'mouvement democrate': ('MoDem', 'LaREM/MoDEM'), 'horizons': ('Hor',),
             'europe ecologie les verts': ('Europe Écologie', 'Les Écologistes'), 'les ecologistes': ('Les Écologistes', 'Europe Écologie'), 'reconquete': ('R',)}
def nom_national(n):
    """Nom exact d'un parti national. « Parti socialiste guyanais » n'est pas le Parti socialiste."""
    n = norm(n); return {'les ecologistes eelv': 'les ecologistes', 'les ecologistes europe ecologie les verts': 'les ecologistes', 'union pour un mouvement populaire': 'les republicains'}.get(n, n)


def votes_europe(F, alias, rec):
    """Un fichier commun et un ruban par élu. Un parti est reconnu par son sigle officiel, table publiée ici."""
    C = (rec.get('europe_votes') or {'annexes': {}})['annexes'].get('cache') or {}
    if not C.get('votes'): return 0
    T = C.get('titres', {}); ecrire(SORTIE / 'votes' / 'europe.json', {'votes': [[v[0], v[1], T.get(v[3]) or v[2], v[3], v[4], v[5], v[6], v[7], v[8], 0 if T.get(v[3]) else 1] for v in C['votes']], 'noms': C['noms']})
    for g, X in C['partis'].items(): ecrire(SORTIE / 'votes' / 'europe' / 'partis' / f'{g}.json', X)  # un fichier par parti : une fiche n'ouvre que le sien
    n = 0
    for m, ruban in C['elus'].items():
        if (id := alias.get(m, m)) in F: F[id]['veu'] = 1; n += 1; ecrire(SORTIE / 'votes' / 'europe' / f'{id}.json', ruban)
    for f in F.values():
        if f['t'] == 'parti' and (S := PARTIS_UE.get(nom_national(f['n']))):
            if P := [p for p, (_, sigle) in C['noms'].items() if sigle in S and p in C['partis']]: f['gpe'] = P
    print('votes européens :', n, 'élus ;', {f['n']: f['gpe'] for f in F.values() if f.get('gpe')}, C['noms'])
    return n


def groupes_des_partis(F, V):
    """Groupe de l'Assemblée correspondant à chaque parti, par une table écrite à la main et publiée ici."""
    G = {g[0] for x in V.values() for s in x.get('groupes', []) for g in s if g[0] in F}
    for id, f in F.items():
        if f['t'] == 'parti' and (P := FAMILLES.get(nom_national(f['n']))):
            L = sorted((g for g in G if any(norm(F[g]['n']).removeprefix('groupe ').startswith(p) for p in P)), key=lambda g: (F[g].get('s', ''), g), reverse=True)
            if L: f['gpv'] = [[g, F[g]['n'], F[g].get('s', '')] for g in L]
    for g in G: F[g]['gpv'] = [[g, F[g]['n'], F[g].get('s', '')]]


def testes(F, tab):
    """Rattache à chaque personnalité les sondages où son nom figure parmi les hypothèses."""
    noms = defaultdict(list)
    for id, f in F.items():
        if f['t'] == 'personne' and f.get('n'): noms[norm(f['n'])].append(id)
    for l in tab['lignes']:
        for h in sorted({h for q in l[7] for h in q}):
            L = noms.get(norm(tab['noms'][h]), [])
            if len(L) == 1:  # homonymes : pas de rattachement automatique
                t = F[L[0]].setdefault('tst', [0, []]); t[0] += 1
                if len(t[1]) < 12: t[1].append(['sondage-' + l[0], f"{l[3] or 'Institut non reconnu'}{' pour ' + l[4] if l[4] else ''}", l[1]])


def voisinage(F, rel, poids):
    """Fabrique la fonction qui donne les relations les plus récentes d'une fiche, résumées en une ligne."""
    def court(f):
        if f['t'] == 'sondage': t = f['s'].removeprefix('Sondage ').strip().rsplit(', ', 1)[0]; return 'Sondage ' + t if t.startswith('pour ') else t
        if f['t'] == 'decision' and f.get('montants'): e = max(f['montants'], key=lambda m: m[1])[0]; return F[e]['n'] if e in F else f['n']
        return re.sub(r'^(Décision \S+) :.*', r'\1', f['n']) if f['t'] == 'decision' else f['n'].split(' : ')[0] if f['t'] == 'dossier' else f['n']
    an = lambda d: (d or '')[:4]
    def dit(r):
        if r[0] == 'sanction' and str(r[7] or '').isdigit(): return f"{int(r[7]):,} €".replace(',', '\u202f')
        if r[0] == 'parrainage': return ('parrainage donné, ' if not r[1] else 'parrainage reçu, ') + an(r[5])
        q = an(r[5]) if r[5] and r[6] and an(r[5]) == an(r[6]) else f'{an(r[5])}–{an(r[6])[2:]}' if r[5] and r[6] else ('depuis ' if r[0] in ('groupe', 'rattachement', 'gouvernement', 'membre', 'client') else '') + an(r[5]) if r[5] else ''
        return ', '.join(x for x in (r[7] if r[7] and r[7] != 'Situation actuelle' and len(r[7]) < 60 else '', q) if x)
    def feuilles(id, n):  # une relation par famille à tour de rôle : aucune famille n'est favorisée
        G, out, vus = defaultdict(list), [], {id}
        for r in sorted(rel[id], key=lambda r: (bool(r[6]), -int(an(r[6]) or an(r[5]) or 0), -poids[r[2]], r[2])): G[(r[0], r[1])].append(r)
        cles, k = sorted(G), 0
        while len(out) < n and any(len(G[c]) > k for c in cles):
            for c in cles:
                if len(G[c]) > k and len(out) < n and G[c][k][2] not in vus:
                    r = G[c][k]; vus.add(r[2]); out.append([r[2], court(F[r[2]]), r[4], poids[r[2]], dit(r)])
            k += 1
        return out
    return court, feuilles


def accueil(F, rel, poids, tab, V, stats, P27=None, force=None, verifs=()):
    """Petit arbre de l'accueil. Chaque choix suit une règle chiffrée, la même pour tous, décrite dans la méthode."""
    court, feuilles = voisinage(F, rel, poids)
    noeud = lambda id, n=8: [id, court(F[id]), TYPES.index(F[id]['t']), poids[id], '', feuilles(id, n)]
    par = lambda t: [i for i, f in F.items() if f['t'] == t]
    limite = max((l[1] for l in tab['lignes']), default='')[:4]
    limite = f'{int(limite) - 1}{max(l[1] for l in tab["lignes"])[4:10]}' if limite else ''
    presence = Counter(norm(tab['noms'][h]) for l in tab['lignes'] if l[1] >= limite for h in {h for q in l[7] for h in q})
    noms = defaultdict(list)
    for i in par('personne'): noms[norm(F[i]['n'])].append(i)
    elus = [noms[n][0] for n, _ in sorted(presence.items(), key=lambda x: (-x[1], x[0])) if len(noms.get(n, [])) == 1][:18] or sorted(par('personne'), key=lambda i: (-poids[i], i))[:18]
    actuels = Counter(r[2] for i in par('personne') for r in rel[i] if r[0] == 'rattachement' and not r[1] and not r[6])
    def possede(id, vus):
        if id in vus: return set()
        vus.add(id); out = set()
        for r in rel[id]:
            if r[0] == 'propriete' and not r[1]: out |= ({r[2]} if F[r[2]]['t'] == 'media' else set()) | possede(r[2], vus)
        return out
    med = {i: len(possede(i, set())) for i in par('proprietaire')}
    scr = []
    for leg in sorted(V, key=int, reverse=True)[:1]:
        for i in range(len(V[leg]['scrutins']) - 1, -1, -1):
            x = V[leg]['scrutins'][i]
            if x[2].lower().startswith("l'ensemble") and len(scr) < 14:
                g = V[leg]['groupes'][i] if V[leg].get('groupes') else []
                texte = sujet_loi(x[2])
                scr.append([f'#/vote/{leg}-{x[0]}', texte[:90], -1, x[4] + x[5], ('adopté le ' if x[3] else 'rejeté le ') + '/'.join(reversed(x[1].split('-'))), [[a[0], F[a[0]]['n'] if a[0] in F else 'Groupe', TYPES.index('institution'), a[2] + a[3] + a[4], {'p': 'pour', 'c': 'contre', 'a': 'abstention'}.get(a[1], 'partagé') if a[2] + a[3] + a[4] else 'aucun vote'] for a in g]])
    dec = sorted((i for i in par('decision') if not F[i].get('genre')), key=lambda i: (-(F[i].get('total') or 0), i))[:16]
    gouv = sorted((i for i in F if i.startswith('gouv-')), key=lambda i: max((r[5] or '' for r in rel[i]), default=''), reverse=True)[:14]
    B = [['dossiers', 'Affaires', 'dossier', stats['fiches']['dossier'], '#/dossiers', [noeud(i) for i in sorted(par('dossier'), key=lambda i: F[i]['date'], reverse=True)[:18]]],
         ['elus', 'Élus et dirigeants', 'personne', stats['fiches']['personne'], '#/acteurs?t=personne', [noeud(i) for i in elus]],
         ['gouvernements', 'Gouvernements', 'institution', sum(i.startswith('gouv-') for i in F), '#/acteurs?t=institution', [noeud(i) for i in gouv]],
         ['lobby', 'Lobbying', 'representant', stats['fiches']['representant'], '#/acteurs?t=representant', [noeud(d[0]) for d in stats['depenses'][:16]]],
         ['medias', 'Médias et milliardaires', 'media', stats['fiches']['media'] + stats['fiches']['proprietaire'], '#/medias', [noeud(i) for i in sorted(med, key=lambda i: (-med[i], F[i]['n']))[:16]]],
         ['partis', 'Partis', 'parti', stats['fiches']['parti'], '#/acteurs?t=parti', [noeud(i) for i, _ in sorted(actuels.items(), key=lambda x: (-x[1], x[0]))[:14]]],
         ['decisions', 'Sanctions', 'decision', stats['fiches']['decision'], '#/acteurs?t=decision', [noeud(i) for i in dec]],
         ['sondages', 'Sondages', 'sondage', stats['fiches']['sondage'], '#/sondages', [noeud('sondage-' + l[0], 6) for l in tab['lignes'][:16]]],
         ['votes', 'Votes des lois', 'vote', stats['scrutins'], '#/votes', scr]]
    if P27:  # ordre tiré au sort chaque jour : aucun candidat n'est mis en avant
        C = [c for c in P27['candidats'] if c[2] == 'declaree']; random.Random(AUJ).shuffle(C)
        B.append(['presidentielle', 'Présidentielle 2027', 'personne', len(C), '#/presidentielle', [noeud(c[0], 6) for c in C]])
    if force:
        M = {'officiel': 'chiffre officiel', 'media': 'décompte d’un média', 'asso': 'témoignages reçus'}
        H = []
        for p in force['parties']:
            K = [[None, s['titre'] + ', ' + a, TYPES.index('institution'), v, f'{v:,}'.replace(',', '\u202f')] for s in p.get('series', []) for a, v in s['donnees'][-1:]] + [[None, c['quoi'].split(',')[0][:70], TYPES.index('institution'), c['n'], f"{c['n']:,}".replace(',', '\u202f') + ', ' + M[c['nature']]] for c in p.get('constats', [])] + [[None, d['nom'], TYPES.index('institution'), 1, d['issue'] + ', ' + d['d'][:4]] for d in p.get('decisions', [])]
            H.append([f"#/force?p={p['cle']}", p['titre'], -1, max(1, len(K)), f"{len(K)} {'éléments' if len(K) > 1 else 'élément'}" if K else 'déclarations', K[:9]])
        B.append(['force', 'Usage de la force', 'force', sum(len(p.get('series', [])) + len(p.get('constats', [])) + len(p.get('decisions', [])) for p in force['parties']), '#/force', H])
    if verifs:
        G = defaultdict(list)
        for v in verifs:
            if v[0]: G[v[0]].append(v)
        noms = sorted(G); random.Random(AUJ).shuffle(noms)
        B.append(['verifications', 'Affirmations vérifiées', 'vote', len(verifs), '#/verifications', [[i, court(F[i]), TYPES.index(F[i]['t']), len(G[i]), '', [[None, v[3], TYPES.index('institution'), 1, f'{v[4]}, {v[5][:4]}'] for v in G[i][:8]]] for i in noms[:18]]])
    return {'construit': maintenant(), 'types': TYPES + ['vote'], 'compte': stats['fiches'], 'branches': B}


def eventail(F, rel, poids, tab, V, P27, force, verifs):
    """Le registre entier en éventail : branche, groupe, puis une case par fiche. Dans chaque groupe, les fiches les plus reliées sont les plus proches du centre."""
    par = lambda t: [i for i, f in F.items() if f['t'] == t]
    item = lambda i: [i, F[i]['n'].split(' : ')[0] if F[i]['t'] == 'dossier' else F[i]['n'][:90], poids[i]]
    def groupes(L, cle, ordre=None, lien=None):
        G = defaultdict(list)
        for i in L: G[cle(i)].append(i)
        noms = sorted(G, key=ordre or (lambda n: norm(n)))
        return [[n, (lien or (lambda n: None))(n), [item(i) for i in sorted(G[n], key=lambda i: (-poids[i], norm(F[i]['n']), i))]] for n in noms]
    q = lambda **k: '#/acteurs?' + urllib.parse.urlencode(k)
    B = []
    if P27:
        G = {'declaree': [], 'pressentie': []}
        for c in P27['candidats']: G[c[2]].append(c[0])
        B.append(['presidentielle', 'Présidentielle 2027', 'personne', '#/presidentielle', [[n, '#/presidentielle', sorted((item(i) for i in G[k]), key=lambda x: norm(' '.join(x[1].split(' ')[1:])))] for k, n in (('declaree', 'Candidatures déclarées'), ('pressentie', 'Candidatures évoquées')) if G[k]]])
    gouv = [i for i in F if i.startswith('gouv-')]
    debut = lambda i: F[i].get('debut') or max((r[5] or '' for r in rel[i]), default='')
    B.append(['gouvernements', 'Gouvernements', 'institution', '#/acteurs?t=institution', groupes(gouv, lambda i: f"Années {debut(i)[:3]}0" if debut(i) else 'Date inconnue', lambda n: n)])
    pers = par('personne')
    actifs = [i for i in pers if F[i].get('actif')]
    dernier = lambda i: max([m[3] or m[2] or '' for m in F[i].get('mandats', [])] + [r[6] or r[5] or '' for r in rel[i] if r[0] == 'gouvernement' and not r[1]], default='')
    anciens = [i for i in pers if not F[i].get('actif')]
    chambre = lambda i: next((n for m, n in (('Député', '1'), ('Sén', '2'), ('Membre', '3')) if any(x[0].startswith(m) and not x[3] for x in F[i].get('mandats', []))), '4')
    rang = {F[i].get('fac'): chambre(i) for i in actifs}
    B.append(['elus', 'Élus en fonction', 'personne', '#/acteurs?t=personne', groupes(actifs, lambda i: F[i].get('fac') or 'Autres fonctions', lambda n: (rang.get(n, '5') if n != 'Autres fonctions' else '5', norm(n)), lambda n: q(t='personne', a=1, g=n) if n != 'Autres fonctions' else None)])
    B.append(['anciens', 'Anciens élus', 'personne', '#/acteurs?t=personne&a=', groupes(anciens, lambda i: ('Sans mandat national' if not dernier(i) else f'Années {dernier(i)[:3]}0' if dernier(i) > '1945' else 'Avant 1945'), lambda n: n, lambda n: '#/acteurs?t=personne&a=')])
    L = lois(V); G = defaultdict(list)
    for k, l in enumerate(L): G[l[3][:4]].append([f"#/vote/{l[0]}-{l[4][-1][0]}" if l[4] else f'#/votes?t={k}', sujet_loi(l[1])[:90], l[2]])
    B.append(['votes', 'Votes des lois', 'vote', '#/votes', [[a, '#/votes', sorted(G[a], key=lambda x: (-x[2], x[1]))] for a in sorted(G)]])
    pa = par('parti')
    B.append(['partis', 'Partis', 'parti', '#/acteurs?t=parti', groupes(pa, lambda i: 'Avec des parlementaires rattachés' if any(r[0] == 'rattachement' for r in rel[i]) else 'Comptes publiés' if F[i].get('comptes') else 'Autres')])
    B.append(['dossiers', 'Affaires', 'dossier', '#/dossiers', groupes(par('dossier'), lambda i: F[i]['s'], lien=lambda n: '#/dossiers?d=' + urllib.parse.quote(n))])
    sorte = lambda i: re.sub(r'^(Cabinet de conseil|Société commerciale|Organisation (?:syndicale et )?professionnelle|Fédération professionnelle|Syndicat|Établissement public).*', r'\1', F[i]['s'].split(',')[0])
    fam = {'Société commerciale': 'Entreprises', 'Cabinet de conseil': 'Cabinets de conseil', "Cabinet d'avocats": 'Cabinets d’avocats', 'Association': 'Associations', 'Fondation': 'Fondations', 'Chambre consulaire': 'Chambres consulaires', 'Établissement public': 'Établissements publics',
           'Organisation professionnelle': 'Organisations professionnelles', 'Organisation syndicale et professionnelle': 'Organisations professionnelles', 'Fédération professionnelle': 'Organisations professionnelles', 'Syndicat': 'Organisations professionnelles'}
    B.append(['lobby', 'Lobbying', 'representant', '#/acteurs?t=representant', groupes(par('representant'), lambda i: fam.get(sorte(i), 'Autres organisations'))])
    AUT = {None: 'Autorité de la concurrence', 'amf': 'Autorité des marchés financiers', 'acpr': 'Autorité de contrôle prudentiel et de résolution', 'cjip': 'Conventions judiciaires', 'cjipe': 'Conventions judiciaires sur l’environnement'}
    B.append(['decisions', 'Décisions', 'decision', '#/autorites', groupes(par('decision'), lambda i: AUT[F[i].get('genre')], None, lambda n: '#/autorites?a=' + next(k or 'adlc' for k, v in AUT.items() if v == n))])
    B.append(['medias', 'Médias et milliardaires', 'media', '#/medias', groupes(par('proprietaire'), lambda i: 'Propriétaires', lien=lambda n: '#/medias') + groupes(par('media'), lambda i: {'Presse': 'Presse', 'Télévision': 'Télévision', 'Radio': 'Radio', 'Site': 'Sites'}.get(F[i]['s'].split(' ')[0].split(',')[0], 'Autres médias'))])
    B.append(['sondages', 'Sondages', 'sondage', '#/sondages', groupes(par('sondage'), lambda i: (F[i].get('date') or '?')[:4], lambda n: n)])
    if verifs: B.append(['verifications', 'Affirmations vérifiées', 'verif', '#/verifications', [[n, '#/verifications', [[f'#/verifications?q={urllib.parse.quote(v[1])}', f'{v[1]} : {v[2]}'[:90], 1] for v in verifs if v[3] == n]] for n in sorted({v[3] for v in verifs})]])
    if force: B.append(['force', 'Usage de la force', 'force', '#/force', [[p['titre'], f"#/force?p={p['cle']}", [[f"#/force?p={p['cle']}", x[:90], 1] for x in [s['titre'] for s in p.get('series', [])] + [f"{c['n']:,} {c['quoi']}".replace(',', '\u202f', 1) if c['n'] > 999 else f"{c['n']} {c['quoi']}" for c in p.get('constats', [])] + [d['nom'] for d in p.get('decisions', [])] + ([p['tableau']['titre']] if p.get('tableau') else [])] or [[f"#/force?p={p['cle']}", 'Déclarations publiques', 1]]] for p in force['parties']]])
    ecrire(SORTIE / 'eventail.json', {'construit': maintenant(), 'branches': [[c, n, t, l, [[g[0], g[1], len(g[2])] for g in G]] for c, n, t, l, G in B]})
    ecrire(SORTIE / 'eventail-noms.json', {c: [g[2] for g in G] for c, _, _, _, G in B})
    print('éventail :', {b[0]: sum(len(g[2]) for g in b[4]) for b in B})


def carte_elus(F, rec):
    """Élus nationaux en fonction, rangés par département ou collectivité."""
    C = (rec.get('carte') or {'annexes': {}})['annexes'].get('carte', [])
    code = {norm(d[1]): d[0] for d in C if len(d) < 6 or d[5] != 1}
    alias = {'reunion': 'la reunion', 'guadeloupe': 'guadeloupe'}
    E, ailleurs, noms = defaultdict(list), defaultdict(list), {}
    for id, f in F.items():
        if f['t'] != 'personne': continue
        for m in f.get('mandats', []):
            if m[3] or not m[2] or not re.match('Député|Sén', m[0]) or f.get('deces'): continue
            lieu = m[1].split(',')[0]; n = norm(lieu); c = code.get(n) or code.get(alias.get(n, ''))
            if not c: lieu = noms.setdefault(re.sub(r'^iles ', '', n), lieu)  # « Polynésie Française » et « Polynésie française »
            (E[c] if c else ailleurs[lieu]).append([id, f['n'], m[0], m[1].split(', ')[1] if ', ' in m[1] else '', f.get('fac', '')])
    tri = lambda L: sorted(L, key=lambda e: (e[2][0], int((re.match(r'\d+', e[3]) or ['0'])[0]), norm(e[1])))
    ecrire(SORTIE / 'carte.json', {'departements': C, 'elus': {c: tri(L) for c, L in sorted(E.items())}, 'ailleurs': [[n, tri(L)] for n, L in sorted(ailleurs.items(), key=lambda x: norm(x[0]))]})
    print('carte :', len(C), 'contours,', sum(map(len, E.values())), 'élus placés,', {n: len(L) for n, L in ailleurs.items()})


def dates(F, rel, V, P27, force, refs=(), passees=()):
    """Frise : une ligne par événement daté, avec sa fiche. [date, genre, titre, texte, lien]"""
    E = []
    for id, f in F.items():
        if f['t'] == 'dossier':
            for c in f['dossier']['chronologie']: E.append([c['d'], 'affaire', f['n'].split(' : ')[0], c['t'], '#/fiche/' + id])
        elif f['t'] == 'decision' and f.get('date'):
            noms = [r[3] for r in rel[id] if r[0] in ('sanction', 'convention')]
            E.append([f['date'], 'convention' if f.get('genre') in ('cjip', 'cjipe') else 'sanction', re.sub(r'^Décision \S+ : ?', '', f['n'])[:140], [len(noms), f.get('total') or 0], '#/fiche/' + id])
        elif id.startswith('gouv-'):
            d = f.get('debut') or min((r[5] for r in rel[id] if r[5]), default=None)
            if d: E.append([d, 'gouvernement', f['n'], '', '#/fiche/' + id])
    for l in lois(V):
        for v in l[4][-1:]:
            E.append([v[1], 'loi', sujet_loi(l[1])[:140], [v[2], v[3], v[4], v[5], l[2]], f'#/vote/{l[0]}-{v[0]}'])
    for p in force['parties']:
        for d in p.get('decisions', []): E.append([d['d'], 'force', f"{d['nom']} : {d['issue'].lower()}", d['t'], '#/force?p=cedh'])
    for n in refs or ():
        E.append([n['date'], 'referendum', 'Référendum : ' + (n.get('nom') or 'objet à venir'), f"{'Oui' if n['oui'] > 50 else 'Non'} à {max(n['oui'], 100 - n['oui']):.1f} %. Abstention : {n['abst']:.1f} %".replace('.0 %', ' %').replace('.', ',').replace('%, Ab', '%. Ab'), '#/referendums?d=' + n['date']])
    for d, nom, p, an in passees or (): E.append([d, 'election', f'Présidentielle : {nom} élu', f'{p:.2f} % au second tour'.replace('.', ','), f'#/elections?a={an}'])
    if P27:
        for d, t in P27['calendrier']['dates']: E.append([d, 'election', 'Présidentielle 2027', t, '#/presidentielle'])
    E.sort(key=lambda e: (e[0], e[1], e[2]), reverse=True); ecrire(SORTIE / 'dates.json', E); return E


def memes_noms(x, avant, F):
    """Dans une liste, un nom placé à côté de son identifiant devient celui de la fiche : « BAYER SAS » → « Bayer SAS »."""
    if isinstance(x, dict): return {k: memes_noms(v, avant, F) for k, v in x.items()}
    if not isinstance(x, (list, tuple)): return x
    L = [memes_noms(v, avant, F) for v in x]
    for i, a in enumerate(L):
        if isinstance(a, str) and a in avant and avant[a] != F[a]['n']:
            for j in (i - 1, i + 1):
                if 0 <= j < len(L) and isinstance(L[j], str) and L[j] == avant[a]: L[j] = F[a]['n']
    return L


def principal():
    rec, etat = recolter()
    essentiels = [s for s in ('assemblee', 'senat', 'lobbying') if s not in rec]
    if essentiels: sys.exit(f'Sources essentielles sans version valide : {essentiels}. Rien n’est publié.')
    F, R = {}, []
    for r in rec.values():
        for id, f in r['fiches'].items():
            if id in F and f['t'] == 'representant': F[id].update(f)
            else: F.setdefault(id, f)
        R += r['relations']
    alias = fusionner_personnes(F, R)
    gouvernements(F, R, rec); totaux = presidentielles(F, R, rec); declarations_interets(F, rec)
    tab_sondages = relier_sondages(F, R, rec); comptes_partis(F, rec); V, par_elu = relier_votes(F, rec)
    P27 = presidentielle_2027(F, rec, tab_sondages); verifs = relier_verifications(F, rec); relier_marches(F, R, rec); print('comptes de campagne rattachés :', relier_campagnes(F, rec))
    testes(F, tab_sondages); relier.vagues(tab_sondages, F)
    relier_elus.retirer_particuliers(F, R, rec); D = dossiers(F, R)
    attente = {}; poser = attente.__setitem__  # fichiers calculés maintenant, écrits une fois le dossier de sortie vidé
    for id, v in relier.annexe(rec, 'recours').items():
        if id in F: F[id]['rec'] = v
    relier.influence(F, R, rec, poser); poser('mises-au-point.json', relier.annexe(rec, 'mises_au_point', 'mises') or [])
    relier.votes_senat(F, alias, rec, poser); relier.cadeaux(F, annuaire(F), R, alias, rec, trouver, poser); relier.medias(F, rec, poser)
    dico = lisible.apprendre([x for f in F.values() for x in (f['n'], f.get('s'))] + [x for L in rec['lobbying']['annexes']['activites'].values() for a in L for x in a if isinstance(x, str)] + [x for l in (rec.get('reserve') or {'annexes': {'cache': {}}})['annexes']['cache'].values() for y in l for x in y[3:5]])
    relier_elus.interets(F, R, rec, dico, poser); relier_elus.locaux(F, rec, dico, poser); relier_elus.reserve(F, annuaire(F), trouver, alias, rec, dico, poser); relier_elus.presences(F, alias, rec)
    nommer = lambda n: lisible.lisible(n, dico)
    relier_textes.constitution(F, annuaire(F), rec, V, lois, poser); relier_programmes.libertes(F, V, {c[0]: [c[1], c[3], c[4]] for c in (attente.get('constitution.json') or {}).get('lois', [])}, poser); relier_textes.presse(F, rec, nommer, poser); relier_textes.associations(F, rec, nommer, poser); relier_textes.conseil(F, rec, nommer, poser); relier_textes.exception(rec, poser); relier_textes.amendements(F, alias, rec, nommer, poser)
    refs = relier_referendums.referendums(F, alias, rec, poser)
    relier_registres.elections(F, rec, poser); relier_registres.initiatives(F, alias, rec, poser, part); relier_registres.deports(F, alias, rec, poser); relier_registres.ademe(F, rec, nommer, poser); relier_registres.bruxelles(F, rec, poser, nommer); relier_registres.petitions(rec, poser)
    relier_public.entreprises(F, R, rec, poser); relier_public.rappels(F, rec, poser, part); relier_public.laboratoires(F, rec, nommer, poser); relier_public.refus(F, rec, poser, part); relier_public.enquetes(F, alias, rec, poser); passees = relier_public.presidentielles(F, alias, rec, poser); relier_public.municipales(rec, attente.get)
    relier_argent.argent_ue(F, rec, nommer, poser); relier_argent.climat(F, rec, nommer, poser); relier_argent.operateurs(F, rec, nommer, poser); relier_argent.rapports_et_communes(F, rec, attente, poser); relier_argent.accords(F, V, lois(V), poser); relier_partis.partis(F, R, V, poser); relier_france.france(rec, poser); relier_communes.voisins(rec, poser); relier_lobbying.sujets(F, rec, poser)
    R = consolider([r for r in R if r[0] in F and r[2] in F])
    for x in json.loads((RACINE / 'redaction' / 'fuites.json').read_text(encoding='utf-8'))['lignes']:
        for i, role in x['acteurs']:
            if i in F: F[i].setdefault('fui', []).append([x['id'], x['titre'], role, x['date'], x['media']])
            else: print('fuite sans fiche :', i)
    relier.art49(F, R, rec, poser); resumer(F, R); voir_aussi(F); relier_elus.questions(F, alias, rec, poser); relier_communes.plus(F, rec, attente, poser)
    relier_vie.vie(rec, poser); relier_vie.ministres(F, rec, AUJ, poser); relier_vie.application(rec, poser); relier_vie.niches(rec, poser); relier_vie.europe_juge(rec, poser); relier_vie.portrait(F, AUJ, poser)
    relier_proche.proche(rec, attente, poser); relier_proche.sante(rec, attente, poser); relier_proche.divers(rec, poser); nominations.publier(relier.annexe(rec, 'nominations') or nominations.relire(), poser)
    relier_autour.autour(rec, poser); relier_autour.pages(rec, poser)
    avant = {id: f['n'] for id, f in F.items()}
    print('noms rendus lisibles :', lisible.appliquer(F, dico))
    for id, f in F.items():  # particules : « D'Ornano », « De Chambrun » (fichier historique et Parlement européen)
        if f['t'] == 'personne': f['n'] = re.sub(r"(?<= )D(?=['’][A-ZÉ])", 'd', f['n']); f['n'] = re.sub(r'(?<= )De(?= [A-ZÉ])', 'de', f['n']) if id.startswith('min-') else f['n']
    for chemin in attente: attente[chemin] = memes_noms(attente[chemin], avant, F)  # les pages déjà préparées reprennent le nom lisible de la fiche
    poids = Counter()
    for r in R: poids[r[0]] += 1; poids[r[2]] += 1
    for id, f in F.items():
        f.pop('nom', None)
        if f['t'] == 'organisation' and not f.get('s'):
            f['s'] = 'Citée dans le répertoire des représentants d’intérêts'

    if SORTIE.exists(): shutil.rmtree(SORTIE)
    for chemin, objet in attente.items(): ecrire(SORTIE / chemin, objet)
    rel = defaultdict(list)
    for de, t, vers, deb, fin, det, url in R:
        rel[de].append([t, 0, vers, F[vers]['n'], TYPES.index(F[vers]['t']), deb, fin, det, url])
        rel[vers].append([t, 1, de, F[de]['n'], TYPES.index(F[de]['t']), deb, fin, det, url])
    _, feuilles = voisinage(F, rel, poids)
    for id, f in F.items():  # peu de relations : on joint aussi celles des voisins, pour montrer la chaîne entière
        if f['t'] in ('proprietaire', 'media', 'dossier') and len(rel[id]) < 13: f['v2'] = {r[2]: L for r in rel[id] if (L := [x for x in feuilles(r[2], 7) if x[0] != id])}
    groupes_des_partis(F, V); relier_programmes.programmes(F, V, lambda c, x: ecrire(SORTIE / c, x)); votes_europe(F, alias, rec)
    parts, gros = defaultdict(dict), 0
    for id, f in F.items():
        L = sorted(rel[id], key=lambda r: (r[0], r[5] or '', r[3]), reverse=True)
        if len(L) > 400:
            gros += 1; ecrire(SORTIE / 'fiches' / 'grandes' / f'{slug(id)}.json', L); parts[part(id)][id] = {**f, 'gros': slug(id), 'nr': len(L)}
        else: parts[part(id)][id] = {**f, 'r': L}
    for p, x in parts.items(): ecrire(SORTIE / 'fiches' / f'{p}.json', dict(sorted(x.items())))
    act, dico = rec['lobbying']['annexes']['activites'], rec['lobbying']['annexes']['dico']
    pa = defaultdict(dict)
    for id, L in act.items(): pa[part(id)][id] = L
    for p, x in pa.items(): ecrire(SORTIE / 'activites' / f'{p}.json', dict(sorted(x.items())))
    ecrire(SORTIE / 'activites' / 'dico.json', dico)

    fac = sorted({f['fac'] for f in F.values() if f.get('fac')})
    index = sorted(([id, TYPES.index(f['t']), f['n'], f.get('s', ''), '|'.join(f.get('al', [])), poids[id], f.get('actif', 0) if f['t'] == 'personne' else 0 if f.get('cesse') or f.get('fin') else 1,
                     fac.index(f['fac']) if f.get('fac') else -1] for id, f in F.items()), key=lambda x: (-x[5], x[0]))
    # deux index : les acteurs d'abord, les organisations seulement citées ensuite
    index.sort(key=lambda x: x[1] == 2)
    n = sum(x[1] != 2 for x in index)
    ecrire(SORTIE / 'index.json', {'types': TYPES, 'facettes': fac, 'lignes': index[:n]})
    ecrire(SORTIE / 'index-organisations.json', {'lignes': [[x[0], x[2], '' if x[3].startswith('Citée dans le répertoire') else x[3], x[4], x[5]] for x in index[n:]]})
    rang = {x[0]: i for i, x in enumerate(index)}
    genres = ['client', 'membre', 'sanction', 'dossier', 'parrainage', 'gouvernement', 'rattachement', 'organisme', 'enquete', 'etudes', 'groupe', 'propriete', 'commande', 'realise', 'convention', 'influence', 'voyage', 'detient']
    ecrire(SORTIE / 'graphe.json', {'genres': genres, 'aretes': [v for r in R if r[1] in genres for v in (rang[r[0]], rang[r[2]], genres.index(r[1]))]})
    ecrire(SORTIE / 'dossiers.json', D)
    ecrire(SORTIE / 'autorites.json', {'cnil': (rec.get('cnil') or {'annexes': {}})['annexes'].get('cnil'), 'decisions': sorted(([id, f['n'], f.get('genre') or 'adlc', f.get('date'), f.get('total') or 0, f.get('recours', 0), [[r[2], r[3]] for r in rel[id] if r[0] in ('sanction', 'convention')], f['liens'], *([f['fait']] if f.get('fait') else [])] for id, f in F.items() if f['t'] == 'decision'), key=lambda x: (x[3] or '', x[0]), reverse=True)})
    ecrire(SORTIE / 'sondages.json', tab_sondages)
    possedes = relier_registres.medias_possedes(F, R); ecrire(SORTIE / 'proprietaires.json', [[id, f['n'], f['s'], f.get('milliardaire', 0), possedes[id]] for id, f in sorted(F.items(), key=lambda x: x[1]['n']) if f['t'] == 'proprietaire'])
    ecrire(SORTIE / 'capital.json', {id: P for id in sorted(rel) if (P := [[r[2], r[3], r[7]] for r in sorted(rel[id], key=lambda r: (r[5] or '', r[3]), reverse=True) if r[0] == 'propriete' and r[1]])})  # propriétaires directs, pour ne pas charger toute la chaîne
    if rec.get('partis'): ecrire(SORTIE / 'comptes-libelles.json', rec['partis']['annexes']['libelles'])
    pv = defaultdict(dict)
    for id, x in par_elu.items(): pv[part(id)][id] = x
    for p, x in pv.items(): ecrire(SORTIE / 'votes' / f'{p}.json', dict(sorted(x.items())))
    for leg, x in V.items():
        ecrire(SORTIE / 'votes' / f'scrutins-{leg}.json', x['scrutins'])
        if not x.get('groupes'): continue
        # vue par scrutin : les rubans par élu sont retournés, cent scrutins par fichier
        E, G = sorted(i for i in x['votes'] if i in F), sorted({g[0] for s in x['groupes'] for g in s})
        ecrire(SORTIE / 'votes' / f'elus-{leg}.json', {'elus': [[i, F[i]['n'], [[a, G.index(g)] for a, g in x['appart'].get(i, [])]] for i in E], 'groupes': [[g, F[g]['n'] if g in F else 'Groupe non reconnu'] for g in G]})
        rang_g, blocs = {g: k for k, g in enumerate(G)}, defaultdict(dict)
        for k, s in enumerate(x['scrutins']):
            blocs[s[0] // 100][s[0]] = [k, s, ''.join(x['votes'][i][k] for i in E), [[rang_g[g[0]], *g[1:]] for g in x['groupes'][k]]]
        for b, c in blocs.items(): ecrire(SORTIE / 'votes' / 'detail' / f'{leg}-{b}.json', c)
    LL, rangs, PG = lois(V), {k: {s[0]: i for i, s in enumerate(x['scrutins'])} for k, x in V.items()}, defaultdict(list)
    Q = relier.calendrier(V, rec); marque = lambda leg, k: Q[leg][k] if leg in Q else 0
    for l in LL: l[4] = [[*v, k := rangs[str(l[0])][v[0]], marque(str(l[0]), k)] for v in l[4]]  # rang du scrutin : lit le vote d'un élu sans charger tous les scrutins
    ecrire(SORTIE / 'votes' / 'lois.json', LL)
    for i, l in enumerate(LL):  # position de chaque groupe au dernier vote sur l'ensemble du texte
        if l[4] and (x := V.get(str(l[0]))) and x.get('groupes'):
            for g in x['groupes'][rangs[str(l[0])][l[4][-1][0]]]: PG[g[0]].append([i, *g[1:5]])
    ecrire(SORTIE / 'votes' / 'groupes.json', {'groupes': PG, 'noms': {g: F[g]['n'] for g in PG if g in F}})

    stats = {'fiches': Counter(f['t'] for f in F.values()), 'relations': Counter(r[1] for r in R), 'activites': sum(map(len, act.values())),
             'activites_annee': Counter(a[0] for L in act.values() for a in L), 'domaines': Counter(dico['domaines'][d] for L in act.values() for a in L for d in a[2]).most_common(40),
             'publics': Counter(re.split(' - ', dico['publics'][d])[0] for L in act.values() for a in L for d in a[3]).most_common(12),
             'depenses': [[id, f['n'], f['exercices'][k][2], f['exercices'][k][3], f['exercices'][k][0][:4], f['nact']] for id, f in F.items() if f.get('exercices') for k in [next((i for i, e in enumerate(f['exercices']) if e[2] and e[5]), None)] if k is not None],
             'scrutins': sum(len(x['scrutins']) for x in V.values()), 'sanctions_annee': {}, 'elus': Counter(f['fac'] for f in F.values() if f.get('fac') and f.get('actif')), 'actifs': sum(1 for f in F.values() if f.get('actif')), 'fusions': len(alias), 'parrainages': totaux}
    stats['depenses'] = sorted(stats['depenses'], key=lambda x: (-x[3], -x[5], x[1]))[:100]
    for f in F.values():
        if f['t'] == 'decision' and f.get('date') and not f.get('genre'):
            a = stats['sanctions_annee'].setdefault(f['date'][:4], [0, 0]); a[0] += 1; a[1] += f['total']
    stats['lois_annee'] = {}  # votes publics sur un texte entier : [votes, adoptés, moins de 100 votants, séance de nuit (connue depuis juin 2022)]
    for v in (v for l in LL for v in l[4]):
        a = stats['lois_annee'].setdefault(v[1][:4], [0, 0, 0, 0]); a[0] += 1; a[1] += v[2]; a[2] += sum(v[3:6]) < 100; a[3] += v[7] & 1
    sources = sum(len(d['dossier']['sources']) for d in F.values() if d['t'] == 'dossier')
    force = json.loads((RACINE / 'redaction' / 'usage-force.json').read_text(encoding='utf-8'))
    for k in ('remunerations', 'syndicats', 'aides-entreprises'): ecrire(SORTIE / f'{k}.json', json.loads((RACINE / 'redaction' / f'{k}.json').read_text(encoding='utf-8')))
    ecrire(SORTIE / 'usage-force.json', force); ecrire(SORTIE / 'fuites.json', json.loads((RACINE / 'redaction' / 'fuites.json').read_text(encoding='utf-8')))
    if P27: ecrire(SORTIE / 'presidentielle.json', P27)
    ecrire(SORTIE / 'verifications.json', {'lignes': verifs, 'types': {v[0]: F[v[0]]['t'] for v in verifs if v[0]}, 'noms': {v[0]: F[v[0]]['n'] for v in verifs if v[0]}})
    ecrire(SORTIE / 'accueil.json', accueil(F, rel, poids, tab_sondages, V, stats, P27, force, verifs))
    eventail(F, rel, poids, tab_sondages, V, P27, force, verifs); carte_elus(F, rec); relier_vie.nouveau(F, rec, V, tab_sondages, dates(F, rel, V, P27, force, refs, passees), AUJ, lambda c, x: ecrire(SORTIE / c, x)); indicateurs(F, rel)
    ecrire(SORTIE / 'etat.json', {'construit': maintenant(), 'sources': list(etat.values()), 'stats': stats, 'sources_dossiers': sources, 'verifies': None})
    taille = sum(p.stat().st_size for p in SORTIE.rglob('*') if p.is_file())
    print(json.dumps({'fiches': stats['fiches'], 'relations': stats['relations'], 'total_relations': len(R), 'activites': stats['activites'], 'fusions': len(alias), 'grandes': gros, 'Mo': round(taille / 1e6, 1)}, ensure_ascii=False))


if __name__ == '__main__':
    REPRISE['complet'] = '--complet' in sys.argv; principal()
