"""Sonde : regarde une source avant d'écrire ou de modifier un collecteur. Ne publie rien."""
import io, json, re, sys, zipfile
sys.path.insert(0, 'collecte')
from commun import norm, propre, telecharger
out = []
for leg in (17, 16):
    z = zipfile.ZipFile(io.BytesIO(telecharger(f'https://data.assemblee-nationale.fr/static/openData/repository/{leg}/loi/dossiers_legislatifs/Dossiers_Legislatifs.json.zip')))
    for n in z.namelist():
        if 'dossierParlementaire' not in n or not n.endswith('.json'): continue
        d = json.loads(z.read(n)).get('dossierParlementaire') or {}; t = d.get('titreDossier') or {}
        if re.search(r'fin de vie|aide a mourir|fluoroalkyl|soins palliatifs', norm(propre(t.get('titre')))): out.append([leg, d.get('uid'), propre(t.get('titre'))[:160], t.get('titreChemin'), t.get('senatChemin'), json.dumps(d.get('initiateur'))[:300]])
print(json.dumps({'dossiers': out}, ensure_ascii=False, indent=1)); open('sonde.json', 'w').write('{}')
