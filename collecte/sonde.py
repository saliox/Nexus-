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
def art(h):
    time.sleep(1.2)
    try:
        b = telecharger(h, essais=1, delai=60)
        if b[:4] == b'%PDF' or b'%PDF' in b[:20]: return lu(h)
        if b[:2] == b'\x1f\x8b': b = gzip.decompress(b)
        t = re.sub(r'(?s)<(script|style|nav|footer|aside|svg)\b.*?</\1>', ' ', texte(b)); i = t.find('<h1'); t = t[max(i, 0):]; x = ' | '.join(x for x in (propre(html.unescape(re.sub('<[^>]+>', ' ', x))) for x in re.findall(r'(?s)<(?:p|h1|h2|li|time)\b[^>]*>(.*?)</(?:p|h1|h2|li|time)>', t)) if len(x) > 9)
        d = re.search(r'"datePublished"\s*:\s*"([^"]+)', texte(b)); return (d.group(1) if d else '?') + ' ' + (x[:4600] if 'conseil-etat' not in h else x[-7000:])
    except Exception as e: return repr(e)[:120]




@essai
def lus():
    U = ['https://www.europe1.fr/node/269162', 'https://fr.timesofisrael.com/apologie-du-terrorisme-la-procedure-visant-mathilde-panot-classee-sans-suite/', 'https://www.sportbusiness.club/?p=196212', 'https://www.rfi.fr/fr/am%C3%A9riques/20250710-le-p%C3%A9trolier-franco-britannique-perenco-accus%C3%A9-d-avoir-financ%C3%A9-des-paramilitaires-en-colombie', 'https://www.leclubdesjuristes.com/en-bref/jean-marc-morandini-definitivement-condamne-pour-corruption-de-mineurs-13678/', 'https://www.assemblee-nationale.fr/dyn/17/organes/autres-commissions/commissions-enquete/ce-violences-etablissements-scolaires', 'https://www.quechoisir.org/actualite-lasso-de-monsanto-paul-francois-gagne-definitivement-n84187/', 'https://ground.news/article/bernard-laporte-and-mohed-altrad-were-tried-on-appeal-10-years-after-the-case-was-opened', 'https://www.sudradio.fr/societe/betharram-entre-700-et-1-500-eleves-potentiellement-victimes-selon-les-projections-dune-ong', 'https://france3-regions.franceinfo.fr/faits-divers/accident/affaire-notre-dame-de-betharram', 'https://www.humanite.fr/politique/noisy-le-sec/', 'https://www.lefigaro.fr/flash-eco/bouygues-definitivement-condamne-pour-le-chantier-de-l-epr-flamanville-20210112', 'https://www.lefigaro.fr/flash-actu/bretigny-la-sncf-condamnee-a-300-000-euros-d-amende-20221026', 'https://www.lefigaro.fr/conjoncture/helvet-immo-la-condamnation-de-bnp-paribas-personal-finance-confirmee-en-appel-20231128', 'https://www.publicsenat.fr/actualites/politique/agnes-pannier-runacher']
    return {u: art(u)[:3300] for u in U}


@essai
def listes():
    R = {'lyon200': ('environnement/pollution/pfas/', 'Lyon|Arkema|Pierre-B'), 'waq': ('politique/les-republicains/laurent-wauquiez/', '.'), 'lub': ('faits-divers/incendie/incendie-d-un-site-seveso-a-rouen/', 'mise en examen|examen'), 'pan': ('politique/agnes-pannier-runacher/', 'Perenco|HATVP|Disclose|pétrol|conflit'), 'apr': ('politique/gouvernement-d-elisabeth-borne/', 'Pannier'), 'lep2': ('politique/jean-marie-le-pen/', 'condamn'), 'zec': ('faits-divers/producteur-passe-a-tabac-par-des-policiers/', 'condamn|verdict|peine'), 'sncf': ('economie/transports/sncf/', 'Brétigny|condamn'), 'lvmh': ('economie/entreprises/lvmh/', 'Ruffin|Squarcini|espionn'), 'bet': ('societe/education/', 'Bétharram'), 'tel': ('internet/telegram/', 'Durov|enqu')}; out = {}
    for k, (r, mo) in R.items():
        time.sleep(1.2)
        try: t = texte(telecharger('https://www.franceinfo.fr/' + r, essais=1, delai=50))
        except Exception as e: out[k] = repr(e)[:50]; continue
        L, vu = [], set()
        for u, x in re.findall(r'(?s)<a\b[^>]*href="([^"]+_\d{6,8}\.html)"[^>]*>(.*?)</a>', t):
            x = propre(html.unescape(re.sub('<[^>]+>', ' ', x)))
            if u not in vu and len(x) > 25 and re.search(mo, x, re.I): vu.add(u); L.append([u, x[:120]])
        out[k] = [L[:7], art(urllib.parse.urljoin('https://www.franceinfo.fr/', L[0][0]))[:2600] if L else '']
    return out


@essai
def off():
    def pdf(u): return lu(u)[:3600]
    return tenter({'cjip': lambda: liens('https://www.justice.gouv.fr/documentation/bulletin-officiel?', 'LVMH'), 'tel': lambda: liens('https://www.tribunal-de-paris.justice.fr/75/communiques-de-presse-et-discours?page=3', '08-2024|28-08|26-08|Telegram|Durov'), 'siecle': lambda: art('https://paris.tribunal-administratif.fr/decisions-de-justice/dernieres-decisions/l-affaire-du-siecle-l-etat-devra-reparer-le-prejudice-ecologique-dont-il-est-responsable')[:2600], 'ce_gi': lambda: art('https://www.conseil-etat.fr/actualites/generation-identitaire-le-conseil-d-etat-ne-suspend-pas-la-dissolution')[:2600]})


def lancer(g):
    t = time.time()
    try: S[g.__name__] = g()
    except Exception as e:
        import traceback; S[g.__name__] = f'{type(e).__name__} {e}' + traceback.format_exc()[-900:]
    print(g.__name__, round(time.time() - t), 's', file=sys.stderr); S[g.__name__ + '_s'] = round(time.time() - t)


with ThreadPoolExecutor(7) as x: list(x.map(lancer, P))
open('sonde.json', 'w').write('{}'); print(json.dumps(S, ensure_ascii=False, indent=1, default=str))
#
# envoi 90 1798224740
