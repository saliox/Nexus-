"""Agenda des séances publiques de l'Assemblée : heure d'ouverture de chaque séance. Sert à repérer les votes de nuit et ceux des derniers jours avant une interruption."""
import io, json, zipfile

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


def collecter(cache=None):
    r, cache = Recolte(), dict(cache or {})
    for leg in ('17', '16'):
        if leg == '16' and leg in cache: continue
        try: cache[leg] = seances(telecharger(f'{B}{leg}/vp/reunions/Agenda.json.zip'))
        except Exception as e:
            if leg == '17' and leg not in cache: raise
            r.notes.append(f'{leg}e législature indisponible : {type(e).__name__}')
    if len(cache['17']) < 200: raise ValueError(f"Volume anormal : {len(cache['17'])} séances")
    r.annexes['cache'] = cache; r.notes.append('Séances publiques : ' + ', '.join(f'{k}e législature {len(v)}' for k, v in sorted(cache.items(), reverse=True)) + '.')
    return r
