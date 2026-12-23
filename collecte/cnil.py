"""Sanctions de la CNIL : totaux officiels par année et liste des décisions. La CNIL ne nomme pas toujours l'organisme : Nexus ne cherche pas à l'identifier."""
import csv, io, json, re
from html import unescape

from commun import Recolte, iso, propre, telecharger, texte

PAGE, JEU = 'https://www.cnil.fr/fr/les-sanctions-prononcees-par-la-cnil', 'https://www.data.gouv.fr/api/1/datasets/591af43d88ee3826b379093a/'
SOURCE = {'titre': 'Sanctions prononcées par la CNIL', 'editeur': 'Commission nationale de l’informatique et des libertés', 'licence': 'Licence Ouverte', 'url': PAGE, 'frequence': 'quotidienne'}
net = lambda h: propre(unescape(re.sub('<[^>]+>', ' ', h)))


def annees(t):
    L = list(csv.reader(io.StringIO(t), delimiter=max(';,', key=t[:400].count)))
    tot = next(l for l in L if l[0].strip().upper() == 'TOTAL')
    return [[a.strip(), round(float(v.replace(' ', '').replace(',', '.')))] for a, v in zip(L[0][1:], tot[1:]) if re.fullmatch(r'20\d\d', a.strip()) and v.strip()]


def euros(t):
    m = re.search(r"amende[^.]*?de ([\d\s\xa0\u202f]+(?:,\d+)?)\s*(millions?)?\s*(?:d.)?\s*(?:euros|€)", t, re.I)
    if not m: return None
    return round(float(re.sub(r'\s', '', m[1]).replace(',', '.')) * (1e6 if m[2] else 1))


def decisions(html):
    out = []
    for q in re.findall(r'(?s)<tr[^>]*>(.*?)</tr>', html):
        c = re.findall(r'(?s)<td[^>]*>(.*?)</td>', q)
        if len(c) != 4 or not (d := iso(net(c[0]))): continue
        u = re.search(r'href="(https://www\.legifrance\.gouv\.fr/[^"]+)"', c[3])
        themes = [net(x) for x in re.findall(r'(?s)<(?:p|li)[^>]*>(.*?)</(?:p|li)>', c[2])] or [net(c[2])]
        dec = net(re.sub(r'(?s)<a .*?</a>', ' ', c[3])); org = net(c[1])
        out.append([d, re.sub(r'\s*\(procédure simplifiée\)', '', org).capitalize() if org == org.upper() or 'procédure simplifiée' in org else org, [x for x in themes if x][:5], dec, euros(dec), u[1] if u else None, 1 if 'simplifiée' in org else 0])
    return sorted(out, key=lambda x: x[0], reverse=True)


def collecter():
    r = Recolte()
    f = next(x for x in json.loads(texte(telecharger(JEU)))['resources'] if 'montant' in x['url'] and x['format'] == 'csv')
    A, D = annees(texte(telecharger(f['url']))), decisions(texte(telecharger(PAGE)))
    if len(A) < 10 or len(D) < 100: raise ValueError(f'Volume anormal : {len(A)} années, {len(D)} décisions')
    r.annexes['cnil'] = {'annees': A, 'decisions': D}
    r.notes.append(f'{len(D)} décisions listées depuis {D[-1][0][:4]}.')
    return r
