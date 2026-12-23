"""Sénat : tous les sénateurs de la Ve République, mandats et groupes."""
import json
from commun import Recolte, iso, lire_csv, norm, propre, slug, telecharger

BASE = 'https://data.senat.fr/data/senateurs/'
SOURCE = {'titre': 'Les sénateurs de la Ve République', 'editeur': 'Sénat', 'licence': 'Licence Ouverte', 'url': 'https://data.senat.fr/les-senateurs/', 'frequence': 'quotidienne'}


def collecter(general=None, mandats=None, groupes=None):
    r = Recolte()
    essai = general is not None
    S = json.loads(general or telecharger(BASE + 'ODSEN_GENERAL.json'))['results']
    M = lire_csv(mandats or telecharger(BASE + 'ODSEN_ELUSEN.csv'), ',', ['Matricule', 'Date de début de mandat', 'Date de fin de mandat', 'Motif fin de mandat'])
    G = lire_csv(groupes or telecharger(BASE + 'ODSEN_HISTOGROUPES.csv'), ',', ['Matricule', 'Nom court du groupe politique', "Date de début d'appartenance", "Date de fin d'appartenance", 'Nom court fonction'])
    sieges = {}
    for m in M:
        sieges.setdefault(m['Matricule'], []).append([iso(m['Date de début de mandat']), iso(m['Date de fin de mandat']), propre(m['Motif fin de mandat']) or None])
    if not essai and len(S) < 1500:
        raise ValueError(f'Volume anormal : {len(S)} sénateurs')
    for s in S:
        pid, nom, prenom = f"senat-{s['Matricule']}", propre(s['Nom_usuel']), propre(s['Prenom_usuel'])
        titre = 'Sénateur' if s['Qualite'] == 'M.' else 'Sénatrice'
        L = sorted(sieges.get(s['Matricule'], []), key=lambda x: x[0] or '')
        r.fiche(pid, 'personne', f'{prenom} {nom}', fem=1 if s['Qualite'] in ('Mme', 'Mlle') else None, nom=[nom, prenom], naiss=iso(s.get('Date_naissance')), deces=iso(s.get('Date_de_deces')), prof=propre(s.get('Description_de_la_profession')) or None, siege=s['Etat'] == 'ACTIF',
                mandats=[[titre, propre(s.get('Circonscription')), d, f, c, None] for d, f, c in L],
                liens=[['Fiche Sénat', 'https://www.senat.fr/senateur/' + norm(nom).replace(' ', '_') + '_' + norm(prenom).replace(' ', '_') + s['Matricule'].lower() + '.html']])
    vus = {}
    for g in G:
        pid = f"senat-{g['Matricule']}"
        if pid not in r.fiches or not g['Nom court du groupe politique'] or g['Code du groupe politique'] == 'AUCUN':
            continue
        gid = 'senat-groupe-' + slug(g['Nom court du groupe politique'])
        r.fiche(gid, 'institution', g['Nom court du groupe politique'], s='Groupe politique au Sénat', al=[g['Code du groupe politique']])
        deb, fin, f = iso(g["Date de début d'appartenance"]), iso(g["Date de fin d'appartenance"]), propre(g['Nom court fonction'])
        k = (pid, gid, deb, fin)
        vus.setdefault(k, set()).add(f if f and f != 'Membre' else '')
    for (pid, gid, deb, fin), f in vus.items():
        r.relation(pid, 'groupe', gid, deb, fin, ', '.join(sorted(x for x in f if x)))
    return r
