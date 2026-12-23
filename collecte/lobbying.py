"""HATVP : répertoire des représentants d'intérêts, clients, affiliations, dépenses et activités déclarées."""
import json, re
from commun import Recolte, iso, propre, telecharger

URL = 'https://www.hatvp.fr/agora/opendata/agora_repertoire_opendata.json'
SOURCE = {'titre': 'Répertoire des représentants d’intérêts', 'editeur': 'Haute Autorité pour la transparence de la vie publique', 'licence': 'Licence Ouverte 2.0',
          'url': 'https://www.hatvp.fr/le-repertoire/', 'frequence': 'quotidienne'}
# Ces catégories désignent des personnes physiques : le nom n'est pas repris.
PERSONNES = {'travailleur independant', 'consultant independant', 'avocat independant'}


def ident(x):
    brut, t = re.sub(r'\W', '', str(x.get('identifiantNational') or '')).upper(), x.get('typeIdentifiantNational')
    if t == 'SIREN' and (m := re.search(r'\d{9}$', brut)):
        return 'siren-' + m[0]
    return ('rna-' if t == 'RNA' else 'hatvp-') + brut if brut else None


def plancher(tranche):
    """« > = 100 000 euros et < 200 000 euros » -> 100000. Sert au tri, jamais à l'affichage."""
    n = re.findall(r'\d[\d\s\u202f\xa0]*', tranche or '')
    v = [int(re.sub(r'\D', '', x)) for x in n]
    return (v[0] if len(v) > 1 or '<' not in tranche else 0) if v else 0


def site(u):
    """Première adresse valable d'un champ saisi librement. Une adresse contenant @ est écartée."""
    m = re.match(r'https?://[^\s;,@<>"]+(?=[\s;,]|$)', propre(u))
    return m[0] if m and '.' in m[0] else None


def tranche(s):
    s = propre(s).replace('> =', '≥').replace('>=', '≥').replace('< =', '≤').replace(' euros', ' €').replace(' et <', ', <')
    return s or None


def collecter(octets=None):
    from commun import norm
    r = Recolte()
    P = json.loads(octets or telecharger(URL))['publications']
    if octets is None and len(P) < 3000:
        raise ValueError(f'Volume anormal : {len(P)} inscrits')
    dico, activites, exclus = {}, {}, 0
    code = lambda genre, s: dico.setdefault(genre, {}).setdefault(propre(s), len(dico[genre]))
    for p in P:
        cat = propre((p.get('categorieOrganisation') or {}).get('label'))
        oid = ident(p)
        if norm(cat) in PERSONNES or not oid:
            exclus += 1
            continue
        secteurs = [propre(s['label']) for s in (p.get('activites') or {}).get('listSecteursActivites') or []]
        exercices, faits = [], []
        for e in p.get('exercices') or []:
            e = e.get('publicationCourante') or {}
            A = e.get('activites') or []
            if e.get('montantDepense') or A or e.get('noActivite') or e.get('defautDeclaration'):
                exercices.append([iso(e.get('dateDebut')), iso(e.get('dateFin')), tranche(e.get('montantDepense')), plancher(e.get('montantDepense')), e.get('nombreSalaries'), len(A) or e.get('nombreActivite') or 0,
                                  tranche(e.get('chiffreAffaires')), 1 if e.get('defautDeclaration') else 0])
            for a in A:
                a = a.get('publicationCourante') or {}
                act = a.get('actionsRepresentationInteret') or []
                uni = lambda cle, genre: sorted({code(genre, v) for x in act for v in x.get(cle) or []})
                faits.append([(iso(e.get('dateFin')) or '')[:4], propre(a.get('objet')), sorted(code('domaines', d) for d in a.get('domainesIntervention') or []),
                              uni('reponsablesPublics', 'publics'), uni('decisionsConcernees', 'decisions'), uni('actionsMenees', 'actions'),
                              sorted({propre(t) for x in act for t in x.get('tiers') or [] if not propre(t).endswith('(en propre)')})])
        faits.sort(key=lambda x: (x[0], x[1]), reverse=True)
        exercices.sort(key=lambda x: x[0] or '', reverse=True)
        nom = propre(p.get('nomUsageHatvp') or p.get('nomUsage') or p['denomination'])
        cesse = iso(p.get('dateCessation'))
        r.fiche(oid, 'representant', nom, s=cat.replace(' (autre que cabinet d’avocats et société de conseil)', ''), al=[x for x in {propre(p['denomination']), propre(p.get('sigleHatvp')), propre(p.get('ancienNomHatvp'))} if x and x != nom],
                ville=propre(p.get('ville')).title() or None, secteurs=secteurs, inscrit=iso(p.get('datePremierePublication')), cesse=cesse, exercices=exercices, nact=len(faits),
                liens=[['Fiche HATVP', f"https://www.hatvp.fr/fiche-organisation/?organisation={p.get('identifiantNational')}"]] + ([['Site officiel', site(p.get('lienSiteWeb'))]] if site(p.get('lienSiteWeb')) else []))
        if faits:
            activites[oid] = faits
        for c in p.get('clients') or []:
            if (cid := ident(c)) and cid != oid:
                r.fiche(cid, r.fiches.get(cid, {}).get('t', 'organisation'), r.fiches.get(cid, {}).get('n') or c['denomination'])
                r.relation(oid, 'client', cid, iso(c.get('dateAjout')), iso(c.get('dateDesactivation')), 'Ancien client' if c.get('ancienClient') else None)
        for c in p.get('affiliations') or []:
            if (cid := ident(c)) and cid != oid:
                r.fiche(cid, r.fiches.get(cid, {}).get('t', 'organisation'), r.fiches.get(cid, {}).get('n') or c['denomination'])
                r.relation(oid, 'membre', cid, None, iso(c.get('dateCessation')))
    # une organisation vue d'abord comme cliente puis inscrite garde son statut d'inscrite
    for oid in activites:
        r.fiches[oid]['t'] = 'representant'
    r.notes.append(f'{exclus} inscrits exerçant en leur nom propre ne sont pas repris (personnes physiques).')
    r.annexes['activites'] = activites
    r.annexes['dico'] = {k: list(v) for k, v in dico.items()}
    return r
