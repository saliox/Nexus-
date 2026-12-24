"""Législatives de 2022 et 2024, sénatoriales de 2026 : résultats officiels par circonscription. Les scrutins passés ne changent plus : lus une fois, puis gardés."""
import csv, io, json, re

from commun import Recolte, propre, telecharger, texte, titre_nom

SOURCE = {'titre': 'Résultats définitifs des élections législatives et sénatoriales', 'editeur': 'Ministère de l’Intérieur', 'licence': 'Licence Ouverte', 'url': 'https://www.data.gouv.fr/organizations/ministere-de-linterieur', 'frequence': 'à chaque scrutin'}
VERSION = 1
JEUX = {('2024', 1): ('6682d0c255dcda5df20b1d90', r'circonscriptions-legislatives\.csv$'), ('2024', 2): ('668b4092826ddcf70e9e62cd', r'circonscription\.csv$'),
        ('2022', 1): ('62a8c3f92b3b572a67d307f4', r'cirlg-t1-france-entiere\.txt$'), ('2022', 2): ('62b1e903ee80a47a20129bf2', r'cirlg-t2-france-entiere\.txt$')}
SENAT = '6ab9abea8ebfc5bc472f3924'


def table(b): return [l for l in csv.reader(io.StringIO(texte(b)), delimiter=';') if any(l)]
def entier(s): return int(re.sub(r'\D', '', s or '') or 0)


def lire(b):
    """{département|numéro: [inscrits, votants, exprimés, [[nuance, nom, prénom, voix], …] par nombre de voix]}. Colonnes répétées, nommées une seule fois en 2022."""
    L = table(b); t, R = [propre(c) for c in L[0]], {}
    i = lambda *noms: next(k for k, c in enumerate(t) if c in noms); dep, circ, ins, vot, exp = i('Libellé département', 'Libellé du département'), i('Code circonscription législative', 'Code de la circonscription'), i('Inscrits'), i('Votants'), i('Exprimés')
    deb = i('Numéro de panneau 1', 'N°Panneau'); bloc = [re.sub(r' 1$', '', c) for c in t[deb:]]; pas = bloc.index('Numéro de panneau 2') if 'Numéro de panneau 2' in bloc else len(bloc)
    k = lambda *noms: next(j for j, c in enumerate(bloc[:pas]) if c in noms); nu, no, pr, vo = k('Nuance candidat', 'Nuance'), k('Nom candidat', 'Nom'), k('Prénom candidat', 'Prénom'), k('Voix')
    for l in L[1:]:
        C = [[l[j + nu], titre_nom(propre(l[j + no])), propre(l[j + pr]), entier(l[j + vo])] for j in range(deb, len(l) - vo, pas) if l[j + no].strip()]
        if C: R[f"{propre(l[dep])}|{entier(l[circ][-2:])}"] = [entier(l[ins]), entier(l[vot]), entier(l[exp]), sorted(C, key=lambda c: -c[3])]
    return R


def adresse(id, motif):
    return next(r['url'] for r in json.loads(texte(telecharger(f'https://www.data.gouv.fr/api/1/datasets/{id}/')))['resources'] if re.search(motif, r['url']))


def senatoriales():
    """Scrutin majoritaire seulement : à la proportionnelle, les voix vont à une liste, pas à une personne."""
    R = {}
    for tour, motif in ((1, r'-t1-'), (2, r'-t2-')):
        L = table(telecharger(adresse(SENAT, motif))); t = [propre(c) for c in L[0]]; n = max(int(m[1]) for c in t if (m := re.fullmatch(r'Nom candidat (\d+)', c)))
        P = [[t.index(f'{c} {j}') for c in ('Nuance candidat', 'Nom candidat', 'Prénom candidat', 'Voix', 'Elu')] for j in range(1, n + 1)]; listes = [t.index(f'Libellé de liste {j}') for j in range(1, n + 1)] if tour == 1 else []
        for l in L[1:]:
            l += [''] * (len(t) - len(l))
            if any(l[k].strip() for k in listes): continue
            C = [[l[a], titre_nom(propre(l[b])), propre(l[c]), entier(l[d]), bool(l[e].strip())] for a, b, c, d, e in P if l[b].strip()]
            if C: R.setdefault(propre(l[t.index('Libellé département')]), {})[tour] = [entier(l[t.index('Inscrits')]), entier(l[t.index('Votants')]), entier(l[t.index('Exprimés')]), sorted(C, key=lambda c: -c[3])]
    return R


def collecter(cache=None):
    r = Recolte()
    if not cache or cache.get('version') != VERSION:
        X = {}
        for (an, tour), (id, motif) in JEUX.items():
            X.setdefault(an, {})[str(tour)] = D = lire(telecharger(adresse(id, motif)))
            if len(D) < (570 if tour == 1 else 480): raise ValueError(f'{an}, tour {tour} : {len(D)} circonscriptions')
        S = senatoriales()
        if len(S) < 20: raise ValueError(f'Sénatoriales : {len(S)} départements')
        cache = {'version': VERSION, 'X': X, 'S': S}
    r.annexes['cache'] = cache
    r.notes.append(f"Législatives 2022 et 2024 : {', '.join(str(len(t)) for a in cache['X'].values() for t in a.values())} circonscriptions ; sénatoriales 2026 : {len(cache['S'])} départements au scrutin majoritaire")
    return r
