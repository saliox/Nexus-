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
from urllib.robotparser import RobotFileParser
ROB = {}
def permis(u):
    h = '/'.join(u.split('/')[:3])
    if h not in ROB:
        p = RobotFileParser()
        try: p.parse(texte(telecharger(h + '/robots.txt', essais=1, delai=30)).splitlines())
        except Exception: p.parse(['User-agent: *', 'Allow: /'])
        ROB[h] = p
    return ROB[h].can_fetch('*', u)


def art(h, n=6500):
    time.sleep(.6)
    try:
        if not permis(h): return 'robots'
        b = telecharger(h, essais=1, delai=60)
        if b'%PDF' in b[:20]: return lu(h)
        if b[:2] == b'\x1f\x8b': b = gzip.decompress(b)
        t = re.sub(r'(?s)<(script|style|nav|footer|aside|svg)\b.*?</\1>', ' ', texte(b)); i = t.find('<h1'); t = t[max(i, 0):]; x = ' | '.join(x for x in (propre(html.unescape(re.sub('<[^>]+>', ' ', x))) for x in re.findall(r'(?s)<(?:p|h1|h2|li|time)\b[^>]*>(.*?)</(?:p|h1|h2|li|time)>', t)) if len(x) > 9)
        d = re.search(r'"datePublished"\s*:\s*"([^"]+)', texte(b)); return (d.group(1) if d else '?') + ' ' + x[:n]
    except Exception as e: return repr(e)[:120]


def wiki(page, motif, n=5, large=700):
    """Paragraphes d'un article qui parlent de l'affaire, avec les adresses citées : sert seulement à trouver les sources à lire."""
    x = j('https://fr.wikipedia.org/w/api.php?action=parse&prop=wikitext&redirects=1&format=json&page=' + Q(page)); t = x['parse']['wikitext']['*']; out = []
    for p in t.split('\n'):
        if re.search(motif, p, re.I) and len(p) > 80:
            u = re.findall(r'(?:url|lire en ligne)\s*=\s*(https?://[^\s|}\]]+)', p) + re.findall(r'\[(https?://[^\s\]]+)', p); s = re.sub(r'<ref[^>]*/>|<ref.*?</ref>', '', p); s = re.sub(r'\{\{[^{}]*\}\}', '', s); out.append([propre(re.sub(r"\[\[(?:[^|\]]*\|)?([^\]]*)\]\]|'''?", r'\1', s))[:large], u[:7]])
    return out[-n:]



