"""Rappels de produits (RappelConso) : une fiche officielle par rappel, regroupées par marque."""
import re, urllib.parse
from collections import Counter, defaultdict

from commun import Recolte, norm, propre, sans_contact, telecharger
from finances import decoder

B = 'https://data.economie.gouv.fr/api/explore/v2.1/catalog/datasets/rappelconso-v2-gtin-trie/exports/json?'
SOURCE = {'titre': 'RappelConso, rappels de produits', 'editeur': 'Ministère de l’Économie (DGCCRF)', 'licence': 'Licence Ouverte 2.0', 'url': 'https://rappel.conso.gouv.fr/', 'frequence': 'quotidienne'}
CHAMPS = 'numero_fiche,date_publication,marque_produit,categorie_produit,modeles_ou_references,motif_rappel,risques_encourus,distributeurs,lien_vers_la_fiche_rappel'
SANS = re.compile(r'^(sans( marque)?|neutre|aucune?|non( communique)?|inconnue?|na|nc|divers|voir .*|)$')
RISQUES = [('Listeria', r'listeri'), ('Salmonelle', r'salmonel'), ('E. coli', r'escherichia|stec'), ('Pesticides', r'pesticid|phytosanit|oxyde d.?ethylene'), ('Produit chimique ou substance interdite', r'chimi|interdite|toxin|histamine|additif'), ('Morceau de verre, métal ou plastique', r'inertes|corps etranger|verre|metal'),
           ('Allergène non indiqué', r'allerg'), ('Étouffement ou étranglement', r'touffement|trangl|respiratoire'), ('Choc électrique, brûlure ou incendie', r'electri|brulure|incendie'), ('Blessure', r'blessure|coupure|dommage|chute')]


def risque(s):
    n = norm(s); return next((k for k, m in RISQUES if re.search(m, n)), 'Autre')


def lire(L):
    V, M = {}, defaultdict(lambda: {'n': Counter(), 'L': []})
    for x in L:
        if not x['numero_fiche']: raise ValueError('Fiche sans numéro')
        V[x['numero_fiche']] = x
    ans, cats, risq = Counter(), Counter(), Counter()
    for f, x in V.items():
        d = x['date_publication'][:10]; r = risque(x['risques_encourus']); ans[d[:4]] += 1; cats[propre(x['categorie_produit']).capitalize()] += 1; risq[r] += 1
        m = re.sub(r'[®™]', '', propre(x['marque_produit'])); k = norm(m); k = '' if SANS.match(k) else k
        t = propre(re.sub('¤', ', ', x['modeles_ou_references'] or '')); lien = x['lien_vers_la_fiche_rappel'] or ''
        M[k]['n'][m] += 1; M[k]['L'].append([d, f, t[:110].capitalize(), r, propre(x['motif_rappel'])[:130].capitalize(), sans_contact(propre(x['distributeurs']))[:110], lien if lien.startswith('https://') else None])
    for c in M.values(): c['L'].sort(reverse=True)
    return {'n': len(V), 'ans': dict(sorted(ans.items())), 'cats': cats.most_common(), 'risques': risq.most_common(), 'M': {k: [c['n'].most_common(1)[0][0] if k else 'Sans marque', c['L']] for k, c in sorted(M.items())}}


def collecter():
    r = Recolte(); X = r.annexes['rappels'] = lire(decoder(telecharger(B + urllib.parse.urlencode({'select': CHAMPS}), delai=200)))
    if X['n'] < 10000: raise ValueError(f"{X['n']} rappels")
    r.notes.append(f"{X['n']} rappels, {len(X['M'])} marques"); return r
