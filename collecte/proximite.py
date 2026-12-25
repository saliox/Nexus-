"""Police municipale (effectifs par commune) et guichets France services. Ni téléphone ni courriel : seulement le lieu."""
import csv, io, json, re
from collections import Counter, defaultdict
from datetime import date

from commun import Recolte, frais, norm, propre, telecharger
from tableur import Classeur, lignes_ods

D = 'https://www.data.gouv.fr/api/1/datasets/'
SOURCE = {'titre': 'Police municipale par commune et guichets France services', 'editeur': 'Ministère de l’Intérieur et Agence nationale de la cohésion des territoires', 'licence': 'Licence Ouverte 2.0', 'url': 'https://www.data.gouv.fr/datasets/5369986ba3a729239d204f55/', 'frequence': 'annuelle et quotidienne'}
VERSION, JOURS = 1, 7


def police(L):
    """{(département, nom normalisé): [policiers municipaux, agents de surveillance de la voie publique, gardes champêtres]} et total national publié."""
    out, tot, k, n = {}, None, None, None
    for l in L:
        l = [propre(str(x)) for x in l]
        if k is None:  # les colonnes sont repérées par leur titre : la mise en page change d'une année à l'autre
            i = next((i for i, x in enumerate(l) if x.lower().startswith('nombre d’agents de police') or x.lower().startswith("nombre d'agents de police")), None)
            if i: k, n = i, next(i for i, x in enumerate(l) if x.lower().startswith('nom des communes'))
            continue
        try: v = [int(float((x or '0').replace(' ', '').replace(',', '.'))) for x in l[k:k + 3]]
        except ValueError: continue
        if l[0] == 'TOTAL NATIONAL': tot = v
        elif re.fullmatch(r'\d{1,3}|2[AB]', l[0]) and l[n]: out[l[0].zfill(2), norm(re.sub(r'\(.*', '', l[n]))] = v
    return out, tot


def guichets(t):
    G = defaultdict(list)
    for l in csv.DictReader(io.StringIO(t), delimiter=';'):
        G[l['insee_com'].zfill(5)].append([propre(l['lib_fs']), propre(l['adresse'])[:90], 1 if 'tin' in (l['format_fs'] or '').lower() else 0])
    return G


def collecter(cache=None):
    r = Recolte()
    if not frais(cache, VERSION, JOURS):
        P = [(m[0], x['url']) for x in json.loads(telecharger(D + '5369986ba3a729239d204f55/'))['resources'] if x['format'] == 'ods' and (m := re.findall(r'20\d\d', x['title']))]; an, u = max(P); N, tot = police(lignes_ods(telecharger(u, delai=120)))
        F = next(x['url'] for x in json.loads(telecharger(D + '62503e25bc0f6370f4a651ce/'))['resources'] if x['format'] == 'csv' and 'structures' in x['title'].lower()); G = guichets(telecharger(F).decode('utf-8-sig'))
        if len(N) < 3500 or len(G) < 2000: raise ValueError(f'{len(N)} polices municipales, {len(G)} communes avec un guichet')
        cache = {'version': VERSION, 'le': date.today().isoformat(), 'an': an, 'total': tot, 'P': {f'{d}|{n}': v for (d, n), v in N.items()}, 'G': G}
    r.annexes['cache'] = cache; r.notes.append(f"Police municipale {cache['an']} : {len(cache['P'])} services, total publié {cache['total']} ; {sum(map(len, cache['G'].values()))} guichets France services"); return r
