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
def wiki(page, motif, n=5, large=900):
    """Paragraphes d'un article qui parlent de l'affaire, avec les adresses citées : sert seulement à trouver les sources à lire."""
    x = j('https://fr.wikipedia.org/w/api.php?action=parse&prop=wikitext&redirects=1&format=json&page=' + Q(page)); t = x['parse']['wikitext']['*']; out = []
    for p in t.split('\n'):
        if re.search(motif, p, re.I) and len(p) > 80:
            u = re.findall(r'(?:url|lire en ligne)\s*=\s*(https?://[^\s|}\]]+)', p) + re.findall(r'\[(https?://[^\s\]]+)', p); s = re.sub(r'<ref[^>]*/>|<ref.*?</ref>', '', p); s = re.sub(r'\{\{[^{}]*\}\}', '', s); out.append([propre(re.sub(r"\[\[(?:[^|\]]*\|)?([^\]]*)\]\]|'''?", r'\1', s))[:large], u[:6]])
    return out[:n]


W = {'olive': ('Karl Olive', 'condamn|appel|relax|prise illégale'), 'penicaud': ('Muriel Pénicaud', '2023|2024|2025|2026|renvoy|non-lieu|procès'), 'camba': ('Jean-Christophe Cambadélis', 'cassation|2025|2026'), 'bechter': ('Corbeil-Essonnes', 'Bechter|cassation'), 'lansade': ('Marc-Étienne Lansade', 'cassation|2025|2026|condamn'), 'baupin': ('Denis Baupin', 'class|prescri|2017|appel'), 'elimas': ('Nathalie Élimas', '2025|2026|appel'), 'falco': ('Hubert Falco', '2026|beau-fils|délibéré'), 'ruas': ("Effondrements de la rue d'Aubagne", 'appel|2025|2026|délibéré|condamn'), 'moudenc': ('Jean-Luc Moudenc', '2025|2026|Anticor|class'), 'briois': ('Steeve Briois', '2024|2025|2026|appel'), 'benbassa': ('Esther Benbassa', '2025|2026|appel|prud'), 'orpea': ('Orpea', '2025|2026|renvoy|procès|mis en examen'), 'emeis': ('Emeis', '2025|2026|procès|examen'), 'delogu': ('Sébastien Delogu', 'outrage|novembre 2026|2026'), 'foulon': ('Yves Foulon', '2026|enquête|class|condamn'), 'morano': ('Nadine Morano', '2018|non-lieu|immunité|condamn'), 'firmin': ('Agnès Firmin-Le Bodo', '2024|2025|2026'), 'sanchez': ('Julien Sanchez', 'CEDH|européenne|2023'), 'moutouh': ('Hugues Moutouh', '2026|examen|fuite'), 'chenu': ('Sébastien Chenu', '2026|enquête|Denain'), 'beaurain': ('José Beaurain', '2026|enquête'), 'solere': ('Thierry Solère', '2025|2026|renvoy|procès|non-lieu'), 'gerin': ('Alain Ferrand', '2025|2026|condamn|examen'), 'bay': ('Nicolas Bay', 'condamn|relax|2026'), 'jadot': ('Christophe Béchu', '2026|enquête|class'), 'bardella': ('Jordan Bardella', 'enquête|class|plainte'), 'attal': ('Gabriel Attal', 'enquête|plainte|class'), 'glucks': ('Raphaël Glucksmann', 'enquête|plainte|condamn'), 'tondelier': ('Marine Tondelier', 'plainte|condamn|relax'), 'roussel': ('Fabien Roussel', '2026|class|enquête'), 'rn2': ('Rassemblement national', 'ID|parquet européen|perquisition')}


@essai
def pages():
    with ThreadPoolExecutor(5) as x: return dict(zip(W, x.map(lambda v: tenter({'a': lambda: wiki(*v, n=7, large=900)}), W.values())))


def lancer(g):
    t = time.time()
    try: S[g.__name__] = g()
    except Exception as e:
        import traceback; S[g.__name__] = f'{type(e).__name__} {e}' + traceback.format_exc()[-900:]
    print(g.__name__, round(time.time() - t), 's', file=sys.stderr); S[g.__name__ + '_s'] = round(time.time() - t)


with ThreadPoolExecutor(7) as x: list(x.map(lancer, P))
open('sonde.json', 'w').write('{}'); print(json.dumps(S, ensure_ascii=False, indent=1, default=str))
#
