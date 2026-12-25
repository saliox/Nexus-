"""Répertoire national des élus : maires, présidents d'intercommunalité, conseillers départementaux et régionaux.
Publié : nom, mandat, territoire, dates. Jamais publié : date de naissance (elle sert seulement à reconnaître une personne déjà présente), profession."""
import csv, io, json, re

from commun import Recolte, iso, norm, propre, telecharger, texte, titre_nom

API = 'https://www.data.gouv.fr/api/1/datasets/5c34c4d1634f4173183a64f1/'
SOURCE = {'titre': 'Répertoire national des élus', 'editeur': 'Ministère de l’Intérieur', 'licence': 'Licence Ouverte 2.0', 'url': 'https://www.data.gouv.fr/datasets/repertoire-national-des-elus-1/', 'frequence': 'trimestrielle environ'}
FICHIERS = {'maires': r'maires?-mai', 'dep': r'departementaux-cd', 'reg': r'regionaux-cr', 'epci': r'communautaires-epci', 'ass': r'assemblee-ma\b'}


def colonne(L, *mots):
    """Nom exact de la colonne qui contient tous ces mots. Échoue si elle a disparu."""
    for c in L:
        if all(m in norm(c) for m in mots): return c
    raise ValueError(f'Colonne disparue : {mots}')


def lignes(octets):
    f = csv.DictReader(io.StringIO(texte(octets)), delimiter=';')
    return list(f), f.fieldnames


lieu_dit = lambda s: re.sub(r"(?<=[-' ])(De|Du|Des|La|Le|Les|Sur|Sous|En|Et|L|D|Aux|Au|Lès)(?=[-' ])", lambda m: m[0].lower(), re.sub(r'^(Cc|Ca|Cu)(?= )', lambda m: m[0].upper(), propre(s)))


def lire(genre, octets):
    """[territoire, canton ou commune, prénom et nom, naissance, fonction, début, code]"""
    L, C = lignes(octets); nom, prenom, naiss, deb = colonne(C, 'nom de l elu'), colonne(C, 'prenom'), colonne(C, 'date de naissance'), colonne(C, 'debut du mandat')
    fct = next((c for c in C if 'libelle de la fonction' in norm(c)), None); dfct = next((c for c in C if 'debut de la fonction' in norm(c)), None)
    if genre == 'maires': terr, lieu = colonne(C, 'code du departement'), colonne(C, 'libelle de la commune')
    elif genre == 'dep': terr, lieu = colonne(C, 'code du departement'), colonne(C, 'libelle du canton')
    elif genre == 'epci': terr, lieu = colonne(C, 'code du departement'), next(c for c in C if norm(c).startswith('libelle') and re.search(r'epci|communaut', norm(c)))
    elif genre == 'ass': terr, lieu = C[0], C[1]
    else: terr, lieu = colonne(C, 'libelle de la region'), colonne(C, 'libelle de la section')
    autre = next((c for c in C if 'code de la collectivite a statut' in norm(c)), None); insee = next((c for c in C if norm(c) == 'code de la commune'), None); out = []
    dep = lambda c: c[:3] if c.startswith('97') else c[:2]  # quelques lignes ont perdu leur département : le code de la commune le contient
    for x in L:
        f = propre(x.get(fct) or '') if fct else 'Maire' if genre == 'maires' else ''
        if genre == 'epci' and not re.match(r'pr[ée]sident', f, re.I): continue
        if not propre(x[nom]): continue
        out.append([lieu_dit(x[terr]) or propre(x.get(autre)) or dep(propre(x.get(insee)) if genre == 'maires' else ''), lieu_dit(x[lieu]), f"{titre_nom(x[prenom])} {titre_nom(x[nom])}", iso(x[naiss]), f, iso(x.get(dfct) or '') or iso(x[deb])])
    return out


def collecter(fichiers=None):
    r = Recolte()
    if not fichiers:
        R = json.loads(texte(telecharger(API)))['resources']; fichiers = {}
        for g, motif in FICHIERS.items():
            u = next((x['url'] for x in R if re.search(motif, x['title'].lower().replace('.csv', ''))), None)
            if u: fichiers[g] = telecharger(u)
            else: r.notes.append(f'Fichier absent du répertoire : {g}')
        r.notes.append('Version publiée le ' + max(x['last_modified'] for x in R)[:10])
    T = {g: lire(g, b) for g, b in fichiers.items()}
    if len(fichiers) > 2 and (len(T.get('maires', [])) < 30000 or len(T.get('dep', [])) < 3500 or len(T.get('reg', [])) < 1500): raise ValueError('Volume anormal : ' + str({g: len(L) for g, L in T.items()}))
    deps = {}
    for x in csv.DictReader(io.StringIO(texte(fichiers['maires'])), delimiter=';') if 'maires' in fichiers else []: deps[propre(x['Code du département']) or propre(list(x.values())[2])] = lieu_dit(x['Libellé du département']) or lieu_dit(list(x.values())[3])
    deps.pop('', None)
    r.annexes['elus'] = T; r.annexes['deps'] = dict(sorted(deps.items()))
    r.notes.append(', '.join(f'{g} : {len(L)}' for g, L in T.items()))
    return r
