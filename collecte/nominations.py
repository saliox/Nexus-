"""Nominations publiées au Journal officiel : membres des cabinets ministériels et personnes nommées par décret à un poste public. Tout vient du texte publié, avec son lien.
Premier passage : la base complète (1,6 Go) est lue au fil de l'eau, sans être enregistrée. Ensuite, seuls les fichiers du jour sont lus."""
import io, re, time, zlib
from collections import Counter
from datetime import date
from html import unescape
from urllib.request import Request, urlopen

from commun import UA, Recolte, propre, telecharger, texte

BASE = 'https://echanges.dila.gouv.fr/OPENDATA/JORF/'
SOURCE = {'titre': 'Journal officiel, nominations par décret et cabinets ministériels', 'editeur': 'Direction de l’information légale et administrative', 'licence': 'Licence Ouverte 2.0', 'url': BASE, 'frequence': 'quotidienne'}
VERSION, DEPUIS, MINI = 1, '2012-05-15', 3000
CABINET = re.compile(r"(?:nomination|cessation|fin de fonctions?|fin aux fonctions)[^<]{0,60}\bcabinets?\b", re.I)
DECRET = re.compile(r'^Décret\b.*?portant (?:nomination|cessation de fonctions et nomination|renouvellement)', re.S)
# mesures de carrière sans enjeu de décision : grades, corps, élèves, armée, titres honorifiques
ECARTES = re.compile(r'titularisation|dans le corps|au grade|élèves?\b|officiers?\b|généraux|général de|armée|réserve|promotion|magistrature|magistrats?\b|légion|mérite|professeurs?|maîtres? de conférences|détachement|intégration|recours|notaire|huissier|greffier|sapeurs|gendarmerie|naturalisation', re.I)
NOM = r"((?:[A-ZÀ-Ý][\w'’.\-]*|d['’]\s?[A-ZÀ-Ý][\w'’\-]*|de|du|des|la|le|van|von|el|ben|\([^)]{2,40}\))(?:\s+(?:[A-ZÀ-Ý][\w'’.\-]*|d['’]\s?[A-ZÀ-Ý][\w'’\-]*|de|du|des|la|le|van|von|el|ben|\([^)]{2,40}\))){1,6})"
PERSONNE = re.compile(r'\b(M\.|Mme|Mlle|MM\.|Mmes)\s+' + NOM)
clair = lambda s: propre(unescape(re.sub(r'\s+', ' ', re.sub('<[^>]+>', ' ', re.sub(r'<br ?/?>', ' ', s)))))


def cles(s):
    """(date de publication, titre, identifiant) d'un article du Journal officiel."""
    t = re.search(r'<TITRE_TXT[^>]*>([^<]*)', s); d = re.search(r'date_publi="([^"]+)"', s); c = re.search(r'<TEXTE cid="([^"]+)"', s)
    return (d[1] if d else ''), (clair(t[1]) if t else ''), (c[1] if c else '')


def nom_simple(n):
    """« GRANSEIGNE (Stéphane) » et « Stéphane GRANSEIGNE » donnent la même écriture."""
    m = re.match(r'(.+?)\s*\(([^)]+)\)$', n.strip()); n = f'{m[2]} {m[1]}' if m else n
    return ' '.join(x if x.lower() in ('de', 'du', 'des', 'la', 'le') else '-'.join(y[:1].upper() + y[1:].lower() if y.isupper() else y for y in x.split('-')) for x in n.split())


