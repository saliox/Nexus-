"""Amendements de l'Assemblée (17e et 16e législatures) : nombre par député, sort, et organisations que le député cite lui-même comme origine du texte.
Beaucoup d'exposés disent « travaillé avec la FNSEA » ou « issu d'une proposition de la CFDT ». Nexus relève cette phrase, mot pour mot. Il ne devine jamais une origine qui n'est pas écrite."""
import io, json, re, tempfile, zipfile
from collections import Counter, defaultdict
from hashlib import blake2b
from html import unescape

from commun import Recolte, norm, propre, sans_contact, telecharger

B = 'https://data.assemblee-nationale.fr/static/openData/repository/'
SOURCE = {'titre': 'Amendements déposés à l’Assemblée', 'editeur': 'Assemblée nationale', 'licence': 'Licence Ouverte', 'url': 'https://data.assemblee-nationale.fr/travaux-parlementaires/amendements/tous-les-amendements', 'frequence': 'quotidienne'}
VERSION = 'v3'
AVEC = r"(?:(?:en[ ])?(?:étroite[ ])?(?:collaboration|lien|concertation|partenariat|coopération|coordination)(?:[ ]étroite)?[ ])?avec"
DECLIC = re.compile(rf"""\b(?:travaillée?s?[ ]{AVEC}
    |(?:co-?)?(?:rédigé|élaboré|construit|écrit|préparé|conçu|discuté)e?s?[ ]{AVEC}
    |(?:proposé|suggéré|inspiré|soutenu|porté|transmis|demandé|rédigé|formulé|préconisé|recommandé)e?s?[ ]par
    |issue?s?[ ](?:(?:directement|notamment|en[ ]partie|entre[ ]autres)[ ])?(?:d['’]une|de[ ]la|des|de|du|d['’])[ ]?(?:propositions?|demandes?|suggestions?|échanges?|travaux|travail|recommandations?|contributions?|réflexions?|concertations?)[ ](?:des\b|du\b|de\b|d['’]|avec|formulée?s?[ ]par|portée?s?[ ]par|faite?s?[ ]par)
    |s['’]inspire(?:[ ](?:directement|largement|notamment))?[ ](?:d['’]une|de[ ]la|des|d['’]un)[ ](?:propositions?|recommandations?|demandes?|travaux|travail)[ ](?:des\b|du\b|de\b|d['’])
    |(?:repris|reprise|reprend)[ ](?:une|la|les)?[ ]?propositions?[ ](?:des\b|du\b|de\b|d['’])
    |à[ ]la[ ]demande[ ](?:des\b|du\b|de\b|d['’])
    |sur[ ](?:une[ ]|la[ ])?(?:proposition|suggestion|recommandation)[ ](?:des\b|du\b|de\b|d['’])
    |(?:déposé[ ]|fait[ ]|construit[ ])?en[ ](?:étroite[ ])?(?:lien|collaboration|concertation|partenariat|coordination)[ ]avec)[ ]?(?P<o>.{{2,240}})""", re.X | re.I)
SUJET = re.compile(r'\b(?:amendement|sous-amendement|proposition d.amendement|présente rédaction|cette rédaction)\b', re.I)
DET = r"^(?:(?:la|le|les|l|nos|notre|mes|mon|ses|une|un|plusieurs|certains|certaines|de nombreux|de nombreuses|des|de|d) )*"
INSTITUTION = re.compile(DET + r'(?:m|mm|mme|mmes|monsieur|madame|dr|docteur|professeur|groupes(?= )|groupe(?! (?:la poste|vyv|sos|agricole|adp))|delegation|deputes?|deputees?|collegues?|co ?rapporteure?s?|rapporteure?s?|gouvernement|ministere|ministre|senat|senateurs?|senatrices?|commission|president|presidente|administration|services|conseil d etat|conseil constitutionnel|cour des comptes|parlementaires?|assemblee|auteurs?|amendement|article|dispositions?|present|presente|texte|projet|proposition|loi|directive|rapport|mission|premier ministre|(?:jeunes )?(?:socialistes?|insoumis|ecologistes?|republicains?|communistes?|centristes?)|parti|nouveau front populaire|france insoumise)\b')
GENERIQUE = re.compile(DET + r'(?:autorites?|elus?|collectivites?|acteurs?|professionnels?|associations?|syndicats?|organisations?|representants?|partenaires?|entreprises?|citoyens?|maires?|experts?|juristes?|habitants?|personnes?|familles?|usagers?|filieres?|ong|collectifs?|federations?)\b')
net = lambda h: propre(unescape(unescape(re.sub(r'<[^>]+>', ' ', h or ''))).replace('\xa0', ' ').replace('\u202f', ' '))


def nul(x): return None if isinstance(x, dict) else x


def origine(expose):
    """[phrase exacte, ce qui suit le déclic] pour chaque phrase où l'auteur dit avec qui l'amendement a été écrit."""
    out = []
    for p in re.split(r'(?<=[.!?…])\s+(?=[A-ZÀÂÉÈÊÎÔÛ«])', expose):
        if not SUJET.search(p): continue
        m = DECLIC.search(p)
        if not m or not SUJET.search(p[:m.start()][-170:] or p[:40]): continue
        o = re.split(r"\s(?:afin|vise|visent|propose|proposent|permet|prévoit|tend|a pour|ont pour|pour (?:que|éviter|garantir)|dans (?:le cadre|son|sa|ses|leurs?|une?)|lors d|dont l|qui (?:vise|propose|permet))\b", m['o'], maxsplit=1)[0].strip(' ,;:.«»"'); o = re.sub(r'\s(?:et|ou|à)$', '', o)
        if INSTITUTION.match(norm(o)): continue
        if not re.search(r'[A-ZÀÉÈ]', o if not GENERIQUE.match(norm(o)) else o.split(' ', 1)[-1]): continue  # « des associations de terrain » ne nomme personne
        out.append([sans_contact(p)[:420], sans_contact(o)[:200]])
    return out