@essai
def wikis():
    P = {'tabarot': ('Philippe Tabarot', 'condamn|mis en examen|mise en examen|relax|non-lieu|enqu[êe]te pr[ée]liminaire|information judiciaire|classée? sans suite|cassation|PNF|parquet'), 'berge': ('Aurore Bergé', 'condamn|mis en examen|mise en examen|relax|non-lieu|enqu[êe]te pr[ée]liminaire|information judiciaire|classée? sans suite|cassation|PNF|parquet'), 'habib': ('Meyer Habib', 'condamn|mis en examen|mise en examen|relax|non-lieu|enqu[êe]te pr[ée]liminaire|information judiciaire|classée? sans suite|cassation|PNF|parquet'), 'leggeri': ('Fabrice Leggeri', 'condamn|mis en examen|mise en examen|relax|non-lieu|enqu[êe]te pr[ée]liminaire|information judiciaire|classée? sans suite|cassation|PNF|parquet'), 'solere': ('Thierry Solère', 'condamn|mis en examen|mise en examen|relax|non-lieu|enqu[êe]te pr[ée]liminaire|information judiciaire|classée? sans suite|cassation|PNF|parquet'), 'rugy': ('François de Rugy', 'condamn|mis en examen|mise en examen|relax|non-lieu|enqu[êe]te pr[ée]liminaire|information judiciaire|classée? sans suite|cassation|PNF|parquet|homard'), 'squarcini': ('Bernard Squarcini', 'condamn|mis en examen|mise en examen|relax|non-lieu|enqu[êe]te pr[ée]liminaire|information judiciaire|classée? sans suite|cassation|PNF|parquet'), 'lagardere': ('Arnaud Lagardère', 'condamn|mis en examen|mise en examen|relax|non-lieu|enqu[êe]te pr[ée]liminaire|information judiciaire|classée? sans suite|cassation|PNF|parquet'), 'khelaifi': ('Nasser al-Khelaïfi', 'condamn|mis en examen|mise en examen|relax|non-lieu|enqu[êe]te pr[ée]liminaire|information judiciaire|classée? sans suite|cassation|PNF|parquet'), 'raoult': ('Didier Raoult', 'condamn|mis en examen|mise en examen|relax|non-lieu|enqu[êe]te pr[ée]liminaire|information judiciaire|classée? sans suite|cassation|PNF|parquet|Ordre des m'), 'boutonnat': ('Dominique Boutonnat', 'condamn|mis en examen|mise en examen|relax|non-lieu|enqu[êe]te pr[ée]liminaire|information judiciaire|classée? sans suite|cassation|PNF|parquet'), 'pierre': ('Abbé Pierre', 'Egaé|témoignages|parquet|commission'), 'huchon': ('Jean-Paul Huchon', 'condamn|mis en examen|mise en examen|relax|non-lieu|enqu[êe]te pr[ée]liminaire|information judiciaire|classée? sans suite|cassation|PNF|parquet'), 'juppe': ('Alain Juppé', 'condamn|mis en examen|mise en examen|relax|non-lieu|enqu[êe]te pr[ée]liminaire|information judiciaire|classée? sans suite|cassation|PNF|parquet'), 'tiberi': ('Jean Tiberi', 'condamn|mis en examen|mise en examen|relax|non-lieu|enqu[êe]te pr[ée]liminaire|information judiciaire|classée? sans suite|cassation|PNF|parquet'), 'flosse': ('Gaston Flosse', 'condamn|mis en examen|mise en examen|relax|non-lieu|enqu[êe]te pr[ée]liminaire|information judiciaire|classée? sans suite|cassation|PNF|parquet'), 'fritch': ('Édouard Fritch', 'condamn|mis en examen|mise en examen|relax|non-lieu|enqu[êe]te pr[ée]liminaire|information judiciaire|classée? sans suite|cassation|PNF|parquet'), 'lbertrand': ('Léon Bertrand', 'condamn|mis en examen|mise en examen|relax|non-lieu|enqu[êe]te pr[ée]liminaire|information judiciaire|classée? sans suite|cassation|PNF|parquet'), 'laabid': ('Mustapha Laabid', 'condamn|mis en examen|mise en examen|relax|non-lieu|enqu[êe]te pr[ée]liminaire|information judiciaire|classée? sans suite|cassation|PNF|parquet'), 'kerbrat': ('Andy Kerbrat', 'condamn|mis en examen|mise en examen|relax|non-lieu|enqu[êe]te pr[ée]liminaire|information judiciaire|classée? sans suite|cassation|PNF|parquet'), 'wauquiez': ('Laurent Wauquiez', 'condamn|mis en examen|mise en examen|relax|non-lieu|enqu[êe]te pr[ée]liminaire|information judiciaire|classée? sans suite|cassation|PNF|parquet|dîner'), 'lecornu': ('Sébastien Lecornu', 'condamn|mis en examen|mise en examen|relax|non-lieu|enqu[êe]te pr[ée]liminaire|information judiciaire|classée? sans suite|cassation|PNF|parquet'), 'xbertrand': ('Xavier Bertrand', 'condamn|mis en examen|mise en examen|relax|non-lieu|enqu[êe]te pr[ée]liminaire|information judiciaire|classée? sans suite|cassation|PNF|parquet'), 'letchimy': ('Serge Letchimy', 'condamn|mis en examen|mise en examen|relax|non-lieu|enqu[êe]te pr[ée]liminaire|information judiciaire|classée? sans suite|cassation|PNF|parquet'), 'kucheida': ('Jean-Pierre Kucheida', 'condamn|mis en examen|mise en examen|relax|non-lieu|enqu[êe]te pr[ée]liminaire|information judiciaire|classée? sans suite|cassation|PNF|parquet'), 'saal': ('Agnès Saal', 'condamn|mis en examen|mise en examen|relax|non-lieu|enqu[êe]te pr[ée]liminaire|information judiciaire|classée? sans suite|cassation|PNF|parquet'), 'gallet': ('Mathieu Gallet', 'condamn|mis en examen|mise en examen|relax|non-lieu|enqu[êe]te pr[ée]liminaire|information judiciaire|classée? sans suite|cassation|PNF|parquet'), 'barbarin': ('Philippe Barbarin', 'condamn|mis en examen|mise en examen|relax|non-lieu|enqu[êe]te pr[ée]liminaire|information judiciaire|classée? sans suite|cassation|PNF|parquet'), 'simian': ('Benoît Simian', 'condamn|mis en examen|mise en examen|relax|non-lieu|enqu[êe]te pr[ée]liminaire|information judiciaire|classée? sans suite|cassation|PNF|parquet'), 'trompille': ('Stéphane Trompille', 'condamn|mis en examen|mise en examen|relax|non-lieu|enqu[êe]te pr[ée]liminaire|information judiciaire|classée? sans suite|cassation|PNF|parquet'), 'bay': ('Nicolas Bay', 'condamn|mis en examen|mise en examen|relax|non-lieu|enqu[êe]te pr[ée]liminaire|information judiciaire|classée? sans suite|cassation|PNF|parquet'), 'mariani': ('Thierry Mariani', 'condamn|mis en examen|mise en examen|relax|non-lieu|enqu[êe]te pr[ée]liminaire|information judiciaire|classée? sans suite|cassation|PNF|parquet'), 'boccaletti': ('Frédéric Boccaletti', 'condamn|mis en examen|mise en examen|relax|non-lieu|enqu[êe]te pr[ée]liminaire|information judiciaire|classée? sans suite|cassation|PNF|parquet'), 'taibi': ('Azzédine Taïbi', 'condamn|mis en examen|mise en examen|relax|non-lieu|enqu[êe]te pr[ée]liminaire|information judiciaire|classée? sans suite|cassation|PNF|parquet'), 'odoul': ('Julien Odoul', 'condamn|mis en examen|mise en examen|relax|non-lieu|enqu[êe]te pr[ée]liminaire|information judiciaire|classée? sans suite|cassation|PNF|parquet'), 'sterin': ('Pierre-Édouard Stérin', 'condamn|mis en examen|mise en examen|relax|non-lieu|enqu[êe]te pr[ée]liminaire|information judiciaire|classée? sans suite|cassation|PNF|parquet'), 'bechu': ('Christophe Béchu', 'condamn|mis en examen|mise en examen|relax|non-lieu|enqu[êe]te pr[ée]liminaire|information judiciaire|classée? sans suite|cassation|PNF|parquet'), 'navarro': ('Robert Navarro', 'condamn|mis en examen|mise en examen|relax|non-lieu|enqu[êe]te pr[ée]liminaire|information judiciaire|classée? sans suite|cassation|PNF|parquet'), 'rebsamen': ('François Rebsamen', 'condamn|mis en examen|mise en examen|relax|non-lieu|enqu[êe]te pr[ée]liminaire|information judiciaire|classée? sans suite|cassation|PNF|parquet'), 'delevoye': ('Jean-Paul Delevoye', 'condamn|mis en examen|mise en examen|relax|non-lieu|enqu[êe]te pr[ée]liminaire|information judiciaire|classée? sans suite|cassation|PNF|parquet'), 'collomb': ('Gérard Collomb', 'condamn|mis en examen|mise en examen|relax|non-lieu|enqu[êe]te pr[ée]liminaire|information judiciaire|classée? sans suite|cassation|PNF|parquet'), 'alexandre': ('Rodolphe Alexandre', 'condamn|mis en examen|mise en examen|relax|non-lieu|enqu[êe]te pr[ée]liminaire|information judiciaire|classée? sans suite|cassation|PNF|parquet'), 'proglio': ('Henri Proglio', 'condamn|mis en examen|mise en examen|relax|non-lieu|enqu[êe]te pr[ée]liminaire|information judiciaire|classée? sans suite|cassation|PNF|parquet'), 'castera': ('Amélie Oudéa-Castéra', 'condamn|mis en examen|mise en examen|relax|non-lieu|enqu[êe]te pr[ée]liminaire|information judiciaire|classée? sans suite|cassation|PNF|parquet'), 'vardon': ('Philippe Vardon', 'condamn|mis en examen|mise en examen|relax|non-lieu|enqu[êe]te pr[ée]liminaire|information judiciaire|classée? sans suite|cassation|PNF|parquet'), 'orpea': ('Emeis', 'condamn|mis en examen|mise en examen|relax|non-lieu|enqu[êe]te pr[ée]liminaire|information judiciaire|classée? sans suite|cassation|PNF|parquet'), 'wildenstein': ('Affaire Wildenstein', 'condamn|mis en examen|mise en examen|relax|non-lieu|enqu[êe]te pr[ée]liminaire|information judiciaire|classée? sans suite|cassation|PNF|parquet'), 'apollonia': ('Affaire Apollonia', 'condamn|mis en examen|mise en examen|relax|non-lieu|enqu[êe]te pr[ée]liminaire|information judiciaire|classée? sans suite|cassation|PNF|parquet'), 'ubisoft': ('Ubisoft', 'condamn|mis en examen|mise en examen|relax|non-lieu|enqu[êe]te pr[ée]liminaire|information judiciaire|classée? sans suite|cassation|PNF|parquet'), 'vinci': ('Vinci (entreprise)', 'condamn|mis en examen|mise en examen|relax|non-lieu|enqu[êe]te pr[ée]liminaire|information judiciaire|classée? sans suite|cassation|PNF|parquet|Qatar'), 'doctolib': ('Doctolib', 'concurrence|amende'), 'atos': ('Atos', 'condamn|mis en examen|mise en examen|relax|non-lieu|enqu[êe]te pr[ée]liminaire|information judiciaire|classée? sans suite|cassation|PNF|parquet'), 'bretigny': ('Accident ferroviaire de Brétigny-sur-Orge', 'condamn|mis en examen|mise en examen|relax|non-lieu|enqu[êe]te pr[ée]liminaire|information judiciaire|classée? sans suite|cassation|PNF|parquet'), 'millas': ('Accident de Millas', 'condamn|mis en examen|mise en examen|relax|non-lieu|enqu[êe]te pr[ée]liminaire|information judiciaire|classée? sans suite|cassation|PNF|parquet'), 'xynthia': ('René Marratier', 'condamn|mis en examen|mise en examen|relax|non-lieu|enqu[êe]te pr[ée]liminaire|information judiciaire|classée? sans suite|cassation|PNF|parquet'), 'rainbow': ('Affaire du Rainbow Warrior', 'bombe|indemnit|condamn|Mitterrand'), 'bisesero': ('Bisesero', 'condamn|mis en examen|mise en examen|relax|non-lieu|enqu[êe]te pr[ée]liminaire|information judiciaire|classée? sans suite|cassation|PNF|parquet'), 'hormone': ("Affaire de l'hormone de croissance", 'condamn|mis en examen|mise en examen|relax|non-lieu|enqu[êe]te pr[ée]liminaire|information judiciaire|classée? sans suite|cassation|PNF|parquet'), 'azf': ("Explosion de l'usine AZF de Toulouse", 'condamn|mis en examen|mise en examen|relax|non-lieu|enqu[êe]te pr[ée]liminaire|information judiciaire|classée? sans suite|cassation|PNF|parquet'), 'elf': ('Affaire Elf', 'condamn|mis en examen|mise en examen|relax|non-lieu|enqu[êe]te pr[ée]liminaire|information judiciaire|classée? sans suite|cassation|PNF|parquet'), 'taiwan': ('Affaire des frégates de Taïwan', 'condamn|mis en examen|mise en examen|relax|non-lieu|enqu[êe]te pr[ée]liminaire|information judiciaire|classée? sans suite|cassation|PNF|parquet'), 'sirli': ('Opération Sirli', 'condamn|mis en examen|mise en examen|relax|non-lieu|enqu[êe]te pr[ée]liminaire|information judiciaire|classée? sans suite|cassation|PNF|parquet'), 'ihu': ('IHU Méditerranée Infection', 'condamn|mis en examen|mise en examen|relax|non-lieu|enqu[êe]te pr[ée]liminaire|information judiciaire|classée? sans suite|cassation|PNF|parquet'), 'polynesie': ('Essais nucléaires français en Polynésie', 'commission|indemnis|Civen|rapport'), 'francedialogue': ('Dialogue franco-russe', 'condamn|mis en examen|mise en examen|relax|non-lieu|enqu[êe]te pr[ée]liminaire|information judiciaire|classée? sans suite|cassation|PNF|parquet'), 'fflgr': ('Noël Le Graët', 'condamn|mis en examen|mise en examen|relax|non-lieu|enqu[êe]te pr[ée]liminaire|information judiciaire|classée? sans suite|cassation|PNF|parquet'), 'chatillon': ('Frédéric Chatillon', 'condamn|mis en examen|mise en examen|relax|non-lieu|enqu[êe]te pr[ée]liminaire|information judiciaire|classée? sans suite|cassation|PNF|parquet'), 'dassault': ('Serge Dassault', 'condamn|mis en examen|mise en examen|relax|non-lieu|enqu[êe]te pr[ée]liminaire|information judiciaire|classée? sans suite|cassation|PNF|parquet'), 'veil': ('Fonds national de développement du sport', 'condamn|mis en examen|mise en examen|relax|non-lieu|enqu[êe]te pr[ée]liminaire|information judiciaire|classée? sans suite|cassation|PNF|parquet'), 'socgen': ('Société générale', 'Libye|LIBOR|convention judiciaire|parquet'), 'casa': ('Crédit agricole SA', 'CumCum|convention judiciaire|parquet|condamn'), 'androcur': ('Acétate de cyprotérone', 'condamn|mis en examen|mise en examen|relax|non-lieu|enqu[êe]te pr[ée]liminaire|information judiciaire|classée? sans suite|cassation|PNF|parquet|méningiome')}
    with ThreadPoolExecutor(5) as x: return dict(zip(P, x.map(lambda v: tenter({'x': lambda: wiki(*v, 3, 430)})['x'], P.values())))