def cabinet(titre, corps):
    """[[+1 ou -1, nom, fonction]…] pour un arrêté de cabinet."""
    out, corps = [], re.sub(r"\s*Le présent arrêté (?:sera publié|entre).*$", '', corps)
    M = list(PERSONNE.finditer(corps))
    for i, m in enumerate(M):
        avant = corps[M[i - 1].end() if i else 0:m.start()]; suite = corps[m.end():M[i + 1].start() if i + 1 < len(M) else len(corps)]
        fin = bool(re.search(r'fin (?:aux|de) fonctions|cess(?:e|ation|ent)', avant[-160:] or '')) or bool(re.match(r'[^.]{0,120}\bcess', suite)) or ('cessation' in titre.lower() and 'nomination' not in titre.lower()) or (out and out[-1][0] < 0 and not re.search(r'nommé', suite[:200] + avant[-200:]) and 'nomination' not in titre.lower())
        f = re.sub(r"^[\s,:;]*(?:(?:est|sont) nommée?s?|en qualité de)?[\s,:;]*", '', suite); f = re.split(r"\s*(?:[;.](?:\s|$)|,?\s*(?:à compter du|en remplacement|appelée? à|sur sa demande|qui est)|\bau cabinet\b| - (?=M)|\bArt\.)", f)[0]
        f = re.sub(r"^[,\s]*(?:est nommée?|nommée?|en qualité de)\s*", '', f).strip(' ,:;-'); out.append([-1 if fin else 1, nom_simple(m[2]), f[:170]])
    return out


def decret(titre, corps):
    """[nom, fonction] : la personne nommée et la phrase du décret, telle que publiée."""
    m = PERSONNE.search(corps)
    if not m: return None
    p = re.split(r'(?<=[a-zéè\)])\.\s', corps[m.start():] + ' ')[0]; k = re.search(r"\b(?:est|sont) (?:nommée?s?|renouvelée?s?|reconduite?s?|désignée?s?)\b", p)
    return [nom_simple(m[2]), p[k.start():][:330] if k else p[m.end() - m.start():][:330].strip(' ,')]


def trier(octets, C, D):
    s = octets.decode('utf-8', 'replace'); jour, t, cid = cles(s)
    if jour < DEPUIS or jour > '2100' or not cid: return
    estc = bool(CABINET.search(t)); estd = not estc and bool(DECRET.match(t)) and not ECARTES.search(t)
    if not (estc or estd): return
    b = re.search(r'(?s)<BLOC_TEXTUEL>(.*?)</BLOC_TEXTUEL>', s); c = clair(b[1]) if b else ''
    if not c: return
    if estc:
        L = cabinet(t, c)
        if L: x = C.setdefault(cid, [jour, t, []]); x[2] += [y for y in L if y not in x[2]]
    elif cid not in D and (L := decret(t, c)): D[cid] = [jour, t, *L]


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


def collecter(cache=None):
    r = Recolte(); L = re.findall(r'href="([^"]+\.tar\.gz)"', texte(telecharger(BASE, delai=90))); neuf = not cache or cache.get('version') != VERSION
    grands = sorted(x for x in L if x.startswith('Freemium')); jours = sorted(x for x in L if re.match(r'JORF_\d{8}-', x))
    if neuf:
        if not grands: raise ValueError('Base complète introuvable')
        t = time.time(); C, D = {}, {}; g = grands[-1]
        with urlopen(Request(BASE + g, headers=UA), timeout=180) as f: n = lire(f, C, D)
        if len(D) < MINI or len(C) < 300: raise ValueError(f'Volume anormal : {n} articles, {len(C)} arrêtés de cabinet, {len(D)} décrets')
        cache = {'version': VERSION, 'base': g, 'vus': [], 'C': C, 'D': D}; r.notes.append(f'Base complète : {n} articles lus en {time.time() - t:.0f} s')
    vus = set(cache['vus']); apres = re.search(r'\d{8}', cache['base'])[0]; faire = [x for x in jours if x not in vus and x[5:13] >= apres][:200]
    for x in faire: lire(io.BytesIO(telecharger(BASE + x, delai=180)), cache['C'], cache['D']); vus.add(x)
    cache['vus'] = sorted(vus & set(jours)); cache['le'] = date.today().isoformat(); r.annexes['cache'] = cache
    r.notes.append(f"{len(cache['D'])} nominations par décret, {sum(len(x[2]) for x in cache['C'].values())} mouvements dans les cabinets, {len(faire)} fichiers lus"); return r
