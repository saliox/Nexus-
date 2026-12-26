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
def ods(base, q, n=8):
    x = j('https://%s/api/explore/v2.1/catalog/datasets?limit=%d&where=%s' % (base, n, Q('search("%s")' % q))); return [[d['dataset_id'], d['metas']['default'].get('title'), d['metas']['default'].get('modified', '')[:10], d['metas']['default'].get('records_count'), [f['name'] for f in d['fields']][:30]] for d in x['results']]
def rec(base, ds, n=2, plus=''):
    return j('https://%s/api/explore/v2.1/catalog/datasets/%s/records?limit=%d%s' % (base, ds, n, plus))['results']



def art(h, n=6500):
    time.sleep(1.25 if 'franceinfo' in h else .4)
    try:
        b = telecharger(h, essais=1, delai=60)
        if b[:4] == b'%PDF' or b'%PDF' in b[:20]: return lu(h)
        if b[:2] == b'\x1f\x8b': b = gzip.decompress(b)
        t = re.sub(r'(?s)<(script|style|nav|footer|aside|svg)\b.*?</\1>', ' ', texte(b)); i = t.find('<h1'); t = t[max(i, 0):]; x = ' | '.join(x for x in (propre(html.unescape(re.sub('<[^>]+>', ' ', x))) for x in re.findall(r'(?s)<(?:p|h1|h2|li|time)\b[^>]*>(.*?)</(?:p|h1|h2|li|time)>', t)) if len(x) > 9)
        d = re.search(r'"datePublished"\s*:\s*"([^"]+)', texte(b)); x = x.split('Vous pouvez désormais privilégier')[0]; return (d.group(1) if d else '?') + ' ' + x[:n]
    except Exception as e: return repr(e)[:120]



def rs(i, m=None):
    d = j('https://www.data.gouv.fr/api/1/datasets/%s/' % i); return [d['title'], d['last_update'][:10], [[r['title'][:110], r['url'], (r.get('created_at') or '')[:10], (r.get('description') or '')[:140]] for r in d['resources'] if not m or re.search(m, r['title'] + r['url'], re.I)][:40]]


def csvt(u, n=1500, lu_=9000):
    with urlopen(Request(u, headers=UA), timeout=60) as r: b = r.read(lu_)
    if b[:2] == b'\x1f\x8b':
        import zlib; b = zlib.decompressobj(31).decompress(b)
    return b[:n].decode('utf-8', 'replace')



@essai
def pages_():
    U = ['https://www.va-infos.fr/2026/12/11/laurent-degallaix-arrive-devant-la-cour-dappel-de-douai-ce-lundi-14-et-mardi-15-decembre/', 'https://www.va-infos.fr/2026/12/16/1-an-de-prison-avec-sursis-et-2-ans-dineligibilite-requis-contre-laurent-degallaix-a-la-cour-dappel-de-douai/', 'https://info.fr/valenciennes-tribunal-administratif-lille-demission-office-laurent-degallaix/', 'https://info.fr/prise-illegale-interets-hcl-carole-burillon-elue-aulas-condamnee/', 'https://www.lagazettefrance.fr/article/intox-sur-garrido-et-corbiere-proces-requis-contre-lagarde-pour-escroquerie-en-bande-organisee', 'https://www.parlons-politique.fr/analyses-opinions/fausse-accusation-contre-garrido-et-corbiere-le-proces-devra-etablir-le-role-de-chacun-au-dela-des-rivalites-electorales_29982/', 'https://www.sudradio.fr/societe/intox-sur-garrido-et-corbiere-proces-ordonne-contre-lagarde-son-ancien-chauffeur-et-un-ex-policier/', 'https://www.franceinfo.fr/politique/rn/', 'https://www.franceinfo.fr/france/centre-val-de-loire/loiret/', 'https://www.lesaf.org/']
    def l(u):
        t = texte(telecharger(u, essais=1, delai=50)); return [art(u, 9000), [[x, propre(html.unescape(re.sub('<[^>]+>', ' ', y)))[:150]] for x, y in re.findall(r'(?s)<a[^>]*href="([^"]+)"[^>]*>(.*?)</a>', t) if re.search('moutouh|montargis|prefet|lagarde|degallaix', x, re.I)][:14]]
    return tenter({u: (lambda u=u: l(u)) for u in U})


