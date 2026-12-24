"""Assemblée nationale : députés depuis 1997, groupes, rattachements, commissions, groupes d'études et d'amitié."""
import html, io, json, re, zipfile
from commun import Recolte, iso, liste, norm, nul, propre, slug, telecharger

URL = ('https://data.assemblee-nationale.fr/static/openData/repository/17/amo/tous_acteurs_mandats_organes_xi_legislature/'
       'AMO30_tous_acteurs_tous_mandats_tous_organes_historique.json.zip')
SOURCE = {'titre': 'Acteurs, mandats et organes', 'editeur': 'Assemblée nationale', 'licence': 'Licence Ouverte',
          'url': 'https://data.assemblee-nationale.fr/acteurs/historique-des-deputes', 'frequence': 'quotidienne'}
MINIMUM = 2000
# type d'organe -> (type de relation, réunir les législatures successives)
RETENUS = {'GP': ('groupe', False), 'PARPOL': ('rattachement', True), 'COMPER': ('commission', True), 'GE': ('etudes', True),
           'GEVI': ('etudes', True), 'GA': ('amitie', True), 'CNPE': ('enquete', False), 'ORGEXTPARL': ('organisme', True), 'DELEG': ('commission', True)}


def organe_id(o):
    genre, reunir = RETENUS[o['codeType']]
    return f"an-{genre}-{slug(o['libelle'])}" if reunir else f"an-{o['uid']}"


PROCHE = re.compile(r"\b(conjointe?|compagn(e|on)|epou(x|se)|mari|femme|famil\w+|frere|soeur|pere|mere|fils|fille|enfants?|proches?|parents?|parente|cousine?|beau \w+|belle \w+|concubine?|pacs\w*|maladie|malade|handicap\w*|hospitalis\w+|grossesse|maternite|conge\w* (?:de )?longue|sante personnelle|mon etat de sante)\b")


def deport(d):
    """Un député s'écarte lui-même d'un débat. L'explication n'est pas reprise si elle parle d'un proche ou de santé : ces données n'ont pas leur place ici."""
    x = propre(re.sub(r'<[^>]+>', ' ', html.unescape(d.get('explication') or ''))) or None; prive = bool(x and PROCHE.search(norm(x))); c = d.get('cible') or {}
    objet = propre(c.get('referenceTextuelle'))
    if PROCHE.search(norm(objet)): objet, prive = None, True
    return [(d.get('datePublication') or '')[:10], objet or (c.get('type') or {}).get('libelle'), (d.get('portee') or {}).get('libelle'), (d.get('instance') or {}).get('libelle'), None if prive else x if not x or len(x) <= 400 else x[:400].rsplit(' ', 1)[0] + '…', int(prive), str(d.get('legislature') or '')]


