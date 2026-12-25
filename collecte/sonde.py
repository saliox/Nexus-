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
def dep(u): return telecharger(u, essais=1, delai=240)
def champs(b, enc='utf-8', sep=None):
    t = b[:200000].decode(enc, 'replace'); L = t.splitlines()[:4]; return [x[:900] for x in L]


@essai
def gaspar():
    b = dep('https://files.georisques.fr/GASPAR/gaspar.zip'); z = zipfile.ZipFile(io.BytesIO(b)); return [len(b), [[n.filename, n.file_size, champs(z.open(n).read(3000))[:3]] for n in z.infolist()]]


@essai
def irep():
    b = dep('https://files.georisques.fr/irep/2024.zip'); z = zipfile.ZipFile(io.BytesIO(b)); return [len(b), [[n.filename, n.file_size, champs(z.open(n).read(3000))[:3]] for n in z.infolist()]]


@essai
def drees():
    B = 'https://data.drees.solidarites-sante.gouv.fr/api/explore/v2.1/catalog/datasets/'
    def f(i):
        d = j(B + i); a = j(B + i + '/attachments'); return [d['has_records'], d['metas']['default'].get('records_count'), [x['name'] for x in d['fields']][:40], [[x['metas'].get('title') or x['metas'].get('id'), x['href'], x['metas'].get('mime-type')] for x in a.get('attachments', [])][:14]]
    return tenter({i: (lambda i=i: f(i)) for i in ['530_l-accessibilite-potentielle-localisee-apl', 'fichier_maternites_112021', 'graphique-1-evolution-du-nombre-de-lits-et-de-places-au-31-decembre-depuis-fin-2013', 'la-demographie-des-professionnels-de-sante-depuis-2012', '708_bases-statistiques-sae', 'dd_effectifs_medecins_en_activite_2012-a-2026']})


@essai
def taxe():
    d = j(EC + 'fiscalite-locale-des-particuliers'); r = j(EC + 'fiscalite-locale-des-particuliers/records?limit=1&order_by=exercice%20desc'); y = j(EC + 'fiscalite-locale-des-particuliers/records?select=exercice,count(*)%20as%20n&group_by=exercice&limit=20'); return [[[x['name'], x['label']] for x in d['fields']], r['results'], y['results']]


@essai
def prison():
    d = j('https://www.data.gouv.fr/api/1/datasets/6af08dbbd098ad5b525346cb/'); L = liens('https://www.justice.gouv.fr/documentation/etudes-et-statistiques/au-1er-octobre-2026-7-personnes-detenues', 'pdf|xls|csv|ods|statist'); t = texte(telecharger('https://www.justice.gouv.fr/documentation/etudes-et-statistiques/au-1er-octobre-2026-7-personnes-detenues')); return [[[r['title'], r['format'], r['url']] for r in d['resources']], L, re.findall(r'href="([^"]+\.(?:pdf|xlsx?|csv|ods|zip))"', t)[:12]]


@essai
def pm():
    d = j('https://www.data.gouv.fr/api/1/datasets/5369986ba3a729239d204f55/'); return [[r['title'], r['format'], r['url']] for r in d['resources']][:8]


@essai
def fs():
    d = j('https://www.data.gouv.fr/api/1/datasets/62503e25bc0f6370f4a651ce/'); o = [[r['title'], r['format'], r['url']] for r in d['resources']]; return [o, champs(dep(o[1][2]))[:2]]


@essai
def bnvd():
    d = j('https://www.data.gouv.fr/api/1/datasets/5d834121634f414ba39e92d2/'); o = [[r['title'][:60], r['format'], (r.get('filesize') or 0) // 1000, r['url'][-60:]] for r in d['resources']]; b = gzip.decompress(dep(d['resources'][0]['url'])); return [len(o), o[:14], len(b), champs(b)]


@essai
def acpr():
    B = 'https://acpr.banque-france.fr'; return tenter({'liste': lambda: liens(B + '/fr/nos-missions/sanctionner-les-manquements', 'décision|sanction'), 'pub': lambda: liens(B + '/fr/publications-et-statistiques/publications?category%5B%5D=sanctions', 'sanction'), 'rech': lambda: liens(B + '/fr/publications-et-statistiques/publications?search_api_fulltext=commission+des+sanctions', 'sanction'), 'une': lambda: lu(B + '/fr/publications-et-statistiques/publications/decision-de-la-commission-des-sanctions-ndeg-2025-04-du-22-decembre-2026-legard-de-la-banque-postale')[:2500]})


@essai
def cc():
    B = 'https://www.conseil-constitutionnel.fr'; t = texte(telecharger(B + '/les-membres')); L = re.findall(r'href="(/[^"]*(?:membre|president|liste)[^"]*)"', t); return [list(dict.fromkeys(L))[:40], tenter({'l': lambda: lu(B + '/les-membres/liste-des-membres')[:800], 'l2': lambda: lu(B + '/les-membres/liste-des-membres-depuis-1959')[:800], 'a': lambda: liens(B + '/les-membres/anciens-membres', 'nommé|membre')})]


@essai
def jorf():
    t = texte(telecharger('https://echanges.dila.gouv.fr/OPENDATA/JORF/', delai=60)); L = re.findall(r'href="([^"]+\.tar\.gz)"[^\n]*?(\d[\d.]*[KMG])', t); import tarfile; out = [len(L), L[:3], L[-2:]]
    b = dep('https://echanges.dila.gouv.fr/OPENDATA/JORF/JORF_20261223-220122.tar.gz'); z = tarfile.open(fileobj=io.BytesIO(b)); N = z.getnames(); X = []
    for m in z.getmembers():
        if '/texte/version/' in m.name and m.name.endswith('.xml'):
            s = z.extractfile(m).read().decode('utf-8', 'replace'); ti = re.search(r'(?s)<TITREFULL>(.*?)</TITREFULL>', s); X.append([m.name[-24:], (ti.group(1) if ti else '')[:160]])
    c = [x for x in X if re.search('cabinet|nomination', x[1], re.I)]; s = ''
    for m in z.getmembers():
        if c and c[0][0][:20] in m.name: s += m.name + '\n' + z.extractfile(m).read().decode('utf-8', 'replace')[:1800]
    return [out, len(N), len(X), c[:14], s[:3600]]


@essai
def agfpn():
    t = lu_long('https://www.agfpn.fr/pdfs/rapport-agfpn-2025-vf.pdf'); return [len(t), [t[max(0, m.start() - 300):m.start() + 900] for m in list(re.finditer(r'CFDT', t))[3:40:8]]]


def lu_long(h):
    f = '/tmp/x.pdf'; open(f, 'wb').write(telecharger(h, essais=1, delai=90)); return re.sub(r'[ ]+', ' ', subprocess.run(['pdftotext', '-layout', f, '-'], capture_output=True, text=True).stdout)

def lancer(g):
    t = time.time()
    try: S[g.__name__] = g()
    except Exception as e:
        import traceback; S[g.__name__] = f'{type(e).__name__} {e}' + traceback.format_exc()[-900:]
    print(g.__name__, round(time.time() - t), 's', file=sys.stderr); S[g.__name__ + '_s'] = round(time.time() - t)


with ThreadPoolExecutor(7) as x: list(x.map(lancer, P))
open('sonde.json', 'w').write('{}'); print(json.dumps(S, ensure_ascii=False, indent=1, default=str))
#
