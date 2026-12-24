"""Lobbying à Bruxelles : organisations dont le siège est en France dans le registre européen de transparence, et leurs réunions déclarées avec la Commission. Adresses, téléphones et noms de personnes ne sont pas repris."""
import re, tempfile
from collections import defaultdict
from xml.etree.ElementTree import iterparse

from commun import Recolte, propre, telecharger

REGISTRE = 'https://transparency-register.europa.eu/odplastorganisationxml_en'
REUNIONS = 'https://ec.europa.eu/transparency-initiative/meetings/data/meetings/dataxml?name='
SOURCE = {'titre': 'Registre européen de transparence et réunions de la Commission européenne', 'editeur': 'Parlement européen, Conseil et Commission européenne', 'licence': 'CC BY 4.0', 'url': 'https://transparency-register.europa.eu/', 'frequence': 'quotidienne'}
FICHIERS = ('meetingscommissionrepresentatives1924', 'meetingscommissionrepresentatives2429', 'meetingsdirectorgenerals')


def propre_xml(b):
    """Le registre contient des caractères interdits en XML (&#1; et semblables) : ils sont remplacés par une espace."""
    code = lambda m: int(m[1][1:], 16) if m[1][:1] in b'xX' else int(m[1])
    b = re.sub(rb'&#([xX][0-9a-fA-F]+|\d+);', lambda m: m[0] if (c := code(m)) in (9, 10, 13) or 32 <= c < 0xD800 or 0xE000 <= c < 0xFFFE or 0x10000 <= c < 0x110000 else b' ', b)
    return b.translate(None, bytes(c for c in range(32) if c not in (9, 10, 13)))


def elements(octets, balise):
    with tempfile.TemporaryFile() as f:
        f.write(propre_xml(octets)); f.seek(0); racine = None
        for ev, e in iterparse(f, ('start', 'end')):
            if racine is None: racine = e
            if ev == 'end' and e.tag == balise: yield e; e.clear()


def txt(e, *chemins): return next((propre(x.text) for c in chemins if (x := e.find(c)) is not None and x.text and x.text.strip()), None)
def nombre(s):
    try: return float(s)
    except (TypeError, ValueError): return None


def organisation(e):
    f = e.find('financialData/closedYear'); c = None
    if f is not None:
        a, b, x = (nombre(txt(f, p)) for p in ('costs/range/min', 'costs/range/max', 'costs/cost')); c = [round(a), round(b) if b else None] if a is not None else [round(x), round(x)] if x is not None else None
    return [txt(e, 'name/originalName'), txt(e, 'acronym'), txt(e, 'registrationCategory'), txt(e, 'headOffice/city'), (txt(e, 'registrationDate') or '')[:10], c, (txt(f, 'endDate') or '')[:4] if f is not None else None, nombre(txt(e, 'members/membersFTE', 'members/membersFte')), nombre(txt(e, 'EPAccreditedNumber', 'members/EPAccreditedNumber')), txt(e, 'webSiteURL')]


def collecter():
    r = Recolte(); O, tous = {}, 0
    for e in elements(telecharger(REGISTRE, delai=230), 'interestRepresentative'):
        tous += 1
        if (txt(e, 'headOffice/country') or '').upper() == 'FRANCE' and (i := txt(e, 'identificationCode')): O[i] = organisation(e)
    if tous < 10000 or len(O) < 900: raise ValueError(f'Volume anormal : {tous} inscrits, {len(O)} en France')
    M, total, cab = defaultdict(list), 0, defaultdict(lambda: defaultdict(int))
    for n in FICHIERS:
        for e in elements(telecharger(REUNIONS + n), 'meeting'):
            total += 1; qui, quand = txt(e, 'cabinet', 'dgname') or '', (txt(e, 'date') or '')[:10]; sujet = (txt(e, 'subject') or '')[:220]
            E = {x.findtext('id'): propre(x.findtext('name')) for x in e.iterfind('entities/entity') if x.findtext('id')}
            for i in E:
                if i in O: M[i].append([quand, qui, sujet])
            if m := re.search(r'Breton|Séjourné|Sejourne', qui):  # commissaires français : toutes les organisations reçues, françaises ou non
                for i, nom in E.items(): cab[m[0].replace('Sejourne', 'Séjourné')][nom] += 1
    if total < 20000: raise ValueError(f'Volume anormal : {total} réunions')
    r.annexes.update(organisations=dict(sorted(O.items())), reunions={i: sorted(L, reverse=True) for i, L in sorted(M.items())}, commissaires={c: sorted(D.items(), key=lambda x: (-x[1], x[0])) for c, D in cab.items()}, totaux=[tous, total])
    r.notes.append(f"{tous} inscrits dont {len(O)} avec un siège en France ; {total} réunions de la Commission, dont {sum(map(len, M.values()))} avec eux")
    return r
