"""Engagements de responsabilité au titre de l'article 49, alinéa 3, depuis 1958 : tableau officiel de l'Assemblée nationale."""
import re
from html import unescape

from commun import Recolte, propre, telecharger, texte

PAGE = 'https://www.assemblee-nationale.fr/connaissance/engagements-49-3.asp'
SOURCE = {'titre': 'Engagements de responsabilité du Gouvernement sur un texte (article 49, alinéa 3)', 'editeur': 'Assemblée nationale', 'licence': 'Document public', 'url': PAGE, 'frequence': 'quotidienne'}
net = lambda h: propre(unescape(re.sub('<[^>]+>', ' ', h)))


def jour(s):
    m = re.search(r'(\d{1,2})[./](\d{1,2})[./](\d{2,4})', s)
    if not m: return None
    a = int(m[3]); a = a if a > 99 else 1900 + a if a > 57 else 2000 + a
    return f'{a}-{int(m[2]):02}-{int(m[1]):02}'


def lire(html):
    """[gouvernement, texte, date, motions déposées, [requis, obtenus], censuré]"""
    out = []
    for t in re.findall(r'(?s)<table.*?</table>', html):
        suite = {}  # cellules étirées sur plusieurs lignes
        for q in re.findall(r'(?s)<tr.*?</tr>', t):
            C, col = [], 0
            cel = re.findall(r'(?s)<t[dh]([^>]*)>(.*?)</t[dh]>', q)
            while cel or col in suite:
                if col in suite:
                    C.append(suite[col][0]); suite[col][1] -= 1
                    if not suite[col][1]: del suite[col]
                else:
                    a, h = cel.pop(0); C.append(h)
                    if (m := re.search(r'rowspan="?(\d+)', a)) and int(m[1]) > 1: suite[col] = [h, int(m[1]) - 1]
                col += 1
            if len(C) < 5 or not (d := jour(net(C[2]))) or not net(C[1]): continue
            req = [int(x) for x in re.findall(r'\b\d{2,3}\b', net(C[5]))] if len(C) > 5 else []; obt = [int(x) for x in re.findall(r'\b\d{1,3}\b', net(C[6]))] if len(C) > 6 else []
            out.append([net(C[0]).strip(' .'), net(C[1]), d, len(re.findall(r'\d{1,2}[./]\d{1,2}[./]\d{2,4}', net(C[3]))), list(zip(req, obt)), 1 if any(o >= r for r, o in zip(req, obt)) else 0])
    vus = {(x[0], x[1], x[2]): x for x in out}
    return sorted(vus.values(), key=lambda x: x[2], reverse=True)


def collecter():
    r = Recolte(); L = lire(texte(telecharger(PAGE)))
    if len(L) < 90: raise ValueError(f'Volume anormal : {len(L)} engagements')
    r.annexes['art49'] = L; r.notes.append(f'{len(L)} engagements de responsabilité depuis {L[-1][2][:4]}.')
    return r
