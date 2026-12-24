"""Assemblée nationale : votes nominatifs aux scrutins publics depuis 2012."""
import io, json, zipfile
from commun import Recolte, iso, liste, nul, propre, telecharger

B = 'https://data.assemblee-nationale.fr/static/openData/repository/'
LEGISLATURES = {'17': B + '17/loi/scrutins/Scrutins.json.zip', '16': B + '16/loi/scrutins/Scrutins.json.zip', '15': B + '15/loi/scrutins/Scrutins_XV.json.zip', '14': B + '14/loi/scrutins/Scrutins_XIV.json.zip'}
SOURCE = {'titre': 'Scrutins publics', 'editeur': 'Assemblée nationale', 'licence': 'Licence Ouverte', 'url': 'https://data.assemblee-nationale.fr/travaux-parlementaires/votes', 'frequence': 'quotidienne'}
CODES = {'pour': 'p', 'pours': 'p', 'contre': 'c', 'contres': 'c', 'abstention': 'a', 'abstentions': 'a', 'nonvotant': 'n', 'nonvotants': 'n'}


def majorite(p, c, a):
    """La position la plus votée du groupe. Rien en cas d'égalité ou si personne n'a voté."""
    n, k = max((p, 'p'), (c, 'c'), (a, 'a'))
    return k if n and [p, c, a].count(n) == 1 else '.'


def recompter(X):
    """L'Assemblée publie une « position majoritaire » parfois contraire à son propre décompte (119 pour, 2 abstentions, notés « abstention »).
    Nexus la recalcule à partir des votes, puis marque en majuscule le vote d'un élu qui diffère de la majorité de son groupe."""
    M, faux = [], 0
    for G in X['groupes']:
        m = {}
        for g in G:
            k = majorite(*g[2:5]); faux += sum(g[2:5]) > 0 and k != g[1]; g[1] = m[g[0]] = k
        M.append(m)
    for id, r in X['votes'].items():
        H, out, h = X['appart'].get(id, []), [], -1
        for i, c in enumerate(r):
            while h + 1 < len(H) and H[h + 1][0] <= i: h += 1
            c = c.lower()
            if c in 'pca' and h >= 0: m = M[i].get(H[h][1], '.'); c = c.upper() if m != '.' and m != c else c
            out.append(c)
        X['votes'][id] = ''.join(out)
    return faux


def depouiller(octets):
    z = zipfile.ZipFile(io.BytesIO(octets))
    S = []
    for n in z.namelist():
        if n.endswith('.json'):
            o = json.loads(z.read(n))
            S += [o['scrutin']] if 'scrutin' in o else liste((o.get('scrutins') or {}).get('scrutin'))
    S.sort(key=lambda s: int(s['numero']))
    L, V, D, A, Q = [], {}, [], {}, []
    for i, s in enumerate(S):
        d = (s.get('syntheseVote') or {}).get('decompte') or {}
        dossier = nul(((s.get('objet') or {}).get('dossierLegislatif') or {}).get('libelle')) if isinstance((s.get('objet') or {}).get('dossierLegislatif'), dict) else None
        titre = propre(s.get('titre')).rstrip('.')
        L.append([int(s['numero']), iso(s.get('dateScrutin')), titre[:420], 1 if 'adopt' in str((s.get('sort') or {}).get('code')) and 'pas' not in str((s.get('sort') or {}).get('code')) else 0] + [int(nul(d.get(k)) or nul(d.get(k + 's')) or 0) for k in ('pour', 'contre')] + [int(nul(d.get('abstentions')) or nul(d.get('abstention')) or 0), dossier])
        D.append([]); Q.append(nul(s.get('seanceRef')))
        for g in liste((((s.get('ventilationVotes') or {}).get('organe') or {}).get('groupes') or {}).get('groupe')):
            v = g.get('vote') or {}
            maj = CODES.get(str(v.get('positionMajoritaire')).lower())
            org, N = 'an-' + str(nul(g.get('organeRef'))), dict.fromkeys('pcan', 0)
            for k, x in (v.get('decompteNominatif') or {}).items():
                c = CODES.get(k.lower())
                for q in liste((x or {}).get('votant')) if c and isinstance(x, dict) else []:
                    N[c] += 1
                    if (h := A.setdefault('an-' + q['acteurRef'], [])) == [] or h[-1][1] != org: h.append([i, org])
                    V.setdefault('an-' + q['acteurRef'], {})[i] = c
            D[i].append([org, maj or '.', N['p'], N['c'], N['a'], N['n']])
    ruban = lambda d: ''.join(d.get(i, '.') for i in range(len(L)))
    X = {'scrutins': L, 'votes': {k: ruban(v) for k, v in V.items()}, 'groupes': D, 'appart': A, 'seances': Q}
    X['corriges'] = recompter(X); return X


def collecter(anciens=None):
    r = Recolte()
    R = dict(anciens or {})
    for leg, u in LEGISLATURES.items():
        if leg != '17' and 'groupes' in R.get(leg, {}) and ('seances' in R[leg] or leg != '16'):
            if 'corriges' not in R[leg]: R[leg]['corriges'] = recompter(R[leg])
            continue  # législature close, déjà lue avec le détail par groupe
        try:
            R[leg] = depouiller(telecharger(u))
        except Exception as e:
            r.notes.append(f'{leg}e législature indisponible : {type(e).__name__}')
            if leg == '17' and leg not in R:
                raise
    for X in R.values():
        if 'groupes' in X and 'corriges' not in X: X['corriges'] = recompter(X)
    if len(R['17']['scrutins']) < 5000:
        raise ValueError('Volume anormal')
    r.annexes['cache'] = R
    r.notes.append('Scrutins : ' + ', '.join(f"{k}e législature {len(v['scrutins'])}" for k, v in sorted(R.items(), reverse=True)) + '.')
    r.notes.append('Position majoritaire publiée contraire au décompte, recalculée : ' + ', '.join(f"{v.get('corriges', 0)} en {k}e" for k, v in sorted(R.items(), reverse=True)) + '.')
    return r
