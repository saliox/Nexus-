"""Trains à l'heure : trains régionaux, Intercités, TGV et Transilien, mois par mois. Chiffres publiés par la SNCF elle-même."""
import csv, io
from collections import defaultdict
from datetime import date
from urllib.parse import quote

from commun import Recolte, frais, telecharger

B = 'https://ressources.data.sncf.com/api/explore/v2.1/catalog/datasets/%s/exports/csv?delimiter=%%3B&select=%s'
SOURCE = {'titre': 'Régularité mensuelle des trains', 'editeur': 'SNCF Voyageurs', 'licence': 'Licence Ouverte 2.0', 'url': 'https://ressources.data.sncf.com/explore/?q=regularite', 'frequence': 'mensuelle'}
VERSION, JOURS = 1, 8


def table(jeu, champs): return list(csv.DictReader(io.StringIO(telecharger(B % (jeu, quote(champs)), delai=150).decode('utf-8-sig')), delimiter=';'))


def nb(x):
    try: return float(x)
    except (TypeError, ValueError): return 0.


def par_an(L, cle, prevus, annules, retards):
    """{clé: {année: [prévus, annulés, en retard]}} et mois couverts par année. Un train annulé n'est pas compté en retard."""
    S, M = defaultdict(lambda: defaultdict(lambda: [0, 0, 0])), defaultdict(set)
    for l in L:
        k, a = cle(l), l['date'][:4]
        if not k or not nb(l[prevus]): continue
        M[a].add(l['date'][:7])
        for x in (k, ''):
            s = S[x][a]; s[0] += int(nb(l[prevus])); s[1] += int(nb(l[annules])); s[2] += int(nb(l[retards]))
    return {k: dict(sorted(v.items())) for k, v in sorted(S.items())}, {a: len(m) for a, m in sorted(M.items())}


def titre(s): return ' '.join(m if m in ('TGV',) else m.capitalize() for m in s.replace('-', ' - ').lower().split()).replace(' - ', '-')


def collecter(cache=None):
    r = Recolte()
    if not frais(cache, VERSION, JOURS):
        C = 'date,nombre_de_trains_programmes,nombre_de_trains_annules,nombre_de_trains_en_retard_a_l_arrivee'; P = ('nombre_de_trains_programmes', 'nombre_de_trains_annules', 'nombre_de_trains_en_retard_a_l_arrivee')
        T = table('regularite-mensuelle-ter', C + ',region'); I = table('regularite-mensuelle-intercites', C + ',depart,arrivee'); G = table('regularite-mensuelle-tgv-aqst', 'date,gare_depart,gare_arrivee,nb_train_prevu,nb_annulation,nb_train_retard_sup_15,nb_train_retard_arrivee'); R = table('ponctualite-mensuelle-transilien', 'date,service,ligne,nom_de_la_ligne,taux_de_ponctualite')
        X = {'ter': par_an(T, lambda l: l['region'], *P), 'ic': par_an(I, lambda l: f"{titre(l['depart'])} → {titre(l['arrivee'])}", *P), 'tgv': par_an(G, lambda l: f"{titre(l['gare_depart'])} → {titre(l['gare_arrivee'])}", 'nb_train_prevu', 'nb_annulation', 'nb_train_retard_arrivee')}
        L = defaultdict(lambda: defaultdict(list))
        for l in R:
            if nb(l['taux_de_ponctualite']): L[l['nom_de_la_ligne'] or f"{l['service']} {l['ligne']}"][l['date'][:4]].append(nb(l['taux_de_ponctualite']))
        X['idf'] = {k: {a: [round(sum(v) / len(v), 1), len(v)] for a, v in sorted(x.items())} for k, x in sorted(L.items())}
        X['fin'] = {'ter': max(l['date'] for l in T)[:7], 'ic': max(l['date'] for l in I)[:7], 'tgv': max(l['date'] for l in G)[:7], 'idf': max(l['date'] for l in R)[:7]}
        n = max(X['ter'][0][''].items())[1][0]
        if len(X['ter'][0]) < 10 or n < 100000: raise ValueError(f"{len(X['ter'][0])} régions, {n} trains")
        cache = {'version': VERSION, 'le': date.today().isoformat(), **X}
    r.annexes['cache'] = cache; f = cache['fin']; r.notes.append(f"TER {len(cache['ter'][0]) - 1} régions jusqu’à {f['ter']}, TGV {len(cache['tgv'][0]) - 1} liaisons jusqu’à {f['tgv']}, {len(cache['idf'])} lignes d’Île-de-France"); return r
