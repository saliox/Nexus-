"""Accidents de la route avec blessé ou tué, commune par commune. Nombres seulement : ni lieu précis, ni âge, ni victime."""
import csv, io, json, re
from collections import defaultdict
from datetime import date

from commun import Recolte, frais, telecharger, texte

D = 'https://www.data.gouv.fr/api/1/datasets/53698f4ca3a729239d2036df/'
SOURCE = {'titre': 'Accidents corporels de la circulation', 'editeur': 'Observatoire national interministériel de la sécurité routière', 'licence': 'Licence Ouverte 2.0', 'url': 'https://www.data.gouv.fr/datasets/53698f4ca3a729239d2036df/', 'frequence': 'annuelle'}
VERSION, JOURS, DEPUIS = 1, 30, 2019  # avant 2019, le code des communes et la définition des blessés hospitalisés sont différents


def fichiers(R):
    F = defaultdict(dict)
    for x in R:
        t = x['title'].lower(); m = re.search(r'(carac|usagers?)\w*[-_](20\d\d)\.csv', t.replace('carcter', 'caracter'))
        if m and int(m[2]) >= DEPUIS: F[int(m[2])].setdefault('c' if m[1] == 'carac' else 'u', x['url'])
    return {a: f for a, f in sorted(F.items()) if len(f) == 2}


def table(t):
    e = t.split('\n', 1)[0]; return csv.DictReader(io.StringIO(t), delimiter=';' if ';' in e else ',')


def lire(car, usa):
    """({commune: [accidents, tués, blessés hospitalisés]}, [accidents, tués, hospitalisés, piétons tués, tués par mois])."""
    ou, C, mois = {}, defaultdict(lambda: [0, 0, 0]), [0] * 12; pietons = 0
    for l in table(car):
        n = l.get('Num_Acc') or l.get('Accident_Id'); c = l['com'].strip().zfill(5); ou[n] = (c, int(l['mois'])); C[c][0] += 1
    for l in table(usa):
        n = l.get('Num_Acc') or l.get('Accident_Id'); g = l['grav'].strip()
        if n not in ou or g not in '23': continue
        c, m = ou[n]
        if g == '2': C[c][1] += 1; mois[m - 1] += 1; pietons += l['catu'].strip() == '3'
        else: C[c][2] += 1
    return dict(C), [len(ou), sum(mois), sum(x[2] for x in C.values()), pietons, mois]


def collecter(cache=None):
    r = Recolte()
    if not frais(cache, VERSION, JOURS):
        F = fichiers(json.loads(telecharger(D))['resources']); vu = (cache or {}).get('fichiers') if (cache or {}).get('version') == VERSION else {}; C, T = defaultdict(dict), {}
        for a, f in F.items():
            if vu and vu.get(str(a)) == f: x, T[a] = {c: v[str(a)] for c, v in cache['C'].items() if str(a) in v}, cache['T'][str(a)]
            else: x, T[a] = lire(texte(telecharger(f['c'])), texte(telecharger(f['u'])))
            if not 1500 < T[a][1] < 6000: raise ValueError(f'{a} : {T[a][1]} tués')
            for c, v in x.items(): C[c][a] = v
        if len(F) < 5: raise ValueError(f'{len(F)} années seulement')
        cache = json.loads(json.dumps({'version': VERSION, 'le': date.today().isoformat(), 'fichiers': F, 'C': C, 'T': T}))
    r.annexes['cache'] = cache; r.notes.append(' ; '.join(f'{a} : {t[1]} tués, {t[2]} hospitalisés' for a, t in cache['T'].items())); return r
