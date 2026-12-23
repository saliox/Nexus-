"""Relevé d'échantillons (outil de développement, lancé à la main)."""
import csv, io, json, subprocess
from pathlib import Path
from commun import telecharger, texte
R = {}
P = 'https://static.data.gouv.fr/resources/comptes-des-partis-et-groupements-politiques/'
for an, u in {2024: '20260210-110641/comptes-partis-exercice-2024.csv', 2021: '20260210-151846/comptes-partis-exercice-2021.csv'}.items():
    L = list(csv.DictReader(io.StringIO(texte(telecharger(P + u))), delimiter=';'))
    R[an] = {'colonnes': [c for c in L[0] if not c.endswith(('_brut', '_depreciations'))], 'rn': {k: v for l in L if l['Nom_du_parti'].upper().startswith('RASSEMBLEMENT NATIONAL') for k, v in l.items() if v not in ('0', '', None) and not k.endswith(('_brut', '_depreciations'))}, 'noms': [l['Nom_du_parti'] for l in L][:80]}
D = 'https://static.data.gouv.fr/resources/elections-legislatives-generales-des-30-juin-et-7-juillet-2024/20250729-150633/comptes-campagne-legislatives-2024.csv'
R['leg'] = [l[:900] for l in texte(telecharger(D)).splitlines() if l.strip(' ;')][:6]
for i in (2430, 2470, 2464):
    p = Path(f'/tmp/{i}.pdf'); p.write_bytes(telecharger(f'https://www.commission-des-sondages.fr/medias/fichiers/add/{i}'))
    R[f'pdf{i}'] = subprocess.run(['pdftotext', str(p), '-'], capture_output=True, text=True).stdout[2500:9500]
Path('sonde.json').write_text(json.dumps(R, ensure_ascii=False, indent=1), encoding='utf-8')
