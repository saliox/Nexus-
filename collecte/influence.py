"""Répertoire de l'influence étrangère : qui agit en France pour un État ou une organisation étrangère. Tous pays confondus."""
import json, re

from commun import Recolte, iso, propre, telecharger, texte, titre_nom
from pays import pays as nom_pays

PAGE = 'https://www.hatvp.fr/repertoire-de-linfluence-etrangere/liste-des-entites-influence-enregistrees/'
SOURCE = {'titre': 'Répertoire de l’influence étrangère', 'editeur': 'HATVP', 'licence': 'Document public', 'url': PAGE, 'frequence': 'quotidienne'}


def inscrits(html):
    """La liste est écrite dans la page, sous forme de texte JSON protégé."""
    m = re.search(r"stock loaded: (\{.*?\})'\s*\)", html, re.S)
    if not m: raise ValueError('Liste introuvable dans la page')
    return json.loads(json.loads('"' + m[1].replace("\\'", "'").replace('\\/', '/') + '"'))['listeEspacesInscrits']


def collecter():
    r = Recolte(); L = inscrits(texte(telecharger(PAGE))); T, tables = {}, []
    for e in L:
        t = e.get('typeOrganisation') or {}; T[t.get('code')] = t.get('label')
        if re.search(r'physique|particulier|individu', str(t.get('label')), re.I): continue  # seules les organisations sont reprises
        nom = titre_nom(propre(e.get('nomUsage') or e['denomination'])); id = str(e['identifiant']); siren = id if re.fullmatch(r'\d{9}', id) else None; pays = [nom_pays(p['libelle']) or titre_nom(propre(p['libelle'])) for p in e.get('puissancesEtrangeresRepresentees') or [] if p['libelle'] != 'AUTRE']
        tables.append([siren, id, nom, propre(t.get('label')), iso(e.get('dateInscription', '')[:10]), pays])
    if not tables: raise ValueError('Aucun inscrit')
    r.annexes['influence'] = sorted(tables, key=lambda x: x[4] or '', reverse=True)
    r.notes.append(f'{len(tables)} organisations inscrites, {sum(1 for x in tables if x[5])} indiquent un pays. L’inscription est obligatoire depuis le 1er octobre 2025.'); print('types du répertoire étranger :', T)
    return r
