"""Sonde : regarde une source avant d'écrire ou de modifier un collecteur. Ne publie rien."""
import csv, gzip, io, json, re, sys, time, urllib.parse, zipfile
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from urllib.request import Request, urlopen
sys.path.insert(0, 'collecte')
from commun import UA, liste, norm, propre, telecharger, texte
S, P = {}, []
Q = urllib.parse.quote


def essai(g): P.append(g); return g


def j(u, donnees=None, entetes={}):
    with urlopen(Request(u, headers={**UA, **entetes}, data=donnees), timeout=90) as r: b = r.read(); return json.loads(gzip.decompress(b) if b[:2] == b'\x1f\x8b' else b)


def tenter(d):
    out = {}
    for k, f in d.items():
        try: out[k] = f()
        except Exception as e: out[k] = repr(e)[:300]
    return out



def dg(q, n=6):
    """Jeux de data.gouv.fr : titre, producteur, dernière mise à jour, fichiers."""
    x = j('https://www.data.gouv.fr/api/1/datasets/?page_size=%d&q=%s' % (n, Q(q)))
    return [[d['title'], (d.get('organization') or {}).get('name'), d['last_update'][:10], d['id'], [[r['title'][:70], r['format'], (r.get('filesize') or 0) // 1000, r['url'][:170]] for r in (d['resources'] if isinstance(d['resources'], list) else [])[:7]]] for d in x['data']]


def bdm(ids, d='1950'):
    b = telecharger('https://bdm.insee.fr/series/sdmx/data/SERIES_BDM/%s?startPeriod=%s' % (ids, d), delai=60).decode(); return re.sub(r'\s+', ' ', b)[:2600]




import html, subprocess
EC = 'https://data.economie.gouv.fr/api/explore/v2.1/catalog/datasets/'


def lu(h):
    f = '/tmp/%d.pdf' % abs(hash(h))
    try:
        b = telecharger(h, essais=1, delai=60)
        if b[:4] == b'%PDF': open(f, 'wb').write(b); return re.sub(r'\s+', ' ', subprocess.run(['pdftotext', f, '-'], capture_output=True, text=True).stdout)[:12000]
        if b[:2] == b'\x1f\x8b': b = gzip.decompress(b)
        t = re.sub(r'(?s)<(script|style|nav|footer|aside)\b.*?</\1>', ' ', texte(b)); return ' | '.join(x for x in (propre(html.unescape(re.sub('<[^>]+>', ' ', x))) for x in re.findall(r'(?s)<(?:p|h1|h2|li)\b[^>]*>(.*?)</(?:p|h1|h2|li)>', t)) if len(x) > 55)[:6500]
    except Exception as e: return repr(e)[:120]


def liens(h, motif):
    """Résultats de la recherche d'un site : adresse et titre."""
    try: t = texte(telecharger(h, essais=1, delai=40))
    except Exception as e: return repr(e)[:100]
    L = [[u, propre(html.unescape(re.sub('<[^>]+>', ' ', x)))[:140]] for u, x in re.findall(r'(?s)<a\b[^>]*href="([^"]+)"[^>]*>(.*?)</a>', t)]
    return [x for x in L if re.search(motif, x[0] + ' ' + x[1], re.I) and len(x[1]) > 25][:7]
B = 'https://www.tribunal-de-paris.justice.fr'
def liens2(h):
    t = texte(telecharger(h, essais=1, delai=40)); L = [[u, propre(html.unescape(re.sub('<[^>]+>', ' ', x)))[:170]] for u, x in re.findall(r'(?s)<a\b[^>]*href="([^"]+)"[^>]*>(.*?)</a>', t)]; return [x for x in L if re.search('pdf|communiqu|/20', x[0]) and len(x[1]) > 25][:24]
def lire_(u):
    u = urllib.parse.urljoin(B, u)
    try:
        b = telecharger(u, essais=1, delai=60)
        if b[:4] != b'%PDF':
            t = texte(b); p = re.findall(r'href="([^"]+\.pdf[^"]*)"', t)
            if not p: return [u, re.sub(r'\s+', ' ', html.unescape(re.sub('<[^>]+>', ' ', t[t.find('<h1'):])))[:1200]]
            u = urllib.parse.urljoin(u, p[0]); b = telecharger(u, essais=1, delai=60)
        f = '/tmp/%d.pdf' % abs(hash(u)); open(f, 'wb').write(b); return [u, re.sub(r'\s+', ' ', subprocess.run(['pdftotext', f, '-'], capture_output=True, text=True).stdout)[:6000]]
    except Exception as e: return [u, repr(e)[:100]]


@essai
def com():
    out = {}
    for k, u in {'tj': B + '/75/communiques-de-presse', 'pnf': B + '/75/communiques-de-presse-0', 'pr': B + '/75/communiques-de-presse-et-discours', 'ca': 'https://www.cours-appel.justice.fr/paris/communiques-de-presse', 'pr2': B + '/75/communiques-de-presse-et-discours?page=1', 'tj2': B + '/75/communiques-de-presse?page=1'}.items():
        L = liens2(u); L = [x for x in L if x[1] not in out]
        with ThreadPoolExecutor(6) as x: R = list(x.map(lambda y: lire_(y[0]), L))
        for (a, t), r in zip(L, R): out[t] = [k, *r]
    return out


def wiki(page, motif, n=5, large=700):
    """Paragraphes d'un article qui parlent de l'affaire, avec les adresses citées : sert seulement à trouver les sources à lire."""
    x = j('https://fr.wikipedia.org/w/api.php?action=parse&prop=wikitext&redirects=1&format=json&page=' + Q(page)); t = x['parse']['wikitext']['*']; out = []
    for p in t.split('\n'):
        if re.search(motif, p, re.I) and len(p) > 80:
            u = re.findall(r'(?:url|lire en ligne)\s*=\s*(https?://[^\s|}\]]+)', p) + re.findall(r'\[(https?://[^\s\]]+)', p); s = re.sub(r'<ref[^>]*/>|<ref.*?</ref>', '', p); s = re.sub(r'\{\{[^{}]*\}\}', '', s); out.append([propre(re.sub(r"\[\[(?:[^|\]]*\|)?([^\]]*)\]\]|'''?", r'\1', s))[:large], u[:7]])
    return out[-n:]


@essai
def wikis():
    P = {'betharram': ('Affaire Notre-Dame de Bétharram', 'commission|condamn|mis en examen|rapport|proc[èe]s|2026'), 'lvmh': ('François Ruffin', 'LVMH|Squarcini'), 'laporte': ('Bernard Laporte', 'Altrad|appel|condamn'), 'orpea': ('Emeis', 'parquet|enqu[êe]te|mis en examen|proc[èe]s|État'), 'levo': ('Affaire du Levothyrox', 'mis en examen|condamn|cassation|2025|2026'), 'lubrizol': ("Incendie de l'usine Lubrizol à Rouen", 'mis en examen|proc[èe]s|condamn|202[4-6]'), 'deliveroo': ('Deliveroo', 'travail dissimul|condamn'), 'ubisoft': ('Ubisoft', 'harc[èe]lement|condamn'), 'ccas': ("Caisse centrale d'activités sociales", 'condamn|jug|proc[èe]s'), 'bretigny': ('Accident ferroviaire de Brétigny-sur-Orge', 'SNCF.*(condamn|appel)|jugement'), 'flaman': ('Centrale nucléaire de Flamanville', 'travail dissimul|Bouygues'), 'helvet': ('BNP Paribas Personal Finance', 'Helvet'), 'vinci': ('Vinci (entreprise)', 'Qatar|Sherpa'), 'perenco': ('Perenco', 'justice|enqu[êe]te|plainte|condamn'), 'rafale': ('Affaire des Rafale en Inde', 'juge|PNF|enqu[êe]te'), 'atos': ('Atos', 'enqu[êe]te|parquet|plainte'), 'facies': ("Contrôle d'identité en France", "Conseil d'État|CEDH|2023|2025"), 'siecle': ("L'Affaire du siècle", "Conseil d'État|tribunal|cour"), 'jo': ("Comité d'organisation des Jeux olympiques et paralympiques d'été de 2024", 'enqu[êe]te|perquisition|parquet'), 'obono': ('Danièle Obono', 'Valeurs actuelles'), 'gi': ('Génération identitaire', 'dissol|relax|condamn|appel'), 'mariani': ('Dialogue franco-russe', 'enqu[êe]te|parquet'), 'durov': ('Pavel Dourov', 'mis en examen|France|parquet'), 'solere': ('Thierry Solère', 'proc[èe]s|renvoi|tribunal|condamn|202[4-6]'), 'penicaud': ('Muriel Pénicaud', 'Business France|Las Vegas|favorit'), 'arif': ('Kader Arif', 'CJR|Cour de justice|condamn|relax'), 'bay': ('Nicolas Bay', 'enqu[êe]te|renvoy|proc[èe]s|justice'), 'odoul': ('Julien Odoul', 'condamn|relax|proc[èe]s|enqu'), 'bouhafs': ('Taha Bouhafs', 'condamn|relax|appel|cassation'), 'panot': ('Mathilde Panot', 'apologie|class[ée]'), 'wauquiez': ('Laurent Wauquiez', 'd[îi]ner|parquet|PNF|perquis'), 'lepenjm': ('Jean-Marie Le Pen', 'd[ée]tail.*(condamn|cassation)|chambres à gaz.*condamn'), 'essure': ('Essure', 'condamn|plainte|tribunal|202'), 'marchand': ('Mimi Marchand', 'condamn|proc[èe]s|Sarkozy|relax'), 'durovx': ('Telegram (application)', 'France|parquet'), 'pfas': ('Arkema', 'Pierre-B[ée]nite|perfluor|enqu'), 'masson': ('Alexandra Masson', 'enqu[êe]te|perquis|justice'), 'peyrat': ('Jérôme Peyrat', 'condamn|violence'), 'morandini': ('Jean-Marc Morandini', 'condamn|cassation'), 'karam': ('Patrick Karam', 'enqu|plainte|class'), 'bompard2': ('Manuel Bompard', 'enqu|proc[èe]s|condamn'), 'gallet': ('Mathieu Gallet', 'favorit|condamn|appel'), 'saal': ('Agnès Saal', 'condamn|taxi'), 'paulf': ('Paul François (agriculteur)', 'cassation|condamn'), 'crequy': ('Thomas Mesnier', 'enqu')}
    with ThreadPoolExecutor(6) as x: return dict(zip(P, x.map(lambda v: tenter({'x': lambda: wiki(*v)})['x'], P.values())))


def lancer(g):
    t = time.time()
    try: S[g.__name__] = g()
    except Exception as e:
        import traceback; S[g.__name__] = f'{type(e).__name__} {e}' + traceback.format_exc()[-900:]
    print(g.__name__, round(time.time() - t), 's', file=sys.stderr); S[g.__name__ + '_s'] = round(time.time() - t)


with ThreadPoolExecutor(7) as x: list(x.map(lancer, P))
open('sonde.json', 'w').write('{}'); print(json.dumps(S, ensure_ascii=False, indent=1, default=str))
#
# envoi 86 1798224040
