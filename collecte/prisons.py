"""Personnes détenues en France : nombre, nationalité, infractions et durée des peines, trimestre par trimestre. Tableur officiel du ministère de la Justice."""
import re
from datetime import date
from urllib.parse import unquote

from commun import Recolte, frais, propre, telecharger, texte
from tableur import Classeur

B = 'https://www.justice.gouv.fr'
PAGE = B + '/documentation/etudes-et-statistiques/statistiques-trimestrielles-milieu-ferme'
SOURCE = {'titre': 'Statistiques trimestrielles de milieu fermé', 'editeur': 'Ministère de la Justice', 'licence': 'Licence Ouverte 2.0', 'url': PAGE, 'frequence': 'trimestrielle'}
VERSION, JOURS = 1, 10
TABLEAUX = {'total': 'Tableau 1 ', 'nations': 'Tableau 4 ', 'peines': 'Tableau 7 ', 'infractions': 'Tableau 9 '}


def nombre(v):
    try: return int(float(str(v).replace(' ', '').replace('\u202f', '')))
    except ValueError: return None


def table(w, titre):
    """(colonnes, lignes datées) d'un tableau repéré par son titre, pas par le nom de sa feuille."""
    for n in w.noms():
        L = [[propre(str(c)) for c in l] for l in w.lignes(n)]
        if not L or not next((c for c in L[0] if c), '').startswith(titre): continue
        i = next(i for i, l in enumerate(L) if 'Date' in l); d = L[i].index('Date'); return L[i], [l for l in L[i + 1:] if len(l) > d and re.fullmatch(r'\d\d/\d\d/\d{4}', l[d])], d
    raise ValueError(f'{titre}: tableau introuvable')


def lire(octets):
    w, X = Classeur(octets), {}; iso = lambda x: '-'.join(reversed(x.split('/')))
    C, L, d = table(w, TABLEAUX['total']); s = C.index('Sous-Total'); p, c = C.index('Prévenus'), C.index('Condamnés')
    X['total'] = sorted([iso(l[d]), nombre(l[s]), nombre(l[p]), nombre(l[c])] for l in L if nombre(l[s]))
    for k in ('nations', 'peines', 'infractions'):
        C, L, d = table(w, TABLEAUX[k]); der = max(iso(l[d]) for l in L); J, N = [l for l in L if iso(l[d]) == der], [c for c in C[d + 1:] if c and c != 'Total']
        if k == 'nations': J = [l for l in J if 'non d' not in l[0].lower()]
        else: J = [l for l in J if l[0].lower() == 'condamnés détenus']
        X[k] = [der, [[n, sum(nombre(l[C.index(n, d + 1)]) or 0 for l in J)] for n in N]]
    return X


def collecter(cache=None):
    r = Recolte()
    if not frais(cache, VERSION, JOURS):
        U = re.findall(r'href="([^"]*STMF_[^"]+\.xlsx)"', texte(telecharger(PAGE, delai=90)))
        if not U: raise ValueError('Tableur introuvable')
        u = max(U, key=lambda x: [int(n) for n in re.search(r'STMF_(\d{4})_(\d+)', unquote(x)).groups()]); X = lire(telecharger(u if u.startswith('http') else B + u))
        a, b = X['total'][-1][1], sum(n for _, n in X['nations'][1])
        if not 40000 < a < 200000 or abs(a - b) > a * .02: raise ValueError(f'Totaux incohérents : {a} détenus, {b} par nationalité')
        cache = {'version': VERSION, 'le': date.today().isoformat(), 'fichier': u if u.startswith('http') else B + u, **X}
    r.annexes['cache'] = cache; r.notes.append(f"{cache['total'][-1][1]} personnes détenues au {cache['total'][-1][0]}, {len(cache['total'])} trimestres"); return r
