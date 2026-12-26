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
def art(h, n=6500):
    time.sleep(.4)
    try:
        b = telecharger(h, essais=1, delai=60)
        if b[:4] == b'%PDF' or b'%PDF' in b[:20]: return lu(h)
        if b[:2] == b'\x1f\x8b': b = gzip.decompress(b)
        t = re.sub(r'(?s)<(script|style|nav|footer|aside|svg)\b.*?</\1>', ' ', texte(b)); i = t.find('<h1'); t = t[max(i, 0):]; x = ' | '.join(x for x in (propre(html.unescape(re.sub('<[^>]+>', ' ', x))) for x in re.findall(r'(?s)<(?:p|h1|h2|li|time)\b[^>]*>(.*?)</(?:p|h1|h2|li|time)>', t)) if len(x) > 9)
        d = re.search(r'"datePublished"\s*:\s*"([^"]+)', texte(b)); return (d.group(1) if d else '?') + ' ' + x[:n]
    except Exception as e: return repr(e)[:120]


@essai
def cjipe():
    U = ['https://www.ecologie.gouv.fr/politiques-publiques/convention-judiciaire-dinteret-public-environnementale', 'https://www.ecologie.gouv.fr/politiques-publiques/convention-judiciaire-dinteret-public-cjip', 'https://www.justice.gouv.fr/documentation/bulletin-officiel/conventions-judiciaires-dinteret-public']; R = {}
    for u in U:
        try:
            t = texte(telecharger(u, essais=2, delai=60)); i = t.find('<h1'); k = t.find('.pdf'); R[u] = [len(t), len(re.findall(r'\.pdf', t)), re.sub(r'\s+', ' ', t[max(0, k - 1500):k + 6000]), [[a, propre(html.unescape(re.sub('<[^>]+>', ' ', b)))[:260]] for a, b in re.findall(r'(?s)<a[^>]+href="([^"]+\.pdf[^"]*)"[^>]*>(.*?)</a>', t)][:140]]
        except Exception as e: R[u] = repr(e)[:200]
    return R


@essai
def textes_():
    U = ['https://www.ecologie.gouv.fr/sites/default/files/documents/CJIP_NAPHTACHIMIE_CP_20260526.pdf', 'https://www.seban-associes.avocat.fr/caracterisation-du-delit-decocide-la-difficile-appreciation-de-lelement-intentionnel/', 'https://www.rue89strasbourg.com/strasbourg-justice-condamne-societe-sappe-376990', 'https://www.rue89strasbourg.com/?s=locacil', 'https://www.eau-et-rivieres.org/pontplaincoat-primel-condamnation', 'https://www.eau-et-rivieres.org/actualites', 'https://www.lejournaldesentreprises.com/breve/lentreprise-sappe-condamnee-pour-pollution-de-lair-2134479', 'https://www.ouest-france.fr/societe/justice/pollution-en-vendee-le-methaniseur-de-coex-condamne-a-15-000-euros-damende-apres-deux-affaires-de-rejets-de-digestat-b9ba81e4-fa1e-11f1-8d3c-6c4c1e8f88a2']
    return tenter({u: (lambda u=u: art(u, 14000)) for u in U})


@essai
def temoins():
    import cjip as C
    L = C.conventions(texte(telecharger(C.PAGE))); R = []
    for nom, u, cp in L:
        try: R.append([nom, *C.lire(nom, u, cp)[1:6], C.montants(C.pdf(cp) if cp else '')[:5], C.montants(C.pdf(u))[:5]])
        except Exception as e: R.append([nom, repr(e)[:80]])
    return R


@essai
def ehpad_():
    import ehpad as E
    R = {}
    L = json.loads(telecharger(E.A + '5fc113baffccb502d3fe204e/'))['resources']; T = {}
    for x in L:
        n = x['url'].rsplit('/', 1)[-1]
        if re.search(r'ehpad-(2025|2026)\d*-brute', n) :
            try:
                t = texte(telecharger(x['url'], delai=120)); P = E.prix(t); D = Counter(v[2][:7] for v in P.values()); R[n + ' ' + x['url'].split('/')[-2]] = [t.count('\n'), len(P), len(set(P) - set(T)), D.most_common(6), t[:60]]; T.update(P)
            except Exception as e: R[n] = repr(e)[:150]
    R['total'] = len(T); return R


@essai
def vacants_():
    import vacants as V
    c = V.collecter().annexes['cache']; return [c['ans'], len(c['C']), c['C'].get('14258'), c['C'].get('14061')]


def lancer(g):
    t = time.time()
    try: S[g.__name__] = g()
    except Exception as e:
        import traceback; S[g.__name__] = f'{type(e).__name__} {e}' + traceback.format_exc()[-900:]
    print(g.__name__, round(time.time() - t), 's', file=sys.stderr); S[g.__name__ + '_s'] = round(time.time() - t)


with ThreadPoolExecutor(7) as x: list(x.map(lancer, P))
open('sonde.json', 'w').write('{}'); print(json.dumps(S, ensure_ascii=False, indent=1, default=str))
#
# envoi 110 1798271521
