"""Sénat : votes nominatifs sur l'ensemble des textes, depuis la session 2012-2013. Le Sénat autorise un groupe à voter pour ses membres absents."""
import os, re, time
from datetime import date
from html import unescape

from commun import Recolte, iso, norm, propre, telecharger, texte

B = 'https://www.senat.fr/scrutin-public/'
SOURCE = {'titre': 'Scrutins publics sur l’ensemble des textes', 'editeur': 'Sénat', 'licence': 'Document public', 'url': B + 'scr2025.html', 'frequence': 'quotidienne'}
DEBUT, DUREE = 2012, 1200 if os.environ.get('GITHUB_EVENT_NAME') == 'schedule' else 150  # secondes par passage
net = lambda h: propre(unescape(re.sub('<[^>]+>', ' ', h)))
POSITIONS = {'ont vote pour': 'p', 'ont vote contre': 'c', 'abstentions': 'a', 's est abstenu': 'a', 'se sont abstenus': 'a', 'n ont pas pris part au vote': 'n', 'n a pas pris part au vote': 'n'}


def liste(html, an):
    """Scrutins sur un texte entier : [numéro, titre, adopté]."""
    out = []
    for n, t in re.findall(r'(?s)href="\d{4}/scr\d{4}-(\d+)\.html"[^>]*>.*?</a>(.*?)</p>', html):
        t = net(re.sub(r'(?s)<a .*?</a>', ' ', t)); m = re.match(r"^\W*(?:sur )?l.ensemble (?:du |de la |de l.|des )(.*)$", t, re.I)
        if m: out.append([int(n), re.sub(r'\s*-?\s*\.?\s*(?:Adoption|Rejet|Adopté|Rejeté).*$', '', m[1]).strip(' -.'), 1 if re.search(r'adopt', t[-40:], re.I) else 0])
    return out


def scrutin(html):
    """Date, position de chaque sénateur par matricule, décompte par groupe."""
    d = re.search(r'séance du (\d{1,2}(?:er)? [a-zéû]+ \d{4})', net(html[:9000])); V, G = {}, []
    a = html.find('Analyse d&eacute;taill'); a = a if a > 0 else html.find('Analyse détaill')
    if a > 0:
        for h, corps in re.findall(r'(?s)<h3[^>]*>(.*?)</h3>(.*?)(?=<h3|</section>|$)', html[a:]):
            if c := POSITIONS.get(norm(net(h))): V |= {'senat-' + m.upper(): c for m in re.findall(r'/senateur/[a-z_]+?(\d{5}[a-z0-9])\.html', corps)}
    b = html.find('Analyse par groupes')
    for h, corps in re.findall(r'(?s)<h3[^>]*>(.*?)</h3>(.*?)(?=<h3|</section>|$)', html[b:a if a > 0 else None]) if b > 0 else []:
        n = net(h); x = [int(v) for v in re.findall(r'<span[^>]*fw-semibold[^>]*>\s*(\d+)\s*</span>', corps)[:4]]
        if len(x) >= 3: G.append([propre(n.split(':')[0]), *x[:3]])
    return [iso(d[1]) if d else None, V, G]


def collecter(cache=None):
    r, cache, auj, fin = Recolte(), dict(cache or {}), date.today(), time.time() + DUREE
    S = cache.setdefault('scrutins', {}); T = cache.setdefault('titres', {}); session = auj.year if auj.month > 9 else auj.year - 1
    for an in range(session, DEBUT - 1, -1):
        if str(an) not in T or an >= session:
            T[str(an)] = liste(texte(telecharger(f'{B}scr{an}.html')), an); time.sleep(.3)
        for num, titre, ok in T[str(an)]:
            k = f'{an}-{num}'
            if k in S: continue
            if time.time() > fin: break
            time.sleep(.35)
            try: x = scrutin(texte(telecharger(f'{B}{an}/scr{an}-{num}.html', essais=2, delai=60)))
            except Exception as e: print('scrutin illisible :', k, type(e).__name__); continue
            if x[0] and len(x[1]) > 200: S[k] = x
            else: print('scrutin écarté :', k, x[0], len(x[1]))
    if not S: raise ValueError('Aucun scrutin lu')
    r.annexes['cache'] = cache; reste = sum(len(v) for v in T.values()) - len(S)
    r.notes.append(f'{len(S)} textes votés lus{f", {reste} plus anciens arrivent aux prochains passages" if reste > 0 else ""}.')
    return r
