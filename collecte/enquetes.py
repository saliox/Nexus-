"""Commissions d'enquête du Parlement : rapports de l'Assemblée depuis 2017 (dossiers législatifs ouverts) et liste complète du Sénat depuis 1998."""
import io, json, re, zipfile
from html import unescape

from commun import MOIS, Recolte, propre, telecharger, texte
from initiatives import URL, acteurs

SENAT = 'https://www.senat.fr/travaux-parlementaires/structures-temporaires/commissions-denquete/liste-des-commissions-denquete.html'
SOURCE = {'titre': 'Commissions d’enquête et leurs rapports', 'editeur': 'Assemblée nationale et Sénat', 'licence': 'Licence Ouverte', 'url': SENAT, 'frequence': 'hebdomadaire'}
VERSION = 1


def assemblee(z):
    L = []
    for n in z.namelist():
        if '/document/' not in n or not re.search(r'RAPPANR5L\d+B\d', n): continue
        d = json.loads(z.read(n))['document']; t = propre((d.get('titres') or {}).get('titrePrincipal'))
        if not re.match(r"rapport (?:d.enqu|fait au nom de la commission d.enqu)", t, re.I): continue
        c = (d.get('cycleDeVie') or {}).get('chrono') or {}; org = [a['organe'].get('organeRef') for a in ((d.get('auteurs') or {}).get('auteur') or []) if isinstance(a, dict) and isinstance(a.get('organe'), dict)]
        L.append([(c.get('dateDepot') or c.get('datePublication') or c.get('dateCreation') or '')[:10], d['uid'], t, [a for a, q in acteurs(d.get('auteurs')) if 'rapporteur' in (q or '')], org[:1]])
    return sorted(L, reverse=True)


def senat(t):
    L = []
    vus = set()
    for adresse, lien, apres in re.findall(r'(?s)<a [^>]*?href="([^"#]+)"[^>]*>(.*?)</a>(.{0,160})', re.sub(r'(?s)<(script|style).*?</\1>', '', t)):
        x = propre(unescape(re.sub('<[^>]+>', ' ', lien + re.split(r'<(?:li|a|p|/li|/p)\b', apres)[0])).replace('\xa0', ' '))
        if not re.search(r"commission d.enqu", x[:60], re.I) or len(x) < 45 or x in vus: continue
        vus.add(x); h = [None, adresse]; m = re.search(r'\((\d{1,2})(?:er)? (\w+) (\d{4})\)', x); rap = re.search(r'[-–] Rapport (?:de |d.)+(?:Mm?e?s?\.? )?(.+?)(?= \(|$)', x)
        d = f"{m[3]}-{MOIS[m[2].lower()]:02d}-{int(m[1]):02d}" if m and m[2].lower() in MOIS else None; titre = re.split(r' [-–] (?:Rapport|La commission)| \(\d', x)[0]
        L.append([d, titre.strip(), h and ('https://www.senat.fr' + h[1] if h[1].startswith('/') else h[1].replace('http://', 'https://')), rap and rap[1].title() if rap and rap[1].isupper() else rap and rap[1]])
    return L


def collecter(cache=None):
    r = Recolte(); c = cache if cache and cache.get('version') == VERSION else {'version': VERSION, 'an': {}}
    for leg in (17, 16, 15):
        if leg < 17 and str(leg) in c['an']: continue
        c['an'][str(leg)] = assemblee(zipfile.ZipFile(io.BytesIO(telecharger(URL.format(leg) if leg > 15 else URL.format(leg).replace('Legislatifs.json', 'Legislatifs_XV.json')))))
    try:
        S = senat(texte(telecharger(SENAT)))
        if len(S) < 45: raise ValueError(f'{len(S)} commissions du Sénat')
        c['senat'] = S
    except OSError as e: r.notes.append(f'Sénat injoignable, liste précédente gardée : {e}'); c.setdefault('senat', [])
    if sum(map(len, c['an'].values())) < 30: raise ValueError(f"{len(c['senat'])} commissions du Sénat, { {k: len(v) for k, v in c['an'].items()} } rapports de l'Assemblée")
    r.annexes['cache'] = c; r.notes.append(f"Assemblée : {sum(map(len, c['an'].values()))} rapports ; Sénat : {len(c['senat'])} commissions depuis 1998"); return r
