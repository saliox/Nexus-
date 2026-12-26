"""Fonctions de direction dans des entreprises actives : élus en fonction, candidats et propriétaires de médias.
Rapprochement par nom, premier prénom ET mois de naissance. Sociétés civiles et entreprises individuelles exclues : elles relèvent du patrimoine privé."""
import calendar, json, re, time, urllib.parse
from datetime import date

from commun import Recolte, norm, propre, telecharger, texte

API = 'https://recherche-entreprises.api.gouv.fr/search?'
SOURCE = {'titre': 'Dirigeants inscrits au registre national des entreprises', 'editeur': 'Annuaire des entreprises, données INPI et Insee', 'licence': 'Licence Ouverte 2.0', 'url': 'https://annuaire-entreprises.data.gouv.fr/', 'frequence': 'chaque personne est relue tous les quinze jours'}
PAR_PASSAGE, RELECTURES, FRAICHEUR = 1300, 180, 10  # la première collecte dure trente minutes ; ensuite, les plus anciennes sont relues par petits lots
# Propriétaires de médias : la société repère donne le mois de naissance, jamais le nom seul.
REPERES = {'prop-pierre-edouard-sterin': ('STERIN', 'PIERRE-EDOUARD', 'OTIUM CAPITAL'), 'prop-bernard-arnault': ('ARNAULT', 'BERNARD', '775670417'), 'prop-vincent-bollore': ('BOLLORE', 'VINCENT', '056801046'), 'prop-rodolphe-saade': ('SAADE', 'RODOLPHE', '562024422'), 'prop-xavier-niel': ('NIEL', 'XAVIER', '520230590'),
           'prop-arnaud-lagardere': ('LAGARDERE', 'ARNAUD', 'LAGARDERE SA'), 'prop-matthieu-pigasse': ('PIGASSE', 'MATTHIEU', 'COMBAT HOLDING'), 'prop-patrick-drahi': ('DRAHI', 'PATRICK', 'ALTICE'),
           'prop-alain-weill': ('WEILL', 'ALAIN', 'L EXPRESS'), 'prop-daniel-kretinsky': ('KRETINSKY', 'DANIEL', 'CMI FRANCE'), 'prop-philippe-hersant': ('HERSANT', 'PHILIPPE', 'GROUPE HERSANT MEDIA'), 'prop-yves-de-chaisemartin': ('DE CHAISEMARTIN', 'YVES', 'MARIANNE'), 'prop-christian-latouche': ('LATOUCHE', 'CHRISTIAN', 'FIDUCIAL')}
EXCLUES = re.compile(r'^(1|65|92|93)')  # entreprises individuelles, sociétés civiles, associations


def appel(**q):
    for n in range(4):
        try: return json.loads(texte(telecharger(API + urllib.parse.urlencode(q), essais=1, delai=40)))
        except Exception:
            if n == 3: raise
            time.sleep(3 * (n + 1))


def meme(d, nom, prenom, mois=None):
    """Vrai si ce dirigeant porte ce nom, ce premier prénom et, s'il est donné, ce mois de naissance."""
    if d.get('type_dirigeant') != 'personne physique': return False
    noms = {norm(x) for x in re.split(r'[()]', d.get('nom') or '') if x.strip()}
    return norm(nom) in noms and norm(d.get('prenoms')).split(' ')[:len(norm(prenom).split(' '))] == norm(prenom).split(' ') and (mois is None or d.get('date_de_naissance') == mois)


def fonctions(resultats, nom, prenom, mois):
    out = []
    for x in resultats:
        if x.get('etat_administratif') != 'A' or EXCLUES.match(str(x.get('nature_juridique') or '')): continue
        Q = list(dict.fromkeys(propre(d.get('qualite')) for d in x.get('dirigeants') or [] if meme(d, nom, prenom, mois)))
        Q = [q for q in Q if q and 'suppléant' not in q.lower()]
        if Q: out.append([x['siren'], propre(x['nom_complet'])[:120], ', '.join('Fonction non précisée' if q == 'Autre' else q for q in Q)[:140]])
    return out


def chercher(nom, prenom, mois):
    a, m = map(int, mois.split('-')); L, page = [], 1
    while True:
        r = appel(nom_personne=nom, prenoms_personne=prenom, type_personne='dirigeant', date_naissance_personne_min=f'{mois}-01', date_naissance_personne_max=f'{mois}-{calendar.monthrange(a, m)[1]}', per_page=25, page=page)
        L += fonctions(r.get('results') or [], nom, prenom, mois)
        if page >= min(r.get('total_pages') or 1, 6): return L
        page += 1; time.sleep(.17)


def naissance_repere(nom, prenom, repere):
    for x in appel(q=repere, per_page=10).get('results') or []:
        for d in x.get('dirigeants') or []:
            if meme(d, nom, prenom) and d.get('date_de_naissance'): return d['date_de_naissance']


def personnes(recoltes):
    """Élus en fonction et candidats annoncés, avec leur mois de naissance."""
    noms = {norm(c[0]) for c in (recoltes.get('presidentielle') or {'annexes': {}})['annexes'].get('candidats', [])}
    for s in ('assemblee', 'senat', 'europe'):
        for id, f in (recoltes.get(s) or {'fiches': {}})['fiches'].items():
            if f.get('t') == 'personne' and f.get('naiss') and f.get('nom') and not f.get('deces') and (any(not m[3] for m in f.get('mandats', [])) or f.get('ue') or f.get('siege') or any(not m[5] for m in f.get('ministres', [])) or norm(f['n']) in noms):
                yield id, f['nom'][0], f['nom'][1], f['naiss'][:7]


def collecter(cache=None, recoltes=None):
    r, cache, auj = Recolte(), dict(cache or {}), date.today()
    faire = [(i, n, p, m) for i, n, p, m in personnes(recoltes or {})]
    for id, (n, p, repere) in REPERES.items():
        m = (cache.get(id) or [None, None, None])[2] or naissance_repere(n, p, repere)
        time.sleep(.17)
        if m: faire.append((id, n, p, m))
        else: print('repère non trouvé :', n, p)
    if len(faire) < 500: raise ValueError(f'Volume anormal : {len(faire)} personnes')
    actifs, lus, echecs = {x[0] for x in faire}, 0, 0
    relus = 0
    for id, n, p, m in sorted(faire, key=lambda x: cache[x[0]][0] if x[0] in cache else ''):
        if id in cache:
            if (auj - date.fromisoformat(cache[id][0])).days < FRAICHEUR or relus >= RELECTURES: continue
            relus += 1
        if lus >= PAR_PASSAGE: continue
        try: cache[id] = [auj.isoformat(), chercher(n, p, m), m]
        except Exception as e:
            echecs += 1
            if echecs > 40: raise
        lus += 1; time.sleep(.17)
    cache = {i: v for i, v in cache.items() if i in actifs}
    for id, (_, L, _) in cache.items():
        for siren, nom, q in L:
            r.fiche(f'siren-{siren}', 'organisation', nom, s='Société inscrite au registre national des entreprises', liens=[['Annuaire des entreprises', f'https://annuaire-entreprises.data.gouv.fr/entreprise/{siren}']])
            r.relation(id, 'dirige', f'siren-{siren}', None, None, q, f'https://annuaire-entreprises.data.gouv.fr/dirigeants/{siren}')
    r.annexes['cache'] = cache
    r.notes.append(f'{len(cache)} personnes recherchées par nom et mois de naissance, {sum(1 for v in cache.values() if v[1])} avec au moins une fonction de direction. Sociétés civiles, entreprises individuelles et associations exclues.')
    return r
