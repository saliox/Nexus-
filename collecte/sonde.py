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


U = {'olive': 'https://www.franceinfo.fr/politique/le-depute-karl-olive-condamne-a-huit-mois-de-prison-avec-sursis-pour-prise-illegale-d-interets_6904985.html', 'olive2': 'https://www.humanite.fr/politique/macronie/le-depute-karl-olive-condamne-pour-prise-illegale-dinterets', 'falco3': 'https://france3-regions.franceinfo.fr/provence-alpes-cote-d-azur/var/toulon/detournements-de-fonds-publics-15-mois-de-prison-avec-sursis-et-trois-ans-d-ineligibilite-requis-contre-hubert-falco-ex-maire-de-toulon-3468785.html', 'falco4': 'https://france3-regions.franceinfo.fr/provence-alpes-cote-d-azur/var/toulon/l-ancien-maire-de-toulon-hubert-falco-de-nouveau-renvoye-devant-la-justice-pour-detournements-de-fonds-publics-3446508.html', 'foulon2': 'https://www.franceinfo.fr/elections/le-maire-d-arcachon-regrette-d-avoir-insulte-son-adversaire-ecologiste-mais-denonce-un-coup-monte_7877249.html', 'dalon': 'https://www.20minutes.fr/lille/1480787-20141114-ps-calais-gerard-dalongeville-condamne-jette-eponge', 'baupin': 'https://www.franceinfo.fr/politique/affaire/affaire-denis-baupin/denis-baupin-perd-son-proces-en-diffamation-contre-les-medias-et-ses-accusatrices_3406011.html', 'bardella_co': 'https://www.franceinfo.fr/politique/jordan-bardella/propos-antisemites-attribues-a-jordan-bardella-il-ne-peut-pas-plaider-l-erreur-de-jeunesse-martele-le-co-auteur-de-l-enquete-de-mediapart_8301168.html', 'bardella_pl': 'https://www.franceinfo.fr/politique/jordan-bardella/le-president-du-rassemblement-national-jordan-bardella-porte-plainte-pour-faux-et-usage-de-faux-apres-les-accusations-d-antisemitisme-portees-par-mediapart_8279252.html', 'ferrand': 'https://www.franceinfo.fr/faits-divers/le-maire-du-barcares-dans-les-pyrenees-orientales-mis-en-examen-notamment-pour-corruption-et-favoritisme-bientot-libere-sous-caution_6870944.html'}


def art(h):
    try:
        b = telecharger(h, essais=1, delai=60)
        if b[:4] == b'%PDF' or b'%PDF' in b[:20]: return lu(h)
        if b[:2] == b'\x1f\x8b': b = gzip.decompress(b)
        t = re.sub(r'(?s)<(script|style|nav|footer|aside|svg)\b.*?</\1>', ' ', texte(b)); i = t.find('<h1'); t = t[max(i, 0):]; x = ' | '.join(x for x in (propre(html.unescape(re.sub('<[^>]+>', ' ', x))) for x in re.findall(r'(?s)<(?:p|h1|h2|li|time)\b[^>]*>(.*?)</(?:p|h1|h2|li|time)>', t)) if len(x) > 9)
        d = re.search(r'"datePublished"\s*:\s*"([^"]+)', texte(b)); return (d.group(1) if d else '?') + ' ' + (x[:4600] if 'conseil-etat' not in h else x[-7000:])
    except Exception as e: return repr(e)[:120]



@essai
def textes():
    with ThreadPoolExecutor(6) as x: return dict(zip(U, x.map(art, U.values())))



R = {'fd': 'https://www.franceinfo.fr/politique/jordan-bardella/', 'aub': 'https://www.franceinfo.fr/faits-divers/effondrement-d-immeubles-a-marseille/', 'mun': 'https://www.franceinfo.fr/elections/municipales/', 'arc': 'https://www.franceinfo.fr/nouvelle-aquitaine/gironde/arcachon/', 'just2': 'https://www.franceinfo.fr/societe/affaire/', 'j3': 'https://www.franceinfo.fr/societe/justice/2.html', 'j4': 'https://www.franceinfo.fr/societe/justice/3.html', 'j5': 'https://www.franceinfo.fr/societe/affaire/2.html', 'police': 'https://www.franceinfo.fr/faits-divers/police/violences-policieres/', 'ent': 'https://www.franceinfo.fr/economie/entreprises/2.html'}


@essai
def listes():
    def f(h):
        try: t = texte(telecharger(h, essais=1, delai=40))
        except Exception as e: return repr(e)[:60]
        o, vu = [], set()
        for u, x in re.findall(r'(?s)<a\b[^>]*href="([^"]+)"[^>]*>(.*?)</a>', t):
            x = propre(html.unescape(re.sub('<[^>]+>', ' ', x)))[:170]
            if len(x) > 34 and u not in vu and re.search(r'condamn|relax|enqu|class|garde|examen|proc|plainte|Mediapart|messages', x): vu.add(u); o.append([u, x])
        return o[:40]
    return {k: f(h) for k, h in R.items()}


def lancer(g):
    t = time.time()
    try: S[g.__name__] = g()
    except Exception as e:
        import traceback; S[g.__name__] = f'{type(e).__name__} {e}' + traceback.format_exc()[-900:]
    print(g.__name__, round(time.time() - t), 's', file=sys.stderr); S[g.__name__ + '_s'] = round(time.time() - t)


with ThreadPoolExecutor(7) as x: list(x.map(lancer, P))
open('sonde.json', 'w').write('{}'); print(json.dumps(S, ensure_ascii=False, indent=1, default=str))
#
