"""Outils partagés par les collecteurs. Bibliothèque standard uniquement."""
import csv, html, io, json, re, time, unicodedata
from collections import Counter
from datetime import date, datetime, timezone
from http.client import IncompleteRead
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

UA = {'User-Agent': 'Nexus/1.0 (+https://github.com/saliox/Nexus-)'}
MOIS = {m: i + 1 for i, m in enumerate('janvier février mars avril mai juin juillet août septembre octobre novembre décembre'.split())}


POIDS = 2_000_000_000  # octets : au-delà, la source est anormale ou malveillante
MUETS = Counter()  # serveurs qui n'ont pas répondu du tout pendant cette exécution


class Maintenance(HTTPError):
    """Le site annonce lui-même une fermeture. `fin` : date et heure de Paris de sa réouverture, si elle est écrite."""
    def __init__(self, e, fin): super().__init__(e.url, e.code, 'site en maintenance' + (f' jusqu’au {fin}' if fin else ''), e.hdrs, None); self.fin = fin


def aujourdhui(): return date.today()


def fin_maintenance(t):
    """« fermé du 23/12 à 18h au 28/12 à 9h » → 2026-12-28T09:00. Sans année écrite, c'est la prochaine fois que ce jour arrive, à six mois près."""
    m = re.search(r"\bdu \d{1,2}/\d{1,2}.{0,25}?\bau (\d{1,2})/(\d{1,2})(?:/(\d{4}))?(?:\s*à\s*(\d{1,2})\s*[h:](\d{2})?)?", t)
    if not m: return None
    j, a = aujourdhui(), int(m[3] or 0)
    try: d = min((date(x, int(m[2]), int(m[1])) for x in ([a] if a else [j.year - 1, j.year, j.year + 1])), key=lambda d: abs((d - j).days))
    except ValueError: return None
    return f"{d.isoformat()}T{int(m[4]):02}:{m[5] or '00'}" if m[4] else f'{d.isoformat()}T23:59'


def telecharger(url, essais=3, accept=None, delai=300):
    """Télécharge en HTTPS, trois tentatives au plus. Un gros fichier coupé en route reprend là où il s'est arrêté, si le serveur le permet."""
    if not url.startswith('https://'):
        raise ValueError(f'HTTPS exigé : {url}')
    debut, n, hote = b'', 0, urlsplit(url).hostname
    if MUETS[hote]: essais, delai = 1, min(delai, 45 if MUETS[hote] == 1 else 20)  # déjà injoignable après trois tentatives : un seul essai, pour ne pas bloquer les autres sources
    while n < essais:
        n += 1
        try:
            with urlopen(Request(url, headers={**UA, **({'Accept': accept} if accept else {}), **({'Range': f'bytes={len(debut)}-'} if debut else {})}), timeout=delai) as r:
                if not r.geturl().startswith('https://'): raise ValueError(f'Redirigé vers une adresse non chiffrée : {r.geturl()[:120]}')
                if int(r.headers.get('Content-Length') or 0) + len(debut) > POIDS: raise ValueError(f'Fichier trop lourd : {url[:120]}')
                if debut and r.status != 206: debut = b''
                try: return debut + r.read()
                except IncompleteRead as e:
                    if len(e.partial) > 1_000_000 and r.headers.get('Accept-Ranges') == 'bytes': debut += e.partial; n -= 1; continue  # il avance : la tentative ne compte pas
                    if n == essais: raise
        except HTTPError as e:
            if e.code == 503:
                try: t = html.unescape(re.sub(r'\s+', ' ', re.sub('<[^>]+>', ' ', texte(e.read(300_000)))))
                except Exception: t = ''
                if 'maintenance' in t.lower(): raise Maintenance(e, fin_maintenance(t)) from None  # inutile d'insister
            if e.code in (400, 401, 403, 404, 410) or n == essais:
                raise
        except OSError:
            if n == essais:
                MUETS[hote] += 1; raise
        time.sleep(4 * n)


def texte(octets):
    try:
        return octets.decode('utf-8-sig')
    except UnicodeDecodeError:
        return octets.decode('cp1252', 'replace')


