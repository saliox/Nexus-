"""Référendums nationaux, consultations d'un territoire et demandes de référendum d'initiative partagée.
Les voix viennent des proclamations du Conseil constitutionnel (fonds CONSTIT). L'objet et les suites sont relus à la main dans redaction/referendums.json, avec une source par phrase.
Un référendum proclamé qui n'est pas encore rédigé apparaît quand même, avec ses chiffres."""
import json
from pathlib import Path

from relier import annexe

R = Path(__file__).resolve().parents[1] / 'redaction'
pct = lambda a, b: round(a / b * 100, 5)  # arrondi à l'affichage seulement : 51,0449 arrondi deux fois donnait 51,1


def referendums(F, alias, rec, ecrire):
    D = json.loads((R / 'referendums.json').read_text(encoding='utf-8')); G = json.loads((R / 'referendums-departements.json').read_text(encoding='utf-8'))
    Z = annexe(rec, 'constit', 'referendums') or []; V = {z[1]: z for z in Z if z[0] == 'REF'}; N = []
    lien = lambda p: [alias.get(p[0], p[0]) if alias.get(p[0], p[0]) in F else None, p[1]]
    ecrits = {n['date']: n for n in D['nationaux']}
    for d in sorted(ecrits.keys() | V.keys(), reverse=True):
        n, v = ecrits.get(d), V.get(d)
        if not v and not n['pct']: print('proclamation absente :', d); continue
        ins, vot, exp, oui, non = v[3] if v else [None] * 5
        x = {'date': d, 'oui': pct(oui, exp) if v else n['pct'][1], 'abst': pct(ins - vot, ins) if v else n['pct'][0], 'voix': v and v[3], 'url': v and v[2]}
        if n: x.update({k: n[k] for k in ('nom', 'quoi', 'suite')}, president=lien(n['president']), pm=lien(n['pm']))
        N.append(x)
        for p in (x.get('president'), x.get('pm')):
            if p and p[0]: F[p[0]].setdefault('ref', []).append([d, n['nom'], x['oui']])
    rip = [z[1:] for z in Z if z[0] == 'RIP']
    ecrire('referendums.json', {'lu_le': D['lu_le'], 'sources': D['sources'], 'nationaux': N, 'avant': D['avant'], 'territoires': D['territoires'], 'rip': sorted((z for z in rip if z[4]), reverse=True), 'soutiens': next(([z[0], z[1], z[5]] for z in rip if z[5]), None), 'departements': G})
    print(f'référendums : {len(N)} nationaux, {len(D["territoires"])} dans un territoire, {sum(1 for z in rip if z[4])} demandes d’initiative partagée')
    return N
