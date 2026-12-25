"""Nominations publiées au Journal officiel : membres des cabinets ministériels et personnes nommées par décret à un poste public. Tout vient du texte publié, avec son lien.
La base complète (1,75 Go) a été lue une fois, le 25 décembre 2026. Depuis, seuls les fichiers du jour sont lus et ajoutés aux fichiers publiés."""
import io, json, re, zlib
from html import unescape
from pathlib import Path

from commun import Recolte, propre, telecharger, texte

BASE = 'https://echanges.dila.gouv.fr/OPENDATA/JORF/'
SOURCE = {'titre': 'Journal officiel, nominations par décret et cabinets ministériels', 'editeur': 'Direction de l’information légale et administrative', 'licence': 'Licence Ouverte 2.0', 'url': BASE, 'frequence': 'quotidienne'}
PUBLIE = Path(__file__).resolve().parents[1] / 'donnees'
VERSION, DEPUIS, MINI = 1, '2012-05-15', 3000
CABINET = re.compile(r"^Arrêté\b.*(?:nomination|cessation|fin de fonctions?|fin aux fonctions).{0,60}\bcabinets?\b", re.I | re.S)
DECRET = re.compile(r'^Décret\b.*?portant (?:nomination|cessation de fonctions et nomination|renouvellement)', re.S)
# mesures de carrière sans enjeu de décision (grades, corps, enseignants, juges, armée), et mandats donnés au titre d'un syndicat
ECARTES = re.compile(r'titularisation|dans le corps|au grade|élèves?\b|officiers?\b|généraux|général de|armée|réserve|promotion|magistrature|magistrats?\b|légion|mérite|professeurs?|maîtres? de conférences|détachement|intégration|recours|notaire|huissier|greffier|sapeurs|gendarmerie|naturalisation|affectation|enseignements? supérieurs?|tribunaux administratifs|Conseil commun de la fonction publique|prud.hom|mines-télécom', re.I)
SYNDICAT = re.compile(r'organisations? syndicales?|représentante?s? des (?:salariés|personnels)|proposition de la (?:CGT|CFDT|CFTC|FO|CFE)', re.I)
PIECE = r"(?:[A-ZÀ-Ý]\.(?=\s?[A-ZÀ-Ý])|[A-ZÀ-Ý][\w'’\-]*|d['’]\s?[A-ZÀ-Ý][\w'’\-]*|de|du|des|la|le|van|von|el|ben|\([A-ZÀ-Ý][^)\d]{1,40}\))"
NOM = rf"({PIECE}(?:\s+{PIECE}){{1,6}})"
PERSONNE = re.compile(r'\b(M\.|Mme|Mlle|MM\.|Mmes)\s+' + NOM)
ACTE = r"\b(?:est|sont) (?:nommée?s?|renouvelée?s?|reconduite?s?|désignée?s?)\b"
FIN = re.compile(r"fin(?:,[^,]{0,60},)? (?:aux|de) fonctions|\bcess(?:e|ent|ation)\b", re.I)
SUITE = r",?\s*(?:à compter d|à compte du|en remplacement|appelée?s? à|sur sa demande|sur proposition|admise? à|dont le mandat|pour (?:la durée restant|une durée|un mandat))|\s*Le (?:Premier|présent)\b|\s*La (?:Première|ministre)\b|\s*(?:\d°|[IVX]+\s?\.) "
clair = lambda s: propre(unescape(re.sub(r'\s+', ' ', re.sub('<[^>]+>', ' ', re.sub(r'<br ?/?>', ' ', s)))))


def cles(s):
    """(date de publication, titre, identifiant) d'un article du Journal officiel."""
    t = re.search(r'<TITRE_TXT[^>]*>([^<]*)', s); d = re.search(r'date_publi="([^"]+)"', s); c = re.search(r'<TEXTE cid="([^"]+)"', s)
    return (d[1] if d else ''), (clair(t[1]) if t else ''), (c[1] if c else '')


def nom_simple(n):
    """« GRANSEIGNE (Stéphane) » et « Stéphane GRANSEIGNE » donnent la même écriture."""
    m = re.match(r'(.+?)\s*\(([^)]+)\)$', n.strip()); n = f"{m[2].split(',')[0]} {m[1]}" if m else n
    bas = lambda y: y[:1].upper() + y[1:].lower() if y.isupper() else y
    return re.sub(r'(?<=\w)\s+(?:de|du|des|la|le)$', '', ' '.join('-'.join("'".join(bas(z) for z in y.replace('’', "'").split("'")) for y in x.split('-')) for x in n.split()))


def du_cabinet(t):
    m = re.search(r"\bcabinets?\b\s*(.*)$", t, re.I); x = re.sub(r'\s*\((?:rectificatif|suite)[^)]*\)|\s*\bNOR\b.*$', '', m[1]) if m else ''; return f'Cabinet {x}'.strip(' .,')