def lire(chemin, titres):
    z = zipfile.ZipFile(chemin); D, L, I, n = defaultdict(lambda: [0, 0, 0]), [], {}, 0
    for nom in z.namelist():
        if not nom.endswith('.json'): continue
        try: a = json.loads(z.read(nom))['amendement']
        except (KeyError, ValueError): continue
        n += 1; au = (a.get('signataires') or {}).get('auteur') or {}; qui = nul(au.get('acteurRef')); grp = nul(au.get('groupePolitiqueRef')); cv = a.get('cycleDeVie') or {}
        ed = cv.get('etatDesTraitements') or {}; sort = nul(cv.get('sort')) or propre(nul((ed.get('sousEtat') or {}).get('libelle'))) or propre(nul((ed.get('etat') or {}).get('libelle')))
        depute = au.get('typeAuteur') == 'Député' and qui
        if depute: x = D[qui]; x[0] += 1; x[1] += sort == 'Adopté'
        c = ((a.get('corps') or {}).get('contenuAuteur') or {}); ex = nul(c.get('exposeSommaire')) or ''; di = nul(c.get('dispositif')) or ''
        if not depute: continue
        ident = a.get('identification') or {}; doss = nom.split('/')[1] if nom.count('/') > 1 else ''
        div = ((a.get('pointeurFragmentTexte') or {}).get('division') or {}); m = re.search(r'/textes/([0-9]{4}[A-Z]?)\.', str(nul(div.get('urlDivisionTexteVise')) or '')); code = m[1] if m else (re.search(r'BT?[CAS]?(\d{4})', str(nul(a.get('texteLegislatifRef')) or '')) or [0, ''])[1]
        fiche = [a['uid'], (nul(cv.get('dateDepot')) or '')[:10], qui, grp, doss, propre(nul(div.get('articleDesignationCourte')))[:40], sort, code, propre(nul(ident.get('prefixeOrganeExamen'))), propre(nul(ident.get('numeroLong')))]
        t = norm(net(di))
        if len(t) > 220:
            h = blake2b(t.encode(), digest_size=8).hexdigest(); I.setdefault(h, []).append([qui, grp, sort, a['uid'], doss, fiche[5], fiche[7], fiche[8], fiche[9], fiche[1]])
        if re.search(r'avec|par |propos|inspir|demande|suggest', ex, re.I) and (O := origine(net(ex))): L.append(fiche + [O[0][0], [o[1] for o in O]]); D[qui][2] += 1
    # le même texte, déposé par au moins trois groupes différents
    S = []
    for h, X in I.items():
        G = Counter({(x[0]): x[1] for x in X}.values())
        if len([g for g in G if g]) >= 3: S.append([h, len({x[0] for x in X}), G.most_common(), X[0][3:], Counter(x[2] for x in X).most_common(4), sorted({x[0] for x in X})])
    S.sort(key=lambda s: (-len(s[2]), -s[1])); vus = {l[4] for l in L} | {s[3][1] for s in S[:400]}
    return {'n': n, 'deputes': {k: v for k, v in sorted(D.items())}, 'origines': L, 'identiques': S[:400], 'dossiers': {d: titres[d] for d in vus if d in titres}}


def dossiers(leg):
    try:
        z = zipfile.ZipFile(io.BytesIO(telecharger(f'{B}{leg}/loi/dossiers_legislatifs/Dossiers_Legislatifs.json.zip'))); T = {}
        for n in z.namelist():
            if 'dossierParlementaire' in n and n.endswith('.json'):
                d = json.loads(z.read(n)).get('dossierParlementaire') or {}; T[d.get('uid')] = propre((d.get('titreDossier') or {}).get('titre'))[:200]
        return T
    except Exception as e: print('dossiers législatifs', leg, type(e).__name__, e); return {}


def collecter(cache=None):
    r, cache = Recolte(), {k: v for k, v in (cache or {}).items() if k.endswith(VERSION)}
    for leg in ('17', '16'):
        k = f'{leg}-{VERSION}'
        if leg == '16' and k in cache: continue
        try:
            with tempfile.TemporaryFile() as f: f.write(telecharger(f'{B}{leg}/loi/amendements_div_legis/Amendements.json.zip', essais=4)); f.seek(0); cache[k] = lire(f, dossiers(leg))
        except Exception as e:
            if leg == '17' and k not in cache: raise
            r.notes.append(f'{leg}e législature non lue : {type(e).__name__} {str(e)[:120]}')
    if cache[f'17-{VERSION}']['n'] < 100000: raise ValueError(f"Volume anormal : {cache[f'17-{VERSION}']['n']}")
    r.annexes['cache'] = cache; r.notes.append('Amendements lus : ' + ', '.join(f"{k[:2]}e législature {v['n']}, dont {len(v['origines'])} qui nomment leur origine" for k, v in sorted(cache.items(), reverse=True)))
    return r
