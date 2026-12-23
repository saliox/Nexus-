"""Mises au point et avertissements de la commission des sondages : sondages corrigés, contestés, ou faux sondages."""
import re, time
from datetime import date
from html import unescape

from commun import Recolte, iso, propre, telecharger, texte

B = 'https://www.commission-des-sondages.fr'
SOURCE = {'titre': 'Communiqués et mises au point', 'editeur': 'Commission des sondages', 'licence': 'Document public', 'url': B + '/hist/communiques/index.htm', 'frequence': 'quotidienne'}
net = lambda h: propre(unescape(re.sub('<[^>]+>', ' ', h)))


def lire(html):
    """[date, titre, adresse]. Le titre est le dernier intertitre avant le lien vers l'article seul."""
    out, fin = [], 0
    for m in re.finditer(r'href="(/communique/[^"]+)"', html):
        T = [net(x) for x in re.findall(r'(?s)<h[1-6][^>]*>(.*?)</h[1-6]>', html[fin:m.start()])]; T = [x for x in T if len(x) > 20]; fin = m.end()
        if not T: continue
        d = re.search(r'(\d{1,2}(?:er)? [a-zéûA-Z]+ \d{4})', T[-1]); titre = re.sub(r'^\W+', '', T[-1]); court = re.sub(r'^(?:Communiqué|Mise au point|Avertissement) du \d{1,2}(?:er)? \S+ \d{4}\s+(?=\S.{25})', '', titre); out.append([iso(d[1]) if d else None, (court[:1].upper() + court[1:])[:320], B + m[1]])
    return out


def collecter(cache=None):
    r, cache = Recolte(), dict(cache or {})
    for an in range(date.today().year, 2005, -1):
        if str(an) in cache and an < date.today().year - 1: continue
        try: cache[str(an)] = lire(texte(telecharger(f'{B}/communiques/{an}', essais=2, delai=60))); time.sleep(.4)
        except Exception as e: print('communiqués', an, type(e).__name__)
    for A in cache.values():  # titres relevés avant le nettoyage
        for x in A: x[1] = re.sub(r'^\W+(?:Communiqué|Mise au point|Avertissement) du \d{1,2}(?:er)? \S+ \d{4}\s+(?=\S.{25})', '', x[1])
    L = {x[2]: [x[0] or (f'{an}' if not x[0] else None), x[1], x[2]] for an, A in cache.items() for x in A}
    if len(L) < 15: raise ValueError(f'Volume anormal : {len(L)} communiqués')
    r.annexes.update(cache=cache, mises=sorted(L.values(), key=lambda x: x[0], reverse=True)); r.notes.append(f'{len(L)} communiqués depuis {min(cache)}.')
    print('communiqués :', [x[1][:90] for x in r.annexes['mises'][:12]])
    return r