def collecter(octets=None):
    r = Recolte()
    z = zipfile.ZipFile(io.BytesIO(octets or telecharger(URL)))
    organes, acteurs, deports = {}, [], {}
    for n in z.namelist():
        if '/organe/' in n:
            o = json.loads(z.read(n))['organe']
            organes[o['uid']] = o
        elif '/acteur/' in n:
            acteurs.append(json.loads(z.read(n))['acteur'])
        elif '/deport/' in n:
            d = json.loads(z.read(n))['deport']
            if d.get('datePublication'): deports.setdefault('an-' + d['refActeur'], []).append(deport(d))
    for a in acteurs:
        mandats = liste((a.get('mandats') or {}).get('mandat'))
        ident, naissance = a['etatCivil']['ident'], a['etatCivil'].get('infoNaissance') or {}
        pid = f"an-{a['uid']['#text'] if isinstance(a['uid'], dict) else a['uid']}"
        sieges, ministres = [], []
        for m in mandats:
            deb, fin = iso(m.get('dateDebut')), iso(m.get('dateFin'))
            if m['typeOrgane'] == 'ASSEMBLEE':
                lieu = (m.get('election') or {}).get('lieu') or {}
                prise = iso((m.get('mandature') or {}).get('datePriseFonction'))
                if deb and prise and prise > deb and nul((m.get('mandature') or {}).get('mandatRemplaceRef')): deb = prise  # retour après un passage au gouvernement : la source garde la date de l'élection
                circo, dep = nul(lieu.get('numCirco')), nul(lieu.get('departement'))
                sieges.append(['Député' if ident.get('civ') == 'M.' else 'Députée', ', '.join(filter(None, [dep, f"{circo}e circonscription".replace('1e c', '1re c', 1) if circo == '1' else f'{circo}e circonscription' if circo else None])),
                               deb, fin, nul((m.get('mandature') or {}).get('causeFin')), nul(m.get('legislature'))])
            elif m['typeOrgane'] in ('MINISTERE', 'GOUVERNEMENT'):
                o = organes.get(nul((m.get('organes') or {}).get('organeRef')) or '')
                if o:
                    ministres.append([m['typeOrgane'], propre(o['libelle']), propre(o.get('libelleAbrege')), nul((m.get('infosQualite') or {}).get('libQualite')), deb, fin])
        if not sieges and not ministres:
            continue  # sénateurs : la source primaire est le Sénat
        naiss = nul(naissance.get('dateNais'))
        r.fiche(pid, 'personne', f"{ident['prenom']} {ident['nom']}", fem=1 if ident.get('civ') in ('Mme', 'Mlle') else None, nom=[ident['nom'], ident['prenom']], naiss=naiss, deces=nul(a['etatCivil'].get('dateDeces')),
                prof=nul((a.get('profession') or {}).get('libelleCourant')), mandats=sorted(sieges, key=lambda s: s[2] or ''), hatvp=nul(a.get('uri_hatvp')),
                liens=[['Fiche Assemblée nationale', f"https://www.assemblee-nationale.fr/dyn/deputes/{pid[3:]}"]], ministres=ministres)
        for m in mandats:
            if m['typeOrgane'] not in RETENUS:
                continue
            for ref in liste((m.get('organes') or {}).get('organeRef')):
                o = organes.get(ref)
                if not o:
                    continue
                genre, reunir = RETENUS[o['codeType']]
                oid, leg = organe_id(o), nul(o.get('legislature'))
                genre_fiche = {'GP': 'Groupe parlementaire à l’Assemblée nationale', 'PARPOL': 'Parti ou groupement politique', 'COMPER': 'Commission permanente de l’Assemblée nationale',
                               'GE': 'Groupe d’études de l’Assemblée nationale', 'GEVI': 'Groupe d’études à vocation internationale', 'GA': 'Groupe d’amitié de l’Assemblée nationale',
                               'CNPE': 'Commission d’enquête de l’Assemblée nationale', 'ORGEXTPARL': 'Organisme extraparlementaire', 'DELEG': 'Délégation de l’Assemblée nationale'}[o['codeType']]
                libelle = propre(o['libelle'])
                if o['codeType'] == 'GA' and 'amiti' not in libelle.lower(): libelle = 'Groupe d’amitié ' + libelle
                if o['codeType'] == 'GE' and 'groupe' not in libelle.lower(): libelle = 'Groupe d’études ' + libelle[:1].lower() + libelle[1:] if libelle[:2] != libelle[:2].upper() else 'Groupe d’études ' + libelle
                r.fiche(oid, 'parti' if o['codeType'] == 'PARPOL' else 'institution', libelle, s=genre_fiche + (f', {leg}e législature' if leg and not reunir else ''),
                        al=[x for x in {nul(o.get('libelleAbrev')), nul(o.get('libelleAbrege'))} if x and x != o['libelle'] and 1 < len(x) < 40 and x not in ('GE', 'GA')],
                        fin=iso((o.get('viMoDe') or {}).get('dateFin')) if not reunir else None)
                q = re.sub(r" (du|de la|de l'|des|de)$", '', nul((m.get('infosQualite') or {}).get('libQualite')) or '')
                r.relation(pid, genre, oid, iso(m.get('dateDebut')), iso(m.get('dateFin')), q if q not in ('', 'Membre', 'Député non-inscrit', 'Députée non-inscrite') else None)
    r.annexes['deports'] = {k: sorted(v, reverse=True) for k, v in sorted(deports.items())}
    r.annexes['gouvernements'] = [[propre(o.get('libelleAbrege')), iso(o['viMoDe'].get('dateDebut')), iso(o['viMoDe'].get('dateFin'))] for o in organes.values() if o['codeType'] == 'GOUVERNEMENT']
    if len(r.fiches) < MINIMUM and octets is None:
        raise ValueError(f'Volume anormal : {len(r.fiches)} fiches')
    return r
