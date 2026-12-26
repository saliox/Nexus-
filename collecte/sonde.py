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


@essai
def textes_():
    U = ['https://www.publicsenat.fr/actualites/politique/soumission-chimique-lancien-senateur-joel-guerriau-condamne-a-4-ans-de-prison-va-faire-appel', 'https://www.actu-juridique.fr/penal/la-version-ubuesque-de-lex-senateur-j-guerriau-ecartee-4-ans-de-prison-dont-18-mois-ferme/', 'https://www.dhnet.be/dernieres-depeches/2026/11/24/mort-de-nahel-la-justice-confirme-en-appel-le-renvoi-du-policier-pour-meurtre-BGLS2WMQK5FZXIWQDTEYIPHZKY/', 'https://www.infosyvelines.fr/articles/poissy-policier-qui-tue-olivio-gomes-condamne-huit-ans', 'https://www.cours-appel.justice.fr/sites/default/files/2026-03/20260305_CP_Affaire_NAHEL.pdf', 'https://www.publicsenat.fr/actualites/politique/soiree-macron-a-las-vegas-fin-des-investigations-vers-une-mise-hors-de-cause-de', 'https://www.sudradio.fr/societe/lavocat-juan-branco-accuse-de-viols-obtient-un-non-lieu']
    return tenter({u: (lambda u=u: art(u, 5000)) for u in U})


@essai
def cherche():
    B = {'franceinfo': 'https://www.franceinfo.fr/recherche/?request=%s', '20min': 'https://www.20minutes.fr/search?q=%s', 'senat': 'https://www.publicsenat.fr/recherche?recherche=%s', 'e1': 'https://www.europe1.fr/recherche?q=%s', 'aj': 'https://www.actu-juridique.fr/?s=%s', 'cdj': 'https://www.leclubdesjuristes.com/?s=%s', 'gf': 'https://www.lagazettefrance.fr/recherche?q=%s', 'lcp': 'https://lcp.fr/recherche?search=%s', 'dalloz': 'https://www.dalloz-actualite.fr/search?keys=%s', 'moniteur': 'https://www.maire-info.com/recherche?q=%s'}
    N = {'Griset': 'Alain Griset', 'Lagarde': 'Jean-Christophe Lagarde', 'nicaud': 'Muriel Pénicaud', 'Abad': 'Damien Abad', 'Olive': 'Karl Olive', 'Dussopt': 'Olivier Dussopt', 'Laporte': 'Bernard Laporte', 'Avia': 'Laetitia Avia', 'Cambad': 'Jean-Christophe Cambadélis', 'Elimas': 'Nathalie Elimas', 'Lansade': 'Marc-Etienne Lansade', 'Jacobelli': 'Laurent Jacobelli', 'Schiappa': 'fonds Marianne', 'Ciotti': 'Eric Ciotti enquête', 'Bechter': 'Jean-Pierre Bechter', 'Benbassa': 'Esther Benbassa', 'Moudenc': 'Jean-Luc Moudenc', 'Durov': 'Pavel Durov', 'Foulon': 'Yves Foulon', 'Bridey': 'Jean-Jacques Bridey', 'Mélenchon': 'Lachaud Bompard condamnation perquisition'}
    R = {}
    def un(b):
        o = {}
        for nom, q in N.items():
            u = B[b] % Q(q)
            if not permis(u): return {'robots': 'refus'}
            try:
                t = texte(telecharger(u, essais=1, delai=40)); L = []
                for h, x in re.findall(r'(?s)<a\b[^>]*href="([^"#]+)"[^>]*>(.*?)</a>', t):
                    x = propre(html.unescape(re.sub('<[^>]+>', ' ', x)))
                    if len(x) > 25 and nom.lower() in x.lower() and re.search(r'condamn|relax|appel|cassation|juge|proc[èe]s|non-lieu|justice|class|examen|enqu', x, re.I): L.append([x[:170], h[-110:]])
                o[nom] = L[:9]
            except Exception as e: o[nom] = repr(e)[:70]
            time.sleep(1)
        return o
    with ThreadPoolExecutor(8) as p: R = dict(zip(B, p.map(un, B)))
    return R


@essai
def liens_():
    import controle as C
    from pathlib import Path
    ou = {}
    for nom, d in C.documents():
        for u in C.adresses(d): ou.setdefault(u, []).append(nom)
    H = {}
    for u in ou: H.setdefault(u.split('/')[2], []).append(u)
    def hote(L):
        o = []
        for u in L:
            try:
                with C.urlopen(C.Request(u, headers=C.UA), timeout=25) as r: r.read(1); f = r.geturl(); s = 'déplacé' if u.rstrip('/').count('/') > 2 and f.rstrip('/').count('/') <= 2 else 'ok'
            except C.HTTPError as e: s = e.code
            except Exception as e: s = type(e).__name__
            o.append([s, u]); time.sleep(.5)
        return o
    with ThreadPoolExecutor(40) as p: T = [x for L in p.map(hote, H.values()) for x in L]
    return {'n': len(T), 'bilan': Counter(str(s) for s, u in T).most_common(), 'pb': [[s, u, ou[u][:2]] for s, u in T if s in (404, 410, 'déplacé')]}


def lancer(g):
    t = time.time()
    try: S[g.__name__] = g()
    except Exception as e:
        import traceback; S[g.__name__] = f'{type(e).__name__} {e}' + traceback.format_exc()[-900:]
    print(g.__name__, round(time.time() - t), 's', file=sys.stderr); S[g.__name__ + '_s'] = round(time.time() - t)


with ThreadPoolExecutor(7) as x: list(x.map(lancer, P))
open('sonde.json', 'w').write('{}'); print(json.dumps(S, ensure_ascii=False, indent=1, default=str))
#
# envoi 112 1798291964
