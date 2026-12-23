"""Relevé d'échantillons (outil de développement, lancé à la main)."""
import json, re, subprocess
from pathlib import Path
from commun import telecharger, texte
R = {}
def bloc(n, f):
    try: R[n] = f()
    except Exception as e: R[n] = f'ERREUR {type(e).__name__}: {e}'
D = 'https://static.data.gouv.fr/resources/'
P = D + 'comptes-des-partis-et-groupements-politiques/'
for n, u in {'p2024': P + '20260210-110641/comptes-partis-exercice-2024.csv', 'p2021': P + '20260210-151846/comptes-partis-exercice-2021.csv',
             'leg2024': D + 'elections-legislatives-generales-des-30-juin-et-7-juillet-2024/20250729-150633/comptes-campagne-legislatives-2024.csv'}.items():
    bloc(n, lambda u=u: (lambda L: {'n': len(L), 'tete': [l[:2500] for l in L[:3]]})(texte(telecharger(u)).splitlines()))
C = 'https://www.commission-des-sondages.fr'
def annees():
    out = {}
    for a in (2017, 2021, 2025):
        t = texte(telecharger(f'{C}/notices/year/{a}')); L = re.findall(r'<a href="(/medias/fichiers/add/\d+)"[^>]*>(.*?)</a>', t, re.S)
        out[a] = [len(L), L[:12], re.findall(r'notices-mois-titre"[^>]*>(.*?)<', t)[:4]]
    return out
bloc('annees', annees)
def notices():
    out = {}
    for i in (2470, 2472, 2466, 2433, 2430, 2464):
        b = telecharger(f'{C}/medias/fichiers/add/{i}'); p = Path(f'/tmp/{i}.pdf'); p.write_bytes(b)
        out[i] = [len(b), b[:5].decode('latin1'), subprocess.run(['pdftotext', '-layout', str(p), '-'], capture_output=True, text=True).stdout[:7000]]
    return out
bloc('notices', notices)
Path('sonde.json').write_text(json.dumps(R, ensure_ascii=False, indent=1), encoding='utf-8')
