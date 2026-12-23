"""Relevé d'échantillons (outil de développement, lancé à la main)."""
import json, re
from pathlib import Path
from commun import telecharger, texte
R = {}
def bloc(n, f):
    try: R[n] = f()
    except Exception as e: R[n] = f'ERREUR {type(e).__name__}: {e}'
M = 'https://raw.githubusercontent.com/mdiplo/Medias_francais/master/'
for f in 'personnes medias organisations personne-media personne-organisation organisation-organisation organisation-media'.split():
    bloc(f, lambda f=f: (lambda t: [len(t.splitlines())] + t.splitlines()[:5])(texte(telecharger(M + f + '.tsv'))))
def sondages():
    t = texte(telecharger('https://www.commission-des-sondages.fr/notices/'))
    i = t.find('fichiers/add/')
    return {'taille': len(t), 'autour': t[max(0, i - 2500):i + 2500], 'annees': re.findall(r'<option[^>]*>[^<]*</option>', t)[:40], 'formulaires': re.findall(r'<form.*?</form>', t, re.S)[:2], 'liens': sorted(set(re.findall(r'href="([^"]*notices[^"]*)"', t)))[:12]}
bloc('sondages', sondages)
AN = 'https://data.assemblee-nationale.fr/static/openData/repository/'
def scrutins():
    import io, zipfile
    out = {}
    for leg, u in {'17': AN + '17/loi/scrutins/Scrutins.json.zip', '16': AN + '16/loi/scrutins/Scrutins.json.zip', '15': AN + '15/loi/scrutins/Scrutins_XV.json.zip', '14': AN + '14/loi/scrutins/Scrutins_XIV.json.zip'}.items():
        try:
            b = telecharger(u); z = zipfile.ZipFile(io.BytesIO(b)); n = z.namelist(); s = json.loads(z.read(n[-1])) if len(n) > 5 else None
            out[leg] = [len(b), len(n), n[-1], json.dumps(s, ensure_ascii=False)[:2600] if s and leg == '17' else None]
        except Exception as e: out[leg] = str(e)
    return out
bloc('scrutins', scrutins)
def cnccfp():
    out = {}
    for i in ('53699158a3a729239d203c2f', '6888e3794b617d420f807630', '64fae920331f58ede55b479e'):
        L = json.loads(telecharger(f'https://www.data.gouv.fr/api/1/datasets/{i}/'))['resources']
        out[i] = [[f['title'][:90], f['format'], f['url']] for f in L][:60]
    return out
bloc('cnccfp', cnccfp)
bloc('basta', lambda: re.findall(r'(?:src|href)="([^"]+)"', texte(telecharger('https://basta.media/IMG/webdocs/police/')))[:60])
Path('sonde.json').write_text(json.dumps(R, ensure_ascii=False, indent=1), encoding='utf-8')
