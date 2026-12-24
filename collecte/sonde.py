"""Sonde : regarde une source avant d'écrire ou de modifier un collecteur. Ne publie rien."""
import io, json, re, subprocess, sys, tempfile, time, zipfile
sys.path.insert(0, 'collecte')
from commun import liste, norm, propre, telecharger, texte
S = {}


def essai(nom):
    def f(g):
        t = time.time()
        try: S[nom] = g()
        except Exception as e: S[nom] = f'{type(e).__name__} {e}'
        print(nom, round(time.time() - t), 's', file=sys.stderr); open('sonde.json', 'w').write(json.dumps(S, ensure_ascii=False, indent=1)); return g
    return f


MOTS = r"retraite|fortune|mineurs|minorité|droit du sol|nationalité|pesticide|néonic|glyphosate|écophyto|normes|PFAS|polluants|drogue|narcotrafic|stupéfiant|rétention|expuls|OQTF|irrégulier|fin de vie|mourir|déserts médicaux|installation des médecins|internat|médecins|audiovisuel|nucléaire|éolien|renouvelable"
for nom, u in {'rn': 'https://www.lagazettedescommunes.com/wp-content/uploads/2024/07/programme-rn-legislatives2024.pdf', 'nfp': 'https://lafranceinsoumise.fr/wp-content/uploads/2024/06/PROGRAMME-FRONT-POPULAIRE.pdf', 'ens': 'https://doc.ensemble-2024.fr/programme-legislatives-24.pdf', 'lr': 'https://www.micheletabarot.fr/images/Legislatives2024/240724PLU_VPresse.pdf'}.items():
    @essai(nom)
    def _(u=u):
        with tempfile.NamedTemporaryFile(suffix='.pdf') as f:
            f.write(telecharger(u)); f.flush(); P = subprocess.run(['pdftotext', '-layout', f.name, '-'], capture_output=True, text=True).stdout.split('\f')
        out = []
        for i, p in enumerate(P, 1):
            t = re.sub(r'\s+', ' ', p); fin = 0
            for m in re.finditer(MOTS, t, re.I):
                if m.start() < fin: continue
                fin = m.end() + 150; out.append([i, t[max(0, m.start() - 110):fin]])
        return {'pages': len(P), 'debut': re.sub(r'\s+', ' ', P[0])[:300], 'extraits': out}


@essai('auteurs')
def _():
    z = zipfile.ZipFile(io.BytesIO(telecharger('https://data.assemblee-nationale.fr/static/openData/repository/17/loi/dossiers_legislatifs/Dossiers_Legislatifs.json.zip'))); out = []
    M = re.compile(r"ultra riches|mineurs delinquants|nationalite francaise a mayotte|metier d agriculteur|perfluoroalkylees|piege du narcotrafic|retention administrative|aide a mourir|deserts medicaux|financement de l audiovisuel public|climat pour les annees 2025|economique de l energie|systeme de retraite plus juste|dite reforme des retraites|abroger la loi n 2023 270")
    for n in z.namelist():
        if 'dossierParlementaire' not in n or not n.endswith('.json'): continue
        d = json.loads(z.read(n)).get('dossierParlementaire') or {}; t = d.get('titreDossier') or {}
        if M.search(norm(propre(t.get('titre')))): out.append([d.get('uid'), propre(t.get('titre'))[:200], t.get('titreChemin'), t.get('senatChemin'), json.dumps(d.get('initiateur'), ensure_ascii=False)[:500]])
    return out


print(json.dumps(S, ensure_ascii=False, indent=1))