@essai
def infos():
    o = {}
    for r, m in (('france/centre-val-de-loire/loiret/', 'Moutouh|préfet|Montargis'), ('politique/rn/', 'Moutouh|préfet|enquête|condamn|Montargis'), ('faits-divers/police/violences-policieres/', '.'), ('faits-divers/police/violences-policieres/2.html', '.'), ('politique/les-republicains/', 'enquête|condamn|jug|mis en examen|soup'), ('politique/lfi/', 'enquête|condamn|mis en examen|soup'), ('politique/reconquete/', 'enquête|condamn|jug|soup'), ('politique/edouard-philippe/', 'enquête|soup|perquis|juge'), ('politique/bruno-retailleau/', 'enquête|soup|plainte'), ('societe/education/', 'Bétharram|violences|enquête'), ('sante/hopital/', 'enquête|condamn|scandale'), ('economie/entreprises/', 'enquête|condamn|amende|fraude|justice'), ('economie/fraude/', '.')):
        try:
            x = texte(telecharger('https://www.franceinfo.fr/' + r, essais=1, delai=50)); L = []
            for u, y in re.findall(r'(?s)<a\b[^>]*href="([^"]+_\d{6,8}\.html)"[^>]*>(.*?)</a>', x):
                y = propre(html.unescape(re.sub('<[^>]+>', ' ', y)))
                if len(y) > 25 and re.search(m, y, re.I) and u not in [z[0] for z in L]: L.append([u, y[:190]])
            o[r] = L[:16]
        except Exception as e: o[r] = repr(e)[:60]
        time.sleep(1.3)
    lus = {}
    for u, y in [z for k in ('france/centre-val-de-loire/loiret/', 'politique/rn/') for z in o.get(k) or [] if isinstance(z, list) and re.search('Moutouh|préfet|Montargis', z[1], re.I)][:6] + [z for k in ('faits-divers/police/violences-policieres/', 'faits-divers/police/violences-policieres/2.html') for z in o.get(k) or [] if isinstance(z, list) and re.search('condamn|relax|jug|Noisiel|Villeneuve', z[1], re.I)][:8]:
        try: lus[u] = art(urllib.parse.urljoin('https://www.franceinfo.fr/', u), 6000)
        except Exception as e: lus[u] = repr(e)[:60]
        time.sleep(1.3)
    return [o, lus]


@essai
def tech():
    E = 'https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/'
    def coicop():
        x = j(E + 'prc_hicp_minr?format=JSON&lang=FR&geo=FR&unit=I25&sinceTimePeriod=2026-11'); k = x['dimension']['coicop18']['category']; v = x['value']; return [[c, k['label'][c][:70]] for c, i in k['index'].items() if str(i) in v and (len(c) in (6, 7) or c[:3] == 'TOT')]
    def hist():
        x = j(E + 'prc_hicp_minr?format=JSON&lang=FR&geo=FR&unit=I25&coicop18=CP01113&sinceTimePeriod=2015-01'); return [list(x['dimension']['time']['category']['index'])[:3], len(x['value']), list(x['value'].items())[:3]]
    def arc():
        t = texte(telecharger('https://data.arcep.fr/fixe/maconnexioninternet/statistiques/last/commune/')); return re.findall(r'href="([^"]+)"', t)[-25:]
    def travail():
        x = j(E + 'hsw_n2_02?format=JSON&lang=FR&geo=FR&unit=NR&nace_r2=TOTAL&sinceTimePeriod=2010'); return [list(x['dimension']['time']['category']['index']), x['value']]
    def undlpage():
        t = texte(telecharger('https://digitallibrary.un.org/record/4060887', essais=1, delai=60)); return re.findall(r'href="([^"]*votes_ga[^"]*)"', t)[:5]
    return tenter({'coicop': coicop, 'hist': hist, 'arcep': arc, 'travail': travail, 'undl': undlpage, 'finess': lambda: rs('53699569a3a729239d2046eb'), 'lovac': lambda: [x for x in rs('61816c6e23197bb34835228e')[2] if 'commune' in x[1].lower()][:4],
      'res': lambda: [[k, j(E + 'migr_resfirst?format=JSON&lang=FR&geo=FR&unit=PER&citizen=TOTAL&duration=TOTAL&reason=%s' % k)['value']] for k in ('TOTAL', 'FAM', 'EDUC', 'EMP', 'OTH')]})


def lancer(g):
    t = time.time()
    try: S[g.__name__] = g()
    except Exception as e:
        import traceback; S[g.__name__] = f'{type(e).__name__} {e}' + traceback.format_exc()[-900:]
    print(g.__name__, round(time.time() - t), 's', file=sys.stderr); S[g.__name__ + '_s'] = round(time.time() - t)


with ThreadPoolExecutor(7) as x: list(x.map(lancer, P))
open('sonde.json', 'w').write('{}'); print(json.dumps(S, ensure_ascii=False, indent=1, default=str))
#
# envoi 106 1798268523
