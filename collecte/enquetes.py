"""Commissions d'enquête du Parlement : rapports de l'Assemblée depuis 2017 (dossiers législatifs ouverts) et liste complète du Sénat depuis 1998."""
import io, json, re, zipfile
from html import unescape

from commun import MOIS, Recolte, norm, propre, telecharger, texte, titre_nom
from initiatives import URL, acteurs

SENAT = 'https://www.senat.fr/travaux-parlementaires/structures-temporaires/commissions-denquete/liste-des-commissions-denquete.html'
SOURCE = {'titre': 'Commissions d’enquête et leurs rapports', 'editeur': 'Assemblée nationale et Sénat', 'licence': 'Licence Ouverte', 'url': SENAT, 'frequence': 'hebdomadaire'}
VERSION = 2


def assemblee(z):
    L = []
    for n in z.namelist():
        if '/document/' not in n or not re.search(r'RAPPANR5L\d+B\d', n): continue
        d = json.loads(z.read(n))['document']; t = propre((d.get('titres') or {}).get('titrePrincipal'))
        if not re.match(r"rapport (?:d.enqu|fait au nom de la commission d.enqu)", t, re.I): continue
        c = (d.get('cycleDeVie') or {}).get('chrono') or {}; org = [a['organe'].get('organeRef') for a in ((d.get('auteurs') or {}).get('auteur') or []) if isinstance(a, dict) and isinstance(a.get('organe'), dict)]
        L.append([(c.get('dateDepot') or c.get('datePublication') or c.get('dateCreation') or '')[:10], d['uid'], t, [a for a, q in acteurs(d.get('auteurs')) if 'rapporteur' in (q or '')], org[:1]])
    return sorted(L, reverse=True)


def jour_court(x):
    """« 11 sept. 2026 », « (1er juillet 2015) », « ( 15 mai 2001) »"""
    m = re.search(r'(\d{1,2})(?:er)? ([a-zéûA-Z]{3,9})\.? (\d{4})', x); mois = m and next((n for k, n in MOIS.items() if norm(k).startswith(norm(m[2]))), None)
    return f'{m[3]}-{mois:02d}-{int(m[1]):02d}' if mois else None


def senat(t):
    """Deux listes sur la même page : les commissions récentes (titre, date), et celles de 1998 à 2022 (titre, rapporteur, date dans une phrase)."""
    L, vus = [], set(); net = lambda x: propre(unescape(re.sub('<[^>]+>', ' ', x)).replace('\xa0', ' '))
    for li in re.findall(r'(?s)<li\b[^>]*>(.*?)</li>', re.sub(r'(?s)<(script|style).*?</\1>', '', t)):
        a = re.search(r'(?s)<a [^>]*?href="([^"#]+)"[^>]*>(.*?)</a>', li)
        if not a: continue
        u = 'https://www.senat.fr' + a[1] if a[1].startswith('/') else a[1].replace('http://', 'https://'); x, titre = net(li), net(a[2])
        if '<time' in li and '/commissions-denquete/' in u: d, rap, titre = jour_court(net(li[li.index('<time'):])), None, re.sub(r' ?: consultez le rapport$', '', titre)
        elif re.match(r"\W*commission d.enqu", x, re.I) and len(x) > 45:
            D = re.split(r'\s*[-–]\s*(?=Rapport|La commission d)', x, maxsplit=1); d = jour_court(x[-22:]); titre = re.sub(r'\s*\([^()]*\d{4}\)$', '', D[0]).strip(' .'); r = re.match(r'Rapport (?:de |d.)+(?:MM?\.|Mmes?)? ?(.+?)(?: ?\(|$)', D[1]) if len(D) > 1 else None
            rap = r and ' '.join(titre_nom(w) if w.isupper() and len(w) > 1 else w for w in r[1].split(' '))
        else: continue
        if u not in vus: vus.add(u); L.append([d, titre, u, rap])
    return L


def collecter(cache=None):
    r = Recolte(); c = cache if cache and cache.get('version') == VERSION else {'version': VERSION, 'an': {}}
    for leg in (17, 16, 15):
        if leg < 17 and str(leg) in c['an']: continue
        c['an'][str(leg)] = assemblee(zipfile.ZipFile(io.BytesIO(telecharger(URL.format(leg) if leg > 15 else URL.format(leg).replace('Legislatifs.json', 'Legislatifs_XV.json')))))
    try:
        t = texte(telecharger(SENAT)); n = max([1, *map(int, re.findall(r'liste-des-commissions-denquete/page/(\d+)\.html', t))]); S = senat(t)
        for k in range(2, n + 1): S += [x for x in senat(texte(telecharger(SENAT.replace('.html', f'/page/{k}.html')))) if x[2] not in {y[2] for y in S}]
        if len(S) < 45: raise ValueError(f'{len(S)} commissions du Sénat')
        c['senat'] = S
    except OSError as e: r.notes.append(f'Sénat injoignable, liste précédente gardée : {e}'); c.setdefault('senat', [])
    if sum(map(len, c['an'].values())) < 30: raise ValueError(f"{len(c['senat'])} commissions du Sénat, { {k: len(v) for k, v in c['an'].items()} } rapports de l'Assemblée")
    r.annexes['cache'] = c; r.notes.append(f"Assemblée : {sum(map(len, c['an'].values()))} rapports ; Sénat : {len(c['senat'])} commissions depuis 1998"); return r
