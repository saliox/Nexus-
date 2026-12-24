"""Index de l'égalité entre femmes et hommes, publié chaque année par les entreprises de 50 salariés et plus. Rattaché par numéro SIREN."""
import io, re, zipfile
from collections import defaultdict
from datetime import date
from html import unescape

from commun import Recolte, frais, propre, telecharger

URL = 'https://egapro.travail.gouv.fr/index-egalite-fh.xlsx'
SOURCE = {'titre': 'Index de l’égalité professionnelle entre les femmes et les hommes', 'editeur': 'Ministère du Travail', 'licence': 'Licence Ouverte 2.0', 'url': 'https://www.data.gouv.fr/datasets/index-egalite-professionnelle-f-h-des-entreprises-de-50-salaries-ou-plus', 'frequence': 'quotidienne'}
VERSION, JOURS = 1, 12
COLS = {'Année': 'an', 'SIREN': 's', 'Entreprises UES (SIREN)': 'ues', 'Note Ecart rémunération': 'ecart', 'Note Hautes rémunérations': 'haut', 'Note Index': 'note', 'Nom UES': 'nom'}


def lignes(z):
    """Lit la feuille par morceaux : elle pèse près de 200 Mo une fois ouverte."""
    reste = ''
    with z.open(next(n for n in z.namelist() if n.startswith('xl/worksheets/sheet'))) as f:
        while b := f.read(4_000_000):
            reste += b.decode('utf-8', 'ignore'); *L, reste = reste.split('</row>')
            for l in L: yield {c: unescape(re.sub('<[^>]+>', '', v)) for c, v in re.findall(r'<c r="([A-Z]+)\d+"[^>]*>(.*?)</c>', l, re.S)}


def collecter(cache=None):
    r = Recolte()
    if not frais(cache, VERSION, JOURS):
        z, tete, A = zipfile.ZipFile(io.BytesIO(telecharger(URL, delai=300))), None, defaultdict(dict); ent = lambda v: int(float(v)) if re.fullmatch(r'\d+(\.\d+)?', v or '') else None
        for l in lignes(z):
            if tete is None:
                tete = {c: COLS[propre(v)] for c, v in l.items() if propre(v) in COLS}
                if len(tete) != len(COLS): raise ValueError(f'Colonnes disparues : {sorted(set(COLS.values()) - set(tete.values()))}')
                continue
            x = {tete[c]: v for c, v in l.items() if c in tete}; an, note = ent(x.get('an')), ent(x.get('note'))
            if not an or not re.fullmatch(r'\d{9}', x.get('s') or ''): continue
            v = [note, ent(x.get('ecart')), ent(x.get('haut'))]
            for s in {x['s'], *re.findall(r'\((\d{9})\)', x.get('ues') or '')}: A[s][an] = v + ([propre(x['nom'])] if x.get('nom') else [])
        if len(A) < 20000: raise ValueError(f'{len(A)} entreprises')
        cache = {'version': VERSION, 'le': date.today().isoformat(), 'A': {s: [[an, *v] for an, v in sorted(D.items(), reverse=True)] for s, D in A.items()}}
    r.annexes['cache'] = cache; r.notes.append(f"{len(cache['A'])} entreprises"); return r
