"""Agenda de l'Assemblée : heure d'ouverture des séances (votes de nuit, veilles d'interruption) et présence relevée aux réunions de commission."""
import io, json, zipfile
from collections import defaultdict

from commun import Recolte, telecharger

B = 'https://data.assemblee-nationale.fr/static/openData/repository/'
SOURCE = {'titre': 'Agenda des séances publiques', 'editeur': 'Assemblée nationale', 'licence': 'Licence Ouverte', 'url': 'https://data.assemblee-nationale.fr/reunions/reunions', 'frequence': 'quotidienne'}


def seances(octets):
    """{identifiant de la séance: ouverture prévue, à l'heure de Paris}"""
    z, S = zipfile.ZipFile(io.BytesIO(octets)), {}
    for n in z.namelist():
        if not n.endswith('.json'): continue
        o = json.loads(z.read(n)).get('reunion') or {}
        if 'seance' not in str(o.get('@xsi:type')).lower() or not isinstance(o.get('timeStampDebut'), str): continue
        if 'nnul' in str((o.get('cycleDeVie') or {}).get('etat')): continue  # séance annulée
        S[o['uid']] = o['timeStampDebut'][:16]
    return S


def presences(octets):
    """{député: [présent, excusé, absent]} sur les réunions de commission où l'Assemblée publie la présence."""
    z, P, n = zipfile.ZipFile(io.BytesIO(octets)), defaultdict(lambda: [0, 0, 0]), 0
    for f in z.namelist():
        if not f.endswith('.json'): continue
        o = json.loads(z.read(f)).get('reunion') or {}
        if 'ommission' not in str(o.get('@xsi:type')) or 'nnul' in str((o.get('cycleDeVie') or {}).get('etat')): continue
        L = (((o.get('participants') or {}).get('participantsInternes') or {}).get('participantInterne')) or []
        L = [L] if isinstance(L, dict) else L; n += bool(L)
        for x in L:
            k = {'p': 0, 'e': 1, 'a': 2}.get(str(x.get('presence') or '')[:1].lower())
            if k is not None and x.get('acteurRef'): P[x['acteurRef']][k] += 1
    return {'reunions': n, 'elus': dict(sorted(P.items()))}


def collecter(cache=None):
    r, cache = Recolte(), dict(cache or {})
    for leg in ('17', '16'):
        if leg == '16' and leg in cache and 'p16' in cache: continue
        try: b = telecharger(f'{B}{leg}/vp/reunions/Agenda.json.zip'); cache[leg], cache['p' + leg] = seances(b), presences(b)
        except Exception as e:
            if leg == '17' and leg not in cache: raise
            r.notes.append(f'{leg}e législature indisponible : {type(e).__name__}')
    if len(cache['17']) < 200: raise ValueError(f"Volume anormal : {len(cache['17'])} séances")
    r.annexes['cache'] = cache; r.notes.append('Séances publiques : ' + ', '.join(f'{k}e législature {len(v)}' for k, v in sorted(cache.items(), reverse=True) if k[0] != 'p') + '. Réunions de commission avec présence publiée : ' + ', '.join(f"{k[1:]}e législature {v['reunions']}" for k, v in sorted(cache.items(), reverse=True) if k[0] == 'p') + '.')
    return r
