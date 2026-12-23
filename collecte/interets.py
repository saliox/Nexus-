"""HATVP : contenu des déclarations d'intérêts. Sociétés détenues, fonctions dirigeantes, activités et revenus déclarés.

Jamais repris : les déclarations de patrimoine (types DSP), le conjoint, les collaborateurs, les commentaires libres, les sociétés civiles (biens privés, familiaux),
et les engagements qui diraient une religion, un syndicat ou une orientation (article 9 du RGPD)."""
import io, re
import xml.etree.ElementTree as ET
from datetime import date

from commun import Recolte, iso, norm, propre, sans_contact, telecharger, titre_nom

URL = 'https://www.hatvp.fr/livraison/merge/declarations.xml'
SOURCE = {'titre': 'Contenu des déclarations d’intérêts', 'editeur': 'Haute Autorité pour la transparence de la vie publique', 'licence': 'Licence Ouverte 2.0', 'url': 'https://www.hatvp.fr/open-data/', 'frequence': 'quotidienne'}
MASQUE = 'Données non publiées'
CIVILES = re.compile(r'\b(sci|scpi|gfa|gfr|gfv|gaec|sccv|indivision|sc|scea|earl|societes? civiles?|groupements? (?:foncier|forestier)s?)\b')
RIEN = re.compile(r'^(neant|aucune?s?|sans objet|rien|non|nc|na|n a|x|0|sans)?$')
SENSIBLE = re.compile(r'eglise|paroiss|dioces|\bcult(e|uel|es)\b|mosque|synagog|islam|musulm|\bjuif|\bjuive|israelite|chretien|cathol|protestant|evangeli|bouddh|temple|macon|\bloge\b|grand orient|grande loge|\bsyndical|\bcgt\b|\bcfdt\b|\bcftc\b|\bcfe\b|\bunsa\b|\bfsu\b|solidaires|force ouvriere|\bfnsea\b|lgbt|homosex|scouts? (et guides )?de france')
net = lambda s: '' if not s or MASQUE in s and not s.replace(f'[{MASQUE}]', '').strip() else sans_contact(s.replace(f'[{MASQUE}]', ''))[:180]


def nombre(s):
    s = re.sub(r'[^\d,.]', '', s or '').replace(',', '.')
    try: return round(float(s)) if s.count('.') < 2 and s else None
    except ValueError: return None


def mois(s):
    m = re.match(r'(\d{2})/(\d{4})$', (s or '').strip()); return f'{m[2]}-{m[1]}' if m and 1900 < int(m[2]) < 2100 else None


def sommes(e):
    """[[année, montant]], brut ou net tel que déclaré."""
    L = [[a, v] for x in e.findall('remuneration/montant/montant') if (a := propre(x.findtext('annee'))) and (v := nombre(x.findtext('montant'))) is not None]
    return [sorted(L), (propre(e.findtext('remuneration/brutNet')) or '')[:4]] if any(v for _, v in L) else None


def lire(d):
    """Une déclaration d'intérêts, réduite à ce qui est publié. None si ce n'en est pas une."""
    if not (d.findtext('general/typeDeclaration/id') or '').startswith('DI'): return None
    t = lambda c: propre(d.findtext('general/' + c)); depot = iso((d.findtext('dateDepot') or '')[:10])
    items = lambda cle: [x for x in d.findall(f'{cle}/items/items') if (x.findtext('motif/id') or '') != 'SUPPRESSION']
    pf = []
    for x in items('participationFinanciereDto'):
        n = net(x.findtext('nomSociete')); k = norm(n)
        if RIEN.match(k) or CIVILES.search(k): continue
        pf.append([n, nombre(x.findtext('evaluation')), net(x.findtext('capitalDetenu'))[:12] or None, nombre(x.findtext('nombreParts'))])
    def emplois(cle, nom, quoi):
        out = []
        for x in items(cle):
            n, q = net(x.findtext(nom)), net(x.findtext(quoi)); k = norm(n + ' ' + q)
            if RIEN.match(norm(n)) and RIEN.match(norm(q)) or CIVILES.search(norm(n)) or SENSIBLE.search(k): continue
            out.append([n, q, mois(x.findtext('dateDebut')), mois(x.findtext('dateFin')), sommes(x)])
        return sorted(out, key=lambda y: y[3] or '9', reverse=True)
    r = {'nom': t('declarant/nom'), 'prenom': titre_nom(t('declarant/prenom')), 'naiss': iso(t('declarant/dateNaissance')), 'cat': t('qualiteMandat/codCategorieMandat'), 'type': t('qualiteMandat/typeMandat'), 'organe': t('organe/labelOrgane'), 'qualite': t('qualiteDeclarant')[:160], 'depot': depot,
         'pf': sorted(pf, key=lambda y: -(y[1] or 0)), 'dir': emplois('participationDirigeantDto', 'nomSociete', 'activite'), 'pro': emplois('activProfCinqDerniereDto', 'employeur', 'description'), 'cons': emplois('activConsultantDto', 'nomEmployeur', 'description'), 'man': emplois('mandatElectifDto', 'descriptionMandat', 'x')}
    b = [[n, net(x.findtext('descriptionActivite'))] for x in items('fonctionBenevoleDto') if not RIEN.match(norm(n := net(x.findtext('nomStructure')))) and not SENSIBLE.search(norm(n + ' ' + (x.findtext('descriptionActivite') or '')))]
    return {**r, 'ben': b}


def collecter(octets=None):
    r, D, n, exclues = Recolte(), {}, 0, 0
    for _, e in ET.iterparse(io.BytesIO(octets or telecharger(URL))):
        if e.tag != 'declaration': continue
        x = lire(e); e.clear()
        if not x or not x['naiss'] or not x['depot']: exclues += 1; continue
        n += 1; cle = f"{norm(x['prenom'] + ' ' + x['nom'])}|{x['naiss']}"
        D.setdefault(cle, []).append(x)
    if not octets and n < 4000: raise ValueError(f'Volume anormal : {n} déclarations')
    # la plus récente par personne ; les précédentes ne sont pas empilées
    r.annexes['interets'] = {k: max(L, key=lambda x: x['depot']) for k, L in sorted(D.items())}
    r.notes.append(f"{n} déclarations d’intérêts lues, {len(D)} personnes. {exclues} déclarations écartées, dont toutes celles de patrimoine. Non repris : conjoints, collaborateurs, sociétés civiles, engagements religieux ou syndicaux.")
    return r
