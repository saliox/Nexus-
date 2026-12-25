"""Sanctions de l'ACPR contre des banques, assureurs et intermédiaires. Seuls les organismes nommés par l'autorité sont repris, jamais les particuliers."""
import re
from datetime import date
from html import unescape

from commun import Recolte, iso, propre, slug, telecharger, texte

B = 'https://acpr.banque-france.fr'
SOURCE = {'titre': 'Décisions de la commission des sanctions', 'editeur': 'Autorité de contrôle prudentiel et de résolution', 'licence': 'Document public', 'url': B + '/fr/reglementation/recueil-des-sanctions', 'frequence': 'à chaque décision'}
PAGES, MAX = range(1, 9), 45
CIVIL = re.compile(r'\b(?:MM?\.|Mmes?|Mlle|Monsieur|Madame)\s')


def montant(p):
    m = re.search(r"sanction pécuniaire (?:d[e’']|d’un montant de)\s*(un|deux|trois|quatre|cinq|six|sept|huit|neuf|dix|[\d ,.\u202f\xa0]+)\s*(million|milliard)?s?(?:\s*d)?[’' ]*(?:d[’'])?euros?", p, re.I)
    if not m: return None
    n = {'un': 1, 'deux': 2, 'trois': 3, 'quatre': 4, 'cinq': 5, 'six': 6, 'sept': 7, 'huit': 8, 'neuf': 9, 'dix': 10}.get(m[1].lower()); n = n if n is not None else float(re.sub(r'[ \u202f\xa0]', '', m[1]).replace(',', '.').rstrip('.'))
    return round(n * {'million': 1e6, 'milliard': 1e9}.get((m[2] or '').lower(), 1))


def coupe(t, n=420):
    """Garde des phrases entières."""
    if len(t) <= n: return t
    k = max(t.rfind('. ', 0, n), t.rfind(' ; ', 0, n)); return t[:k].rstrip(' ;') + '.' if k > 80 else t[:t.rfind(' ', 0, n)] + '…'


def lire(h):
    """[date, organisme, type de sanction, montant, résumé] d'un communiqué, ou None s'il ne nomme pas un organisme."""
    P = [propre(unescape(re.sub('<[^>]+>', ' ', x))) for x in re.findall(r'(?s)<(?:p|h1)\b[^>]*>(.*?)</(?:p|h1)>', h)]; p = next((x for x in P if re.search(r'Par une décision du .{5,25}, la Commission des sanctions', x)), None)
    if not p: return None
    d = re.search(r'décision du (\d{1,2}(?:er)? [a-zéûô]+ \d{4})', p); n = re.search(r"(?:à l.encontre|à l.égard) (?:de la société |du |de la |de l.|des |de |d.)([^,.;(]+(?:\([A-Z]{2,8}\))?)", p)
    if not (d and n) or CIVIL.search(p[n.start(1):n.end(1) + 4]): return None
    i = P.index(p); return [iso(d[1]), propre(n[1]), ' et '.join(x for x in ('un avertissement', 'un blâme') if x in p), montant(p), coupe(next((x for x in P[i + 1:i + 6] if re.search(r'Cette décision|sanctionn|manquement', x)), ''))]


def collecter(cache=None):
    r, V, U = Recolte(), dict(cache or {}), set()
    for p in PAGES:
        try: L = re.findall(r'<loc>([^<]+)', texte(telecharger(f'{B}/sitemaps/acpr/sitemap.xml?page={p}', essais=2, delai=90)))
        except Exception:
            if p == 1: raise
            break
        U |= {u for u in L if '/fr/communiques-de-presse/' in u and 'sanctionne' in u}
    for u in sorted(U - set(V))[:MAX]: V[u] = lire(texte(telecharger(u, delai=60))) or 0
    D = [(u, x) for u, x in V.items() if x]
    if len(D) < 6: raise ValueError(f'{len(D)} décisions lues sur {len(U)} communiqués')
    for u, (d, n, t, m, res) in D:
        did, oid = 'acpr-' + slug(u.rsplit('/', 1)[1])[-60:], 'nom-' + slug(n)
        r.fiche(did, 'decision', f'{n} : {t or "sanction"}'[:160], s='Sanction de l’Autorité de contrôle prudentiel et de résolution', genre='acpr', date=d, total=m or 0, resume=res, liens=[['Communiqué officiel', u]]); r.fiche(oid, 'organisation', n, s='Nommée dans une décision de l’Autorité de contrôle prudentiel et de résolution'); r.relation(oid, 'sanction', did, d, None, '', u)
    r.annexes['cache'] = V; r.notes.append(f'{len(D)} décisions depuis {min(x[0] for _, x in D)[:4]}, {len(V) - len(D)} communiqués sans organisme nommé'); return r
