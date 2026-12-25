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
def dep(u, d=240): return telecharger(u, essais=1, delai=d)
def court(x, n=5): return {k: (list(v.items())[:n] if isinstance(v, dict) else v[:n] if isinstance(v, list) else v) for k, v in x.items()}


@essai
def c_medecins():
    import medecins; r = medecins.collecter(None); c = r.annexes['cache']; return [r.notes, str(court(c))[:2600], c['C'].get('61006'), c['C'].get('75056')]


@essai
def c_impots():
    import impots_locaux as m; r = m.collecter(None); c = r.annexes['cache']; return [r.notes, c['M'], c['C'].get('61006'), c['C'].get('14258'), len(json.dumps(c))]


@essai
def c_pest():
    import pesticides as m; r = m.collecter(None); c = r.annexes['cache']; return [r.notes, c['total'], c['classes'][c['ans'][-1]], c['classes'][c['ans'][0]], c['fonctions'], c['substances'][:12], c['deps'].get('61'), len(json.dumps(c))]


@essai
def c_prox():
    import proximite as m; r = m.collecter(None); c = r.annexes['cache']; return [r.notes, list(c['P'].items())[:4], sum(v[0] for v in c['P'].values()), c['G'].get('61006'), c['P'].get('61|argentan')]


@essai
def c_votes():
    import votes_passes as m; r = m.collecter(None); c = r.annexes['cache']; return [r.notes, {s: [x['N'][:5], x['fr'][:5], x['C'].get('61006')] for s, x in c['X'].items()}, len(json.dumps(c))]


@essai
def c_nom():
    import nominations as m; r = m.collecter(None); c = r.annexes['cache']; K = sorted(c['C'].items(), key=lambda x: x[1][0]); return [r.notes, len(c['C']), len(c['D']), Counter(v[0][:4] for v in c['D'].values()), Counter(v[0][:4] for v in c['C'].values()), K[:4], K[-6:], random_(list(c['D'].values()), 45), len(json.dumps(c))]
def random_(L, n):
    import random; random.seed(3); return random.sample(L, min(n, len(L)))


@essai
def c_sages():
    import sages as m; r = m.collecter(); return [r.notes, [x[:6] for x in r.annexes['membres']][:14], [x[:6] for x in r.annexes['membres'] if not x[4]][:8], Counter(x[4] for x in r.annexes['membres'])]


@essai
def c_voisins():
    import voisins as m; r = m.collecter(None); c = r.annexes['cache']; return [r.notes, {k: [x['an'], x['V']['FR'].get(x['an']), x['V'].get('EU27_2020', {}).get(x['an']), len(x['V'])] for k, x in c['X'].items()}]


@essai
def prison():
    from tableur import Classeur; w = Classeur(dep('https://www.justice.gouv.fr/sites/default/files/2026-10/STMF_2026_10_1.xlsx')); return {n: [[str(c)[:44] for c in l[:11] if c] for l in list(w.lignes(n))[:7]] for n in w.noms() if n.startswith('t_') or n == 'Sommaire'}


@essai
def acpr():
    B = 'https://acpr.banque-france.fr'; L = []
    for p in (1, 2, 3, 4):
        try: L += re.findall(r'<loc>([^<]+)', texte(dep(B + '/sitemaps/acpr/sitemap.xml?page=%d' % p)))
        except Exception: break
    c = sorted({u for u in L if '/fr/communiques-de-presse/' in u and 'sanction' in u}); d = sorted({u for u in L if 'decision-de-la-commission-des-sanctions' in u and '/fr/' in u}); return [len(L), len(c), len(d), [u[-90:] for u in d[-8:]], art0(c[0])[:1500], art0(c[1])[:900]]
def art0(h):
    t = re.sub(r'(?s)<(script|style|nav|footer|aside|svg|header)\b.*?</\1>', ' ', texte(dep(h))); return re.sub(r'\s+', ' ', html.unescape(re.sub('<[^>]+>', ' ', t[max(0, t.find('<h1')):])))


@essai
def agf():
    f = '/tmp/x.pdf'; open(f, 'wb').write(dep('https://www.agfpn.fr/pdfs/rapport-agfpn-2025-vf.pdf')); t = re.sub(r'[ ]{3,}', '   ', subprocess.run(['pdftotext', '-layout', f, '-'], capture_output=True, text=True).stdout); L = t.splitlines(); return [l[:190] for l in L if re.search(r'^\s*(CFDT|CGT|CGT.FO|CFTC|CFE.CGC|UNSA|SOLIDAIRES|MEDEF|LES ENTREPRENEURS|U2P|FNSEA|UDES|FESAC|TOTAL)\b.*\d', l)][:60]


def lancer(g):
    t = time.time()
    try: S[g.__name__] = g()
    except Exception as e:
        import traceback; S[g.__name__] = f'{type(e).__name__} {e}' + traceback.format_exc()[-900:]
    print(g.__name__, round(time.time() - t), 's', file=sys.stderr); S[g.__name__ + '_s'] = round(time.time() - t)


with ThreadPoolExecutor(7) as x: list(x.map(lancer, P))
open('sonde.json', 'w').write('{}'); print(json.dumps(S, ensure_ascii=False, indent=1, default=str))
#
# envoi 84 1798222957