def lire_csv(octets, sep, attendues):
    """Lit un CSV et échoue si une colonne attendue a disparu."""
    lignes = [l for l in texte(octets).splitlines() if not l.startswith('%')]
    lecteur = csv.DictReader(io.StringIO('\n'.join(lignes)), delimiter=sep)
    manque = set(attendues) - set(lecteur.fieldnames or [])
    if manque:
        raise ValueError(f'Colonnes disparues : {sorted(manque)}')
    return list(lecteur)


def norm(s):
    s = unicodedata.normalize('NFD', (s or '').replace('œ', 'oe').replace('Œ', 'OE').replace('æ', 'ae'))
    return re.sub(r'[^a-z0-9]+', ' ', ''.join(c for c in s if unicodedata.category(c) != 'Mn').lower()).strip()


def slug(s):
    return norm(s).replace(' ', '-')[:80]


# Caractères de l'ancien codage Windows glissés dans un fichier annoncé en UTF-8 : apostrophes, tirets, œ.
WINDOWS = {c: bytes([c]).decode('cp1252', 'ignore') or None for c in range(0x80, 0xa0)}


def propre(s):
    """Nettoie un libellé : espaces, retours à la ligne, caractères mal codés. Le HTML reste du texte inerte."""
    s = str(s).translate(WINDOWS) if s else ''
    return re.sub(r' ([,.])(?= |$)|(?<=\() | (?=\))', r'\1', re.sub(r'\s+', ' ', s)).strip()


def sans_contact(s):
    """Retire courriels et téléphones qu'une source aurait laissés dans un champ de texte libre."""
    s = re.sub(r'[\w.+-]+@[\w-]+(?:\.[\w-]+)+', '', propre(s)); s = re.sub(r'(?<![\d-])(?:\+33 ?|0)[1-9](?:[ .-]?\d\d){4}(?!\d)', '', s)
    return re.sub(r'\(\s*\)', '', s).strip(' ,;:-').replace('  ', ' ')


def titre_nom(s):
    """DE LA TOUR -> de la Tour. Ne touche pas aux noms déjà en casse mixte."""
    s = propre(s)
    if not s or s != s.upper():
        return s
    s = re.sub(r"[^\W\d_]+", lambda m: m.group(0).capitalize(), s.lower())
    return re.sub(r"\b(De|Du|Des|La|Le|Les|D|Et)\b(?=[ '’])", lambda m: m.group(0).lower(), s)


def iso(s):
    """Accepte 2024-06-30, 30/06/2024, 30-06-2024, 2024/06/30 ou « jeudi 8 janvier 1959 »."""
    s = propre(s)
    if not s:
        return None
    if m := re.match(r'(\d{4})[-/](\d{2})[-/](\d{2})', s):
        a = m.groups()
    elif m := re.match(r'(\d{2})[-/](\d{2})[-/](\d{4})', s):
        a = m.groups()[::-1]
    elif m := re.match(r'(?:\w+ )?(\d{1,2})(?:er)? ([^\W\d_]+) (\d{4})', s):
        if m[2].lower() not in MOIS:
            return None
        a = (m[3], MOIS[m[2].lower()], m[1])
    else:
        return None
    try:
        return date(*map(int, a)).isoformat()
    except ValueError:
        return None


def liste(x):
    return x if isinstance(x, list) else [] if x is None else [x]


def nul(x):
    """Les champs vides de l'Assemblée sont des objets {'@xsi:nil': 'true'}."""
    if isinstance(x, dict):
        return x.get('#text')
    return propre(x) or None


def maintenant():
    return datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%MZ')


def frais(cache, version, jours):
    """Vrai si la copie gardée est de la bonne version et assez récente pour ne pas relire la source."""
    return bool(cache) and cache.get('version') == version and (date.today() - date.fromisoformat(cache['le'])).days < jours


class Recolte:
    """Ce que rend un collecteur : fiches, relations, et compte rendu."""

    def __init__(self):
        self.fiches, self.relations, self.notes, self.annexes = {}, [], [], {}

    def fiche(self, id, type, libelle, /, **champs):
        f = self.fiches.setdefault(id, {'id': id, 't': type, 'n': propre(libelle)})
        for k, v in champs.items():
            if v not in (None, '', [], {}):
                f[k] = v
        return f

    def relation(self, de, type, vers, debut=None, fin=None, detail=None, url=None):
        self.relations.append([de, type, vers, debut, fin, propre(detail) or None, url])

    def etat(self):
        return {'fiches': self.fiches, 'relations': self.relations, 'notes': self.notes, 'annexes': self.annexes}
