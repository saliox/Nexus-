"""Transparence Santé : ce que les laboratoires et fabricants déclarent verser. Seuls les totaux et les organisations sont lus : aucun nom de médecin, d'étudiant ou d'influenceur."""
import re, urllib.parse
from collections import defaultdict
from datetime import date

from commun import Recolte, frais, norm, propre, telecharger, titre_nom
from finances import decoder

B = 'https://www.transparence.sante.gouv.fr/api/explore/v2.1/catalog/datasets/declarations/records?'
SOURCE = {'titre': 'Base Transparence Santé', 'editeur': 'Ministère de la Santé', 'licence': 'CC BY-NC-SA 4.0', 'url': 'https://www.transparence.sante.gouv.fr/', 'frequence': 'deux fois par an'}
VERSION, JOURS, PLAFOND = 1, 10, 20000
CATS = {'PRE': 'Presse et médias', 'AUS': 'Associations de patients', 'FON': 'Fondations, sociétés savantes, organismes de conseil', 'APS': 'Associations de soignants', 'PMO': 'Organismes de formation', 'ETA': 'Hôpitaux et établissements de santé',
        'PRS': 'Soignants', 'ETU': 'Étudiants', 'INF': 'Influenceurs', 'LOG': 'Éditeurs de logiciels', 'ADU': 'Associations d’étudiants', 'SAN': 'Groupements sanitaires'}
LIENS = ('remuneration', 'avantage', 'convention')
ORGAS = ('PRE', 'AUS', 'FON', 'APS', 'PMO')
ENTRE = 'date>="2017-01-01" and date<="' + date.today().isoformat() + '"'


def lire(group, where='', ans=()):
    """L'interface rend 20 000 groupes au plus : au-delà, la même question est posée année par année."""
    q = {'select': 'count(*) as n,sum(montant) as m,max(montant) as x', 'group_by': group, 'where': ENTRE + (f' and {where}' if where else '') + (f' and year(date)={ans[0]}' if ans else ''), 'order_by': 'm desc', 'limit': PLAFOND}
    L = decoder(telecharger(B + urllib.parse.urlencode(q), delai=200))['results']
    if len(L) < PLAFOND: return L
    if ans: raise ValueError(f'Trop de groupes en {ans[0]} : {group}')
    return [x for a in range(2017, date.today().year + 1) for x in lire(group, where, (a,))]


def cumul(t, x):
    """[nombre, versé (rémunérations et avantages), conventions signées, plus grosse ligne]. Une convention annonce souvent une rémunération déclarée ensuite : les deux ne s'additionnent jamais."""
    t[0] += x['n']; k = 2 if x['lien_interet'] == 'convention' else 1; t[k] += x['m'] or 0; t[3] = max(t[3], x['x'] or 0)


def collecter(cache=None):
    r = Recolte(); vide = lambda: [0, 0.0, 0.0, 0.0]
    if not frais(cache, VERSION, JOURS):
        T, E, O, P = defaultdict(vide), {}, {}, defaultdict(lambda: defaultdict(vide))
        for x in lire('beneficiaire_categorie_code,lien_interet'): cumul(T[x['beneficiaire_categorie_code']], x)
        for lien in LIENS:
            for x in lire('numero_siren,raison_sociale,beneficiaire_categorie_code,lien_interet', f'lien_interet="{lien}"'):
                s = x['numero_siren'] if re.fullmatch(r'\d{9}', x['numero_siren'] or '') else None; k = s or 'n:' + norm(x['raison_sociale'])
                e = E.setdefault(k, {'n': titre_nom(x['raison_sociale'] or ''), 's': s, 'c': defaultdict(vide)}); cumul(e['c'][x['beneficiaire_categorie_code']], x)
        for c in ORGAS:
            for x in (y for lien in LIENS for y in lire('identite,beneficiaire_identifiant,lien_interet', f'beneficiaire_categorie_code="{c}" and prenom is null and lien_interet="{lien}"')):
                i = re.sub(r'\D', '', x['beneficiaire_identifiant'] or ''); s = i if len(i) == 9 and i != '000000000' else None; nom = propre(x['identite'])
                if not nom: continue
                o = O.setdefault((c, norm(nom)), {'n': titre_nom(nom), 's': defaultdict(int), 't': vide()}); cumul(o['t'], x)
                if s: o['s'][s] += x['n']
            for x in (y for lien in LIENS for y in lire('identite,numero_siren,raison_sociale,lien_interet', f'beneficiaire_categorie_code="{c}" and prenom is null and lien_interet="{lien}"')):
                if x['identite']: cumul(P[c, norm(x['identite'])][x['numero_siren'] or 'n:' + norm(x['raison_sociale'])], x)
        # deux écritures du même nom : réunies quand elles portent le même numéro SIREN
        G = {}
        for (c, n), o in O.items():
            s = max(o['s'], key=o['s'].get) if o['s'] else None; g = G.setdefault((c, s or n), {'n': o['n'], 's': s, 't': vide(), 'p': defaultdict(vide), 'm': 0})
            if o['t'][0] > g['m']: g['n'], g['m'] = o['n'], o['t'][0]
            for a, b in [(g['t'], o['t'])] + [(g['p'][k], v) for k, v in P[c, n].items()]:
                for j in range(3): a[j] += b[j]
                a[3] = max(a[3], b[3])
        rond = lambda t: [t[0], round(t[1]), round(t[2]), round(t[3])]
        B_ = [[c, g['n'], g['s'], *rond(g['t']), [[k, *rond(v)[:3]] for k, v in sorted(g['p'].items(), key=lambda y: -(y[1][1] + y[1][2]))[:8]]] for (c, _), g in G.items()]
        cache = {'version': VERSION, 'le': date.today().isoformat(), 'T': {k: rond(v) for k, v in T.items()}, 'B': B_, 'E': {k: [e['n'], e['s'], {c: rond(v) for c, v in e['c'].items()}] for k, e in E.items()}}
        if len(cache['E']) < 300 or len(B_) < 3000: raise ValueError(f"Volume anormal : {len(cache['E'])} entreprises, {len(B_)} organisations")
    r.annexes['cache'] = cache; r.notes.append(f"{sum(t[0] for t in cache['T'].values())} liens déclarés, {len(cache['E'])} entreprises, {len(cache['B'])} organisations bénéficiaires")
    return r
