"""Avis de la CADA : quand une administration refuse de communiquer un document, ce qu'en a dit la commission. Les noms des demandeurs sont déjà effacés par la CADA."""
import csv, io, json, re
from collections import Counter, defaultdict

from commun import Recolte, norm, propre, sans_contact, telecharger, texte

JEU = 'https://www.data.gouv.fr/api/1/datasets/avis-et-conseils-de-la-cada/'
SOURCE = {'titre': 'Avis et conseils de la CADA', 'editeur': 'Commission d’accès aux documents administratifs', 'licence': 'Licence Ouverte', 'url': 'https://www.data.gouv.fr/datasets/avis-et-conseils-de-la-cada', 'frequence': 'plusieurs fois par an'}
VERSION, GARDES = 1, 15
SUITE = re.compile(r'(?:demande (?:tendant à la )?(?:de |d’|d\')(?:communication|copie|consultation|publication|mise en ligne|transmission)[^.:]{0,60}?|demande de [^.:]{0,80}?)(?:, [^,:]{0,160},)? ?((?:de |du |des |d’|d\'|par |sur |relatif|copie|les |la |le |l\').*)', re.S)


# un dossier médical, une carrière ou une sanction peuvent désigner quelqu'un, même sans nom : l'objet n'est pas repris
PERSO = re.compile(r"m[ée]dica|disciplin|dossier (?:administratif|personnel|individuel|professionnel|scolaire|social)|\b(?:le|la|les) concernant|\b(?:sa|son|ses|leur|leurs) (?:client|m[èe]re|p[èe]re|fil|[ée]pou|enfant|conjoint|fr[èe]re|s[œo]|mari|dossier|carri|situation|demande|notation|contrat|permis|agent|affectation|recrutement|arr[êe]t|avancement|r[ée]mun[ée]ration|propri|domicile|appartement|habitation|naturalisation|titre de s[ée]jour)|d[ée]c[èe]s|d[ée]c[ée]d|l.int[ée]ress[ée]|naturalisation|allocat|harc[èe]lement|entretien|[ée]valuation (?:annuelle|professionnelle)|enqu[êe]te administrative|plainte|signalement|main courante|bulletins? de (?:paie|salaire)|cadastr.{0,40}(?:sa|son|ses) |hospitalis|patient|d[ée]tenu|incarc[ée]r|copies? d.examen|concours|notes? obtenue", re.I)


def objet(t):
    """Ce qui était demandé, tiré de la première phrase de l'avis."""
    d = t.split('\n\n')[0]; k = d.find('demande')
    m = SUITE.search(d[max(0, k - 5):]) if k > 0 else None; o = propre(m[1] if m else d[k:] if k > 0 else d)
    o = re.sub(r'^.{0,160}?documents? suivants?[^:]{0,220}: ?', '', o); o = re.sub(r'^1 ?[)°.] ?', '', o); o = re.sub(r'\bX+(?: X+)*\b', '…', sans_contact(o))
    o = re.sub(r"^(?:de |du |des |d'|d’)?(?:la |l'|l’)?(?:copie|communication) (?=(?:de|du|des|d)\b)", '', o); o = o[:1].upper() + o[1:]
    if 'série de demandes' in d[:1200]: return 'Demande groupée, envoyée à plusieurs administrations à la fois.'
    if PERSO.search(d) or re.match(r'Demande (?:d.avis|dont|cit|vis)', o): return ''
    o = re.sub(r"^Par [^,]{3,90}, (?=d)", '', o); o = re.sub(r"^S['’]agissant (?=d)", '', o)
    for a, b in ((r"^De l['’] ?", 'L’'), (r'^De la ', 'La '), (r'^Du ', 'Le '), (r"^D['’](?=une? )", ''), (r'^De (?=[a-zé]+s )', 'Des ')): o = re.sub(a, b, o, flags=re.I)
    o = o[:1].upper() + o[1:]
    return (o[:230].rsplit(' ', 1)[0] + '…') if len(o) > 240 else o.rstrip(' ;:,')


def sens(s):
    """f : la commission donne raison au demandeur. p : en partie. d : elle donne raison à l'administration. o : sans objet, souvent parce que le document a été donné entre-temps. i : la commission ne peut pas répondre."""
    K = {x.split('/')[0].strip().lower() for x in re.split(r', ?', s)}; fav, defav = 'favorable' in K, 'défavorable' in K
    return 'p' if fav and defav else 'f' if fav else 'd' if defav else 'o' if 'sans objet' in K else 'i'


def lire(t):
    csv.field_size_limit(10**8); A, vus = defaultdict(lambda: {'n': Counter(), 'c': Counter(), 'L': []}), set(); ans, themes = defaultdict(Counter), defaultdict(Counter)
    for x in csv.DictReader(io.StringIO(t)):
        if 'Sens et motivation' not in x: raise ValueError(f'Colonnes disparues : {list(x)[:12]}')
        nom, num = propre(x['Administration']), x['Numéro de dossier']
        if x['Type'] != 'Avis' or not nom or re.match(r'X+\b', nom) or num in vus: continue
        vus.add(num); j, m, a = (x['Séance'].split('/') + ['', ''])[:3]; k = sens(x['Sens et motivation']); th = propre(x['Thème et sous thème'].split('/')[0].split(',')[0]).capitalize()
        c = A[re.sub(r'^(mairie|commune) (?=d)', 'commune ', norm(nom))]; c['n'][nom] += 1; c['c'][k] += 1; c['L'].append([f'{a}-{m}-{j}', num, k, objet(x['Avis'])]); ans[a][k] += 1; themes[th][k] += 1
    for c in A.values(): c['L'] = sorted(c['L'], reverse=True)[:GARDES]
    return {'n': len(vus), 'A': {k: [c['n'].most_common(1)[0][0], dict(c['c']), c['L']] for k, c in sorted(A.items())}, 'ans': {k: dict(v) for k, v in sorted(ans.items())}, 'themes': {k: dict(v) for k, v in themes.items() if sum(v.values()) > 50}}


def collecter(cache=None):
    r = Recolte(); d = json.loads(texte(telecharger(JEU))); u = next(x['url'] for x in d['resources'] if 'consolid' in x['title'].lower())
    if not cache or cache.get('version') != VERSION or cache['url'] != u:
        X = lire(texte(telecharger(u, delai=400)))
        if X['n'] < 50000: raise ValueError(f"{X['n']} avis")
        cache = {'version': VERSION, 'url': u, **X}
    r.annexes['cache'] = cache; r.notes.append(f"{cache['n']} avis, {len(cache['A'])} administrations")
    return r
