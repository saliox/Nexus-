"""Chiffre d'affaires et résultat net des entreprises déjà présentes dans Nexus, par numéro SIREN. Comptes déposés au greffe, repris par le ministère de l'Économie."""
import gzip, json, re, urllib.parse
from datetime import date
from statistics import median

from commun import Recolte, frais, telecharger

B = 'https://data.economie.gouv.fr/api/explore/v2.1/catalog/datasets/ratios_inpi_bce'
SOURCE = {'titre': 'Ratios financiers tirés des comptes déposés (INPI)', 'editeur': 'Ministère de l’Économie', 'licence': 'Licence Ouverte 2.0', 'url': 'https://data.economie.gouv.fr/explore/dataset/ratios_inpi_bce/', 'frequence': 'plusieurs fois par an'}
VERSION, JOURS, LOT, DEPUIS, MINI = 1, 20, 150, 2016, 4000
RANG = {'K': 0, 'C': 1, 'S': 2}  # comptes du groupe, comptes complets, comptes simplifiés


def decoder(b): return json.loads(gzip.decompress(b) if b[:2] == b'\x1f\x8b' else b)


def ranger(L):
    """{siren: [[année, chiffre d'affaires, résultat, type]]}. Un zéro veut dire « non renseigné » dans cette source. Une année mille fois plus grande ou plus petite que les autres est une erreur d'unité : elle est retirée."""
    A, ecarts = {}, 0
    for x in L:
        an, t = int((x['date_cloture_exercice'] or '0')[:4]), x['type_bilan']
        if x.get('confidentiality') not in (None, 'Public') or t not in RANG or not DEPUIS <= an <= date.today().year: continue
        ca, rn = x['chiffre_d_affaires'] or None, x['resultat_net'] or None
        if ca is not None and ca < 0: ca = None
        if ca is None and rn is None: continue
        A.setdefault(x['siren'], {}).setdefault(t, {}).setdefault(an, [ca, rn])
    out = {}
    for s, T in A.items():
        t = min(T, key=lambda k: (not any(v[0] for v in T[k].values()), RANG[k])); C = [v[0] for v in T[t].values() if v[0]]; m = median(C) if len(C) > 2 else None
        lignes = [[an, round(ca) if ca else None, round(rn) if rn else None, t] for an, (ca, rn) in sorted(T[t].items(), reverse=True)]
        garde = [l for l in lignes if not (m and l[1] and not m / 300 < l[1] < m * 300)]; ecarts += len(lignes) - len(garde)
        if garde: out[s] = garde[:8]
    return out, ecarts


def collecter(cache, recoltes):
    r = Recolte(); S = sorted({i[6:] for x in recoltes.values() for i in (x or {}).get('fiches', {}) if re.fullmatch(r'siren-\d{9}', i)})
    if not frais(cache, VERSION, JOURS) or len(set(S) - set(cache['lus'])) > 400:
        L = []
        for k in range(0, len(S), LOT):
            q = {'select': 'siren,date_cloture_exercice,chiffre_d_affaires,resultat_net,type_bilan,confidentiality', 'where': f'siren in ({",".join(chr(34) + s + chr(34) for s in S[k:k + LOT])})'}
            L += decoder(telecharger(f'{B}/exports/json?' + urllib.parse.urlencode(q), delai=90))
        A, ecarts = ranger(L)
        if len(A) < MINI: raise ValueError(f'{len(A)} entreprises avec des comptes')
        cache = {'version': VERSION, 'le': date.today().isoformat(), 'lus': S, 'A': A, 'ecarts': ecarts}
    r.annexes['cache'] = cache; r.notes.append(f"{len(cache['A'])} entreprises avec des comptes publiés, sur {len(cache['lus'])} cherchées ; {cache['ecarts']} années écartées, erreur d'unité probable")
    return r