def fonction(f):
    f = re.sub(r"^[\s,]*(?:à (?:compter|partir) (?:du \d+\s?(?:er)? \S+ \d{4}|de la même date|de cette date)|à la même date|à sa demande)\s*,?", '', f)  # « est nommé, à compter du 3 janvier 2013, directeur »
    f = re.split(rf"\s*(?:[;.](?:\s|$)|\s-\s|\bau cabinet\b|\bArt\.|{SUITE})", f)[0].strip(' ,:;-')
    f = re.sub(r"^(?:est |sont )?(?:nommée?s?|en qualité de|en tant que|aux fonctions de)\s*", '', f); f = re.sub(r'\b((?:chef|cheffe|directeur|directrice)(?: adjointe?)? (?:de|du) cabinet)\b.*', r'\1', f, flags=re.I)
    return f[:170].strip(' ,:;-')


def cabinet(titre, corps):
    """[[+1 ou -1, nom, fonction]…] pour un arrêté de cabinet. La fonction est écrite avant ou après le nom selon les ministères."""
    out, corps, titre_commun = [], re.sub(r"\s*(?:Article \d+ )?Le présent arrêté (?:sera publié|entre|prend).*$", '', corps), ''; M = list(PERSONNE.finditer(corps))
    qualite = re.compile(r'en qualité d(?:e |.)(.{4,200})')
    for i, m in enumerate(M):
        avant, suite = corps[M[i - 1].end() if i else 0:m.start()], corps[m.end():M[i + 1].start() if i + 1 < len(M) else len(corps)]; phrase = re.split(r'\.\s', suite)[0]
        if re.search(r"(?:en remplacement|succède|auprès) d(?:e|u)\s*$", avant): continue  # la personne remplacée n'est pas nommée par ce texte
        if t := re.search(r"\bSont nommée?s\s+(?!au cabinet)([^:]{4,300}?)\s*:", avant, re.I): titre_commun = fonction(t[1])
        elif re.search(ACTE + r'|\bSont nommée?s|mis fin', avant, re.I): titre_commun = ''
        F = [x.start() for x in FIN.finditer(corps[:m.start()])]; N = [x.start() for x in re.finditer(ACTE + r'|\bSont nommés?', corps[:m.start()], re.I)]
        fin = bool(FIN.search(phrase)) or (not re.search(ACTE, phrase) and max(F, default=-1) > max(N, default=-1)) or (not F and not N and 'cessation' in titre.lower() and 'nomination' not in titre.lower())
        g = re.search(r'fonctions? (?:de |d.|en qualité de )(.{3,600}?),?\s*exercées?\b[^.;]{0,300}?\bpar\s*$', avant) or re.search(r'fonctions? de ([^.;,]{3,60}?) (?:de|exercées par)\s*$', avant) or re.search(r'(?:^|[:.;]\s+)((?:Direct|Chef|Conseill|Attach|Charg|Respons|Porte|Adjoint|Secrétaire)[^:.;]{3,200}?)\s*$', avant) or re.search(r'[Ee]n qualité de ([^:.;]{3,200}?)\s*:?\s*$', avant) or (not suite.lstrip().startswith(',') and re.search(r'(?:^|[:.;]\s+)([^:.;]{3,170}?)\s*:\s*$', avant)) or None
        f = fonction(g[1]) if g and not re.search(r'nommé|mis fin', g[1]) else fonction(re.sub(r'^.*?' + ACTE, '', phrase) if re.search(ACTE, phrase) else phrase if suite.lstrip()[:1] == ',' or suite.lstrip().startswith('en qualité') else '')
        if (len(f) < 6 or FIN.search(f)) and (q := qualite.search(phrase)): f = fonction(q[1])
        if len(f) < 6 and (q := re.match(r',\s*([^,]{6,120}),\s*est nommé', suite)): f = fonction(q[1])
        if len(m[2].split()) > 1: out.append([-1 if fin else 1, nom_simple(m[2]), ('' if FIN.search(f) or len(f) < 6 or f.startswith('qui ') else f.rstrip(' (»')) or titre_commun])
    return out


VAGUE = re.compile(r'(?:dans|sur) (?:cet|ces|ses|son|leurs?) (?:emplois?|fonctions?|mandats?)\W*$')  # « est renouvelée dans cet emploi » : le poste n'est pas dit


def decret(titre, corps):
    """[[nom, poste]…] : chaque personne pour laquelle le décret dit « est nommée », avec le poste tel que publié. Les listes de carrière n'ont pas cette forme."""
    out, M = [], list(PERSONNE.finditer(corps))
    for i, m in enumerate(M):
        suite = corps[m.end():m.end() + 900]; k = re.search(ACTE, suite)
        if not k or re.search(r'\.\s+[A-ZÀ-Ý]', suite[:k.start()]) or PERSONNE.search(suite[:k.start()]): continue
        t = suite[k.start():]; p = re.split(rf"(?:[;.](?:\s|$)|{SUITE})", t)[0].strip(' ,')
        if 18 < len(p) and not VAGUE.search(p) and not SYNDICAT.search(t[:500]) and len(m[2].split()) > 1: out.append([nom_simple(m[2]), re.sub(r'^sont (\w+?)s\b', r'est \1', p)[:330]])
    return out[:12]