@essai
def poli():
    o = {}
    for u in ('https://poligraph.fr/affaires', 'https://poligraph.fr/affaires?page=2', 'https://poligraph.fr/affaires?page=3', 'https://poligraph.fr/affaires?page=4', 'https://poligraph.fr/affaires?page=5', 'https://poligraph.fr/affaires?page=6', 'https://poligraph.fr/affaires/condamnations?mandat=depute', 'https://poligraph.fr/affaires/condamnations?mandat=gouvernement', 'https://poligraph.fr/affaires/condamnations?mandat=senateur'):
        try:
            if not permis(u): o[u] = 'robots'; continue
            t = texte(telecharger(u, essais=1, delai=60)); o[u] = [propre(html.unescape(re.sub('<[^>]+>', ' ', x)))[:110] for x in re.findall(r'(?s)<h[23]\b[^>]*>(.*?)</h[23]>', t)]
        except Exception as e: o[u] = repr(e)[:80]
    return o


def lancer(g):
    t = time.time()
    try: S[g.__name__] = g()
    except Exception as e:
        import traceback; S[g.__name__] = f'{type(e).__name__} {e}' + traceback.format_exc()[-900:]
    print(g.__name__, round(time.time() - t), 's', file=sys.stderr); S[g.__name__ + '_s'] = round(time.time() - t)


with ThreadPoolExecutor(7) as x: list(x.map(lancer, P))
open('sonde.json', 'w').write('{}'); print(json.dumps(S, ensure_ascii=False, indent=1, default=str))
#
# envoi 128 1798395930
