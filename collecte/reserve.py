"""Réserve parlementaire : subventions que chaque député ou sénateur a fait attribuer, bénéficiaire par bénéficiaire. Supprimée par la loi en 2017."""
import csv, io, re, zipfile

from commun import Recolte, norm, propre, sans_contact, telecharger, texte, titre_nom

AN = 'https://data.assemblee-nationale.fr/static/openData/repository/RESERVE_PARLEMENTAIRE/{}_reserve_parlementaire.csv.zip'
SENAT = 'https://data.senat.fr/data/reserve/reserve{}.csv'
SOURCE = {'titre': 'Réserve parlementaire, 2013 à 2017', 'editeur': 'Assemblée nationale et Sénat', 'licence': 'Licence Ouverte', 'url': 'https://data.assemblee-nationale.fr/autres/reserve-parlementaire', 'frequence': 'données closes : la réserve a été supprimée en 2017'}


def montant(s):
    s = re.sub(r'[^\d,.-]', '', s or '').replace(',', '.')
    try: return round(float(s))
    except ValueError: return None


def lire(octets, an, chambre):
    """[chambre, année, identifiant ou nom, bénéficiaire, objet, montant, groupe]"""
    t = texte(octets); i = next((k for k, l in enumerate(t.splitlines()[:40]) if re.search(r'b[ée]n[ée]ficiaire|destinataire', l, re.I) and re.search(r'montant', l, re.I)), None)
    if i is None: raise ValueError(f'En-tête de {chambre} {an} non reconnu : ' + ' | '.join(l[:160] for l in t.splitlines()[:6]))
    t = '\n'.join(t.splitlines()[i:])
    sep = max(';,\t', key=t.splitlines()[0].count); f = csv.DictReader(io.StringIO(t), delimiter=sep); C = {norm(c): c for c in f.fieldnames if c}
    def col(*M): return next((C[c] for m in M for c in C if re.search(m, c)), None)
    ben, obj, mt, nom, pre, grp, ida = col('^beneficiaire', 'beneficiaire', 'destinataire'), col('descriptif', 'objet', 'nature', 'projet'), col('^montant', 'montant', 'subvention'), col(r'^nom( |$)', 'senateur', r'\bnom\b'), col('^prenom', 'prenom'), col('groupe'), col('id acteur')
    if not (ben and mt and nom): raise ValueError(f'Colonnes de {chambre} {an} : {list(C)[:14]}')
    out = []
    for x in f:
        v = montant(x.get(mt)); b = sans_contact(x.get(ben)).strip('"« »')
        if not v or v < 0 or v > 5_000_000 or not b: continue
        qui = f"{titre_nom(x.get(pre) or '')} {titre_nom(x.get(nom) or '')}".strip()
        out.append([chambre, an, ('an-' + x[ida].strip()) if ida and re.fullmatch(r'PA\d+', (x.get(ida) or '').strip()) else qui, b[:140], sans_contact(x.get(obj) or '')[:160] if obj else '', v, propre(x.get(grp) or '') if grp else ''])
    return out


def collecter(cache=None):
    r, cache = Recolte(), dict(cache or {})
    for an in (2013, 2014, 2015, 2016):
        if f'an{an}' not in cache:
            z = zipfile.ZipFile(io.BytesIO(telecharger(AN.format(an)))); cache[f'an{an}'] = lire(z.read(z.namelist()[0]), an, 'an')
    for an in (2014, 2015, 2016, 2017):
        if f'se{an}' not in cache:
            try: cache[f'se{an}'] = lire(telecharger(SENAT.format(an)), an, 'senat')
            except Exception as e: r.notes.append(f'Sénat {an} non lu : {type(e).__name__} {str(e)[:160]}')
    n = {k: len(v) for k, v in sorted(cache.items())}
    if sum(n.values()) < 40000: raise ValueError(f'Volume anormal : {n}')
    r.annexes['cache'] = cache; r.notes.append('Subventions lues : ' + ', '.join(f'{k} {v}' for k, v in n.items()))
    return r