def trier(octets, C, D):
    s = octets.decode('utf-8', 'replace'); jour, t, cid = cles(s)
    if jour < DEPUIS or jour > '2100' or not cid: return
    estc = bool(CABINET.match(t)) and 'régiss' not in t.lower(); estd = not estc and bool(DECRET.match(t)) and not ECARTES.search(t)
    if not (estc or estd): return
    b = re.search(r'(?s)<BLOC_TEXTUEL>(.*?)</BLOC_TEXTUEL>', s); c = clair(b[1]) if b else ''
    if not c: return
    if estc:
        L = cabinet(t, c)
        if L: x = C.setdefault(cid, [jour, du_cabinet(t), []]); x[2] += [y for y in L if y not in x[2]]
    elif cid not in D and (L := decret(t, c)): D[cid] = [jour, L]


def articles(flux):
    """Articles d'une archive lue au fil de l'eau. Le format .tar garde les fichiers tels quels : il suffit de découper sur les balises, bien plus vite qu'en ouvrant chaque fichier."""
    d, reste = zlib.decompressobj(31), b''
    while bloc := flux.read(1 << 22):
        while bloc:
            t = reste + d.decompress(bloc); bloc = d.unused_data
            if d.eof: d = zlib.decompressobj(31)
            i = t.rfind(b'</ARTICLE>')
            if i < 0: reste = t[-8_000_000:]; continue
            for a in t[:i].split(b'</ARTICLE>'): yield a[max(a.rfind(b'<ARTICLE>'), 0):]
            reste = t[i + 10:]


def lire(flux, C, D):
    n = 0
    for a in articles(flux):
        n += 1; k = a.find(b'<CONTEXTE>'); tete = a[k:k + 1500]
        if b'nomination' in tete or b'cessation de fonctions' in tete or b'fin de fonctions' in tete or b'renouvellement' in tete: trier(a, C, D)
    return n


def ranger(C, D):
    """Fichiers publiés, un par année. Ils servent aussi de mémoire : la base complète n'est jamais relue si la mémoire de GitHub est vidée."""
    F, D = {}, {k: [j, [x for x in L if not VAGUE.search(x[1])]] for k, (j, L) in D.items()}
    for cid, (j, t, L) in C.items(): F.setdefault(f'nominations/cabinets-{j[:4]}.json', []).append([j, cid, t, L])
    for cid, (j, L) in D.items(): F.setdefault(f'nominations/{j[:4]}.json', []).extend([j, cid, *x] for x in L)
    return {k: sorted(v, key=lambda x: (x[0], x[1]), reverse=True) for k, v in F.items()}  # tri stable : les personnes d'un même décret restent dans l'ordre


def relire(racine=PUBLIE):
    """Reprend les fichiers déjà publiés, et la date du dernier fichier lu."""
    S = json.loads((racine / 'nominations.json').read_text(encoding='utf-8')); C, D = {}, {}
    for a in S['cabinets']:
        for j, cid, t, L in json.loads((racine / f'nominations/cabinets-{a}.json').read_text(encoding='utf-8')): C[cid] = [j, t, L]
    for a in S['decrets']:
        for j, cid, *x in json.loads((racine / f'nominations/{a}.json').read_text(encoding='utf-8')):
            if not VAGUE.search(x[1]): D.setdefault(cid, [j, []])[1].append(x)
    return {'version': VERSION, 'lu': S['lu'], 'C': C, 'D': D}


def collecter(cache=None):
    r = Recolte()
    if not cache or cache.get('version') != VERSION: cache = relire(); r.notes.append('Mémoire reconstruite depuis les fichiers publiés')
    C, D = cache['C'], cache['D']; L = sorted(set(re.findall(r'href="(JORF_\d{8}-\d+\.tar\.gz)"', texte(telecharger(BASE, delai=90)))))
    if not L: raise ValueError('Aucun fichier du jour')
    if L[0][5:13] > cache['lu'][:8]: r.notes.append(f"Fichiers du jour disponibles seulement depuis le {L[0][5:13]}, dernier lu le {cache['lu'][:8]}")
    faire = [x for x in L if x[5:-7] > cache['lu']][:120]; n = 0
    for x in faire: n += lire(io.BytesIO(telecharger(BASE + x, delai=180)), C, D); cache['lu'] = x[5:-7]
    if len(D) < MINI: raise ValueError(f'{len(D)} décrets seulement')
    r.annexes['cache'] = cache; r.notes.append(f"{sum(len(x[1]) for x in D.values())} nominations par décret, {sum(len(x[2]) for x in C.values())} mouvements dans les cabinets, {len(faire)} fichiers du jour lus ({n} articles), jusqu’au {cache['lu'][:8]}"); return r


def publier(cache, ecrire):
    F = ranger(cache['C'], cache['D'])
    for k, v in F.items(): ecrire(k, v)
    ecrire('nominations.json', {'depuis': DEPUIS, 'lu': cache['lu'], 'decrets': {k[12:16]: len(v) for k, v in sorted(F.items()) if 'cabinets' not in k}, 'cabinets': {k[21:25]: sum(len(x[3]) for x in v) for k, v in sorted(F.items()) if 'cabinets' in k}})
