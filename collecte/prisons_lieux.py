"""Prison par prison : places et personnes détenues, chaque mois. Tableur officiel du ministère de la Justice. Aucune personne."""
import re
from datetime import date

from commun import Recolte, frais, propre, telecharger, texte
from tableur import Classeur

B = 'https://www.justice.gouv.fr'
PAGE = B + '/documentation/etudes-et-statistiques/statistiques-mensuelles-population-detenue-ecrouee'
SOURCE = {'titre': 'Statistique des établissements et des personnes écrouées', 'editeur': 'Ministère de la Justice', 'licence': 'Licence Ouverte 2.0', 'url': PAGE, 'frequence': 'mensuelle'}
VERSION, JOURS = 1, 5
TYPES = {'CD': 'Centre de détention', 'CP': 'Centre pénitentiaire', 'MA': 'Maison d’arrêt', 'MC': 'Maison centrale', 'CSL': 'Centre de semi-liberté', 'EPM': 'Établissement pour mineurs', 'CPA': 'Centre pour peines aménagées', 'CNE': 'Centre national d’évaluation', 'EPSN': 'Hôpital-prison', 'MAF': 'Maison d’arrêt pour femmes', 'MAH': 'Maison d’arrêt pour hommes', 'SAS': 'Structure de préparation à la sortie'}


def nombre(v):
    try: return int(float(re.sub(r'[\s\u202f\xa0]', '', str(v)).replace(',', '.')))
    except ValueError: return None


def lieux(w):
    """{nom: {quartier: [places, détenus]}} réunies de tous les tableaux par direction, avec le contrôle du total publié dans chaque tableau."""
    E, tot = {}, [0, 0]
    for n in w.noms():
        L = [[propre(str(c)) for c in l] for l in w.lignes(n)]; i = next((i for i, l in enumerate(L) if l and l[0] == 'Etablissement' and len(l) > 4 and l[1].startswith('Quartier')), None)
        if i is None: continue
        p, d = next(k for k, c in enumerate(L[i]) if c.lower().startswith('capacité opérationnelle')), next(k for k, c in enumerate(L[i]) if c.lower().startswith('ecroués détenus'))
        zone = next((re.sub(r'^Champ\s*:\s*', '', l[0]) for l in L[:i] if l and l[0].startswith('Champ')), '')
        for l in L[i + 1:]:
            if len(l) <= d or not l[0] or nombre(l[d]) is None or nombre(l[p]) is None: continue
            if l[0].lower().startswith(('total', 'direction')) or l[1].lower().startswith('total'): continue
            e = E.setdefault(l[0], {'zone': zone, 'Q': {}}); q = e['Q'].setdefault(l[1], [0, 0]); q[0] += nombre(l[p]); q[1] += nombre(l[d]); tot[0] += nombre(l[p]); tot[1] += nombre(l[d])
    return E, tot


def national(w):
    """(places, détenus, date) du tableau « Total France entière » qui donne la densité, et suite mois par mois."""
    pl = suite = le = None
    for n in w.noms():
        L = [[propre(str(c)) for c in l] for l in w.lignes(n)]
        if not L or not L[0]: continue
        t = ' '.join(l[0] for l in L[:3] if l)
        if m := re.search(r'au 1er (\w+) (\d{4})', t): le = le or m[0][3:]
        if pl is None and L and any(l and l[0] == 'Niveau' and len(l) == 5 and l[4].startswith('Densité') for l in L): x = next(l for l in L if l and l[0] == 'Total France entière'); pl = [nombre(x[2]), nombre(x[3])]
        if suite is None and any(l and l[0] == 'Date' and 'Ecroués détenus' in l and 'PR' in l for l in L):
            h = next(l for l in L if l and l[0] == 'Date'); k = h.index('Ecroués détenus'); suite = [[l[0][:10], nombre(l[k])] for l in L if l and re.match(r'\d{4}-\d\d-\d\d', l[0]) and len(l) > k and nombre(l[k])]
    return pl, suite, le


def nommer(n):
    t, _, v = n.partition(' '); return [TYPES.get(t, t), v or n]


def collecter(cache=None):
    r = Recolte()
    if not frais(cache, VERSION, JOURS):
        U = set()
        for s in ('', '-0', *(f'-{i}' for i in range(9, 14))):  # l'adresse de la page change de numéro d'un mois sur l'autre
            try: U |= set(re.findall(r'href="([^"]*statistique_etablissements_personnes_ecrouees_\d{8}\.xlsx)"', texte(telecharger(PAGE + s, essais=1, delai=60))))
            except OSError: continue
        if not U: raise ValueError('Aucun tableur mensuel trouvé')
        jour = lambda u: '-'.join(re.search(r'_(\d\d)(\d\d)(\d{4})\.xlsx', u).groups()[::-1]); u = max(U, key=jour); u = u if u.startswith('http') else B + u
        w = Classeur(telecharger(u, delai=120)); E, tot = lieux(w); pl, suite, _ = national(w)
        if len(E) < 150 or not pl or abs(tot[1] - pl[1]) > pl[1] * .02: raise ValueError(f'{len(E)} établissements, {tot} additionnés, {pl} publiés')
        cache = {'version': VERSION, 'le': date.today().isoformat(), 'date': jour(u), 'fichier': u, 'places': pl[0], 'detenus': pl[1], 'suite': suite or [], 'L': [[*nommer(n), e['zone'], sum(q[0] for q in e['Q'].values()), sum(q[1] for q in e['Q'].values()), next((q for k, q in e['Q'].items() if k.startswith('MA')), None)] for n, e in sorted(E.items())]}
    r.annexes['cache'] = cache; r.notes.append(f"{len(cache['L'])} établissements au {cache['date']} : {cache['detenus']} personnes pour {cache['places']} places"); return r
