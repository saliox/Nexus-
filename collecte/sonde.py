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



def rech(m):
    q = Q(m)
    def f(u, mo):
        try: t = texte(telecharger(u, essais=1, delai=40))
        except Exception as e: return repr(e)[:60]
        vu, o = set(), []
        for a, x in re.findall(r'(?s)<a\b[^>]*href="([^"]+)"[^>]*>(.*?)</a>', t):
            x = propre(html.unescape(re.sub('<[^>]+>', ' ', x)))
            if len(x) > 30 and a not in vu and re.search(mo, x + ' ' + a, re.I): vu.add(a); o.append([urllib.parse.urljoin(u, a), x[:110]])
        return o[:7]
    mo = '|'.join(re.escape(norm(w))[:9] for w in m.split() if len(w) > 4)
    return {'fig': f('https://recherche.lefigaro.fr/recherche/%s/' % q, mo), 'club': f('https://www.leclubdesjuristes.com/?s=' + q, mo), 'ps': f('https://www.publicsenat.fr/recherche?q=' + q, mo), 'rep': f('https://reporterre.net/spip.php?page=recherche&recherche=' + q, mo), 'lcp': f('https://lcp.fr/recherche?keys=' + q, mo), 'eur': f('https://www.europe1.fr/recherche?q=' + q, mo)}




@essai
def cherche():
    M = ['Erik Tegnér Frontières condamné avocats', 'Degallaix Valenciennes condamné', 'Montesquiou sénateur fraude fiscale', 'Solère procès trafic influence', 'Alliot-Marie non-lieu', 'Kaltenbach corruption cassation', 'Villeneuve-Saint-Georges policiers municipaux', 'Noisiel policiers Flavel', 'Kader Arif condamné', 'Blackcore ingérence', 'Imerys Glomel', 'Ineos décarbonation Ademe', 'Thales Birmanie radars', 'Mariani Dialogue franco-russe', 'Gaston Flosse condamné', 'Orpea condamné anciens dirigeants', 'Decathlon Ouïghours', 'Huchon condamné', 'Dassault corruption électorale', 'Falco métropole jugement']
    o = {}
    for m in M: o[m] = rech(m); time.sleep(.5)
    return o


def liste_(r, mo):
    time.sleep(1.3)
    try: t = texte(telecharger('https://www.franceinfo.fr/' + Q(r), essais=1, delai=50))
    except Exception as e: return repr(e)[:50]
    vu, o = set(), []
    for u, x in re.findall(r'(?s)<a\b[^>]*href="([^"]+_\d{6,8}\.html)"[^>]*>(.*?)</a>', t):
        x = propre(html.unescape(re.sub('<[^>]+>', ' ', x)))
        if u not in vu and len(x) > 25 and re.search(mo, x, re.I): vu.add(u); o.append([u, x[:130]])
    return o[:9]


@essai
def rubriques():
    R = [('politique/laurent-degallaix/', '.'), ('economie/medias/frontieres/', '.'), ('economie/medias/', 'Frontières|Tegn|CNews|Arcom|Bolloré'), ('faits-divers/police/violences-policieres/', '.'), ('faits-divers/police/', 'condamn|jug|IGPN|mis en examen'), ('internet/desinformation/', '.'), ('vrai-ou-fake/', 'ingérence|Viginum'), ('politique/elections/municipales/', 'ingérence|annul|fraude|enquête'), ('elections/municipales/', 'annul|fraude|Conseil'), ('politique/thierry-solere/', '.'), ('politique/michele-alliot-marie/', '.'), ('sante/ehpad/', 'Orpea|Emeis|condamn|enquête'), ('economie/emploi/metiers/armee-et-securite/', 'police|gendarm'), ('monde/israel-palestine/colonies/', '.'), ('politique/kader-arif/', '.'), ('sante/affaires/', '.'), ('environnement/crise-climatique/', 'justice|condamn|lobby'), ('politique/gouvernement-de-sebastien-lecornu/', 'enquête|conflit|HATVP|soup')]
    return {r: liste_(r, m) for r, m in R}


@essai
def suites():
    U = ['https://disclose.ngo/fr/article/derriere-les-parfums-de-loreal-le-travail-des-enfants-en-egypte', 'https://disclose.ngo/fr/article/arcelormittal-derriere-lacier-made-in-france-les-terres-volees-du-liberia', 'https://disclose.ngo/fr/article/reconnaissance-faciale-illegale-la-police-prise-en-flagrant-delit', 'https://disclose.ngo/fr/article/le-gouvernement-detourne-les-aides-de-lademe-pour-financer-lun-des-plus-gros-pollueurs-de-france', 'https://disclose.ngo/fr/article/thales-a-fourni-des-radars-de-surveillance-a-larmee-birmane-en-plein-massacre-des-rohingya-2', 'https://splann.org/erik-tegner-plainte/', 'https://splann.org/impact-glomel-imerys/', 'https://splann.org/enqu%C3%AAte/lycees-agricoles/financements-publics-conseil-regional-bretagne/']
    return {u: art(u, 16000) for u in U}


@essai
def deca():
    t = texte(telecharger('https://disclose.ngo/fr/investigations/decathlon-champion-de-lexploitation')); L = sorted(set(re.findall(r'href="([^"]*/fr/article/[^"]+)"', t))); return [L[:20], [art(urllib.parse.urljoin('https://disclose.ngo', u), 9000) for u in L if 'decathlon' in u.lower()][:3]]


@essai
def basta():
    t = texte(telecharger('https://basta.media/')); L = sorted(set(re.findall(r'href="([^"]+)"', t))); K = [urllib.parse.urljoin('https://basta.media/', u) for u in L if re.search('Datapolice|nemesis|Alice-Cordier', u, re.I)]; return {u: art(u, 9000) for u in K[:3]}


def pg(u, n=9000):
    b = telecharger(u, essais=1, delai=60); return propre(html.unescape(re.sub(r'<[^>]+>', ' ', re.sub(r'(?s)<(script|style|nav|footer)\b.*?</\1>', ' ', texte(b)))))[:n]


@essai
def donnees():
    def ann():
        t = propre(html.unescape(re.sub(r'<[^>]+>', ' ', re.sub(r'(?s)<(script|style)\b.*?</\1>', ' ', texte(telecharger('https://www.senat.fr/rap/r24-808-1/r24-808-1_mono.html', delai=90)))))); i = t.rfind('Annexe 12 : Exemples'); return [t[i:i + 1600]] + [t[m.start() - 260:m.start() + 520] for m in re.finditer(r'(?:Selon les informations transmises|a (?:perçu|bénéficié|reçu)|ont bénéficié)[^.]{0,200}(?:millions|milliard)', t)][:40]
    def prison():
        t = texte(telecharger('https://www.justice.gouv.fr/documentation/etudes-et-statistiques/statistiques-mensuelles-population-detenue-ecrouee-11')); L = re.findall(r'href="([^"]+)"', t); return [propre(re.sub('<[^>]+>', ' ', t))[:900], [u for u in L if re.search('pdf|ods|xls|csv', u)][:20], [u for u in L if 'mensuelle' in u][:20]]
    def onu():
        u = 'https://digitallibrary.un.org/record/4060887/files/2026_10_15_votes_ga.csv?version=1'
        with urlopen(Request(u, headers=UA), timeout=120) as r: b = r.read(1500000); return [r.headers.get('Content-Length'), b[:900].decode('utf-8', 'replace')]
    def csvt(u, n=1500):
        with urlopen(Request(u, headers=UA), timeout=60) as r: b = r.read(6000); return (gzip.decompress(b) if b[:2] == b'\x1f\x8b' else b)[:n].decode('utf-8', 'replace')
    B = 'https://static.data.gouv.fr/resources/'
    return tenter({'senat': ann, 'prison': prison, 'onu': onu, 'caract25': lambda: csvt(B + 'bases-de-donnees-annuelles-des-accidents-corporels-de-la-circulation-routiere-annees-de-2005-a-2025/20261030-141517/caract-2025.csv'), 'usag25': lambda: csvt(B + 'bases-de-donnees-annuelles-des-accidents-corporels-de-la-circulation-routiere-annees-de-2005-a-2025/20261030-141441/usagers-2025.csv'), 'caract19': lambda: csvt(B + 'base-de-donnees-accidents-corporels-de-la-circulation/20201105-104400/caracteristiques-2019.csv', 700), 'usag19': lambda: csvt(B + 'base-de-donnees-accidents-corporels-de-la-circulation/20201105-104232/usagers-2019.csv', 700),
      'route2': lambda: [r[:4] for r in rs('53698f4ca3a729239d2036df', '202[1-3]|carcteristiques')[2]], 'ehpad': lambda: csvt(B + 'prix-hebergement-et-tarifs-dependance-des-ehpad-donnees-brutes/20260212-054051/cnsa-export-prix-ehpad-2025-brute.csv', 3500), 'ehpad12': lambda: csvt(B + 'prix-hebergement-et-tarifs-dependance-des-ehpad-donnees-brutes/20260212-054037/cnsa-export-prix-ehpad-202512-brute.csv', 1200),
      'fibre': lambda: rs('547d8d7ac751df405d090fcb')[:2] + [rs('547d8d7ac751df405d090fcb')[2][:14]], 'mci': lambda: [r for r in rs('5e836644ca07c8558d91a6fc')[2] if re.search('commune', r[0] + r[3], re.I)][:10], 'artif': lambda: rs('6a01b9280dd2d45907e5fc61'), 'ope10': lambda: rs('6aff8f9f691a726ea34282ce'), 'mef10': lambda: rs('67884f043b74bb8c78133b70'), 'int10': lambda: rs('615bff9d37ed2400bdee8aa1'), 'cult10': lambda: rs('5ed720621bca55ea7d179ef6'),
      'has': lambda: [[d['title'], d['last_update'][:10], d['id']] for d in j('https://www.data.gouv.fr/api/1/datasets/?page_size=60&sort=-last_update&organization=53ac2ef9a3a729718ef06c26')['data']] , 'hasorg': lambda: [[o['name'], o['id']] for o in j('https://www.data.gouv.fr/api/1/organizations/?page_size=5&q=' + Q('Haute Autorité de santé'))['data']],
      'air': lambda: [[d['title'], (d.get('organization') or {}).get('name'), d['last_update'][:10], d['id']] for q in ('pollution air ineris', 'exposition particules fines', 'indicateurs annuels air commune') for d in (j('https://www.data.gouv.fr/api/1/datasets/?page_size=6&q=' + Q(q)).get('data') or [])],
      'hicp': lambda: (lambda x: [x['id'], x['size'], list(x['dimension']['unit']['category']['label'].items()), [k + ' ' + v for k, v in x['dimension'][x['id'][2]]['category']['label'].items()][:400]])(j('https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/prc_hicp_minr?format=JSON&lang=FR&geo=FR&sinceTimePeriod=2026-11'))})


def lancer(g):
    t = time.time()
    try: S[g.__name__] = g()
    except Exception as e:
        import traceback; S[g.__name__] = f'{type(e).__name__} {e}' + traceback.format_exc()[-900:]
    print(g.__name__, round(time.time() - t), 's', file=sys.stderr); S[g.__name__ + '_s'] = round(time.time() - t)


with ThreadPoolExecutor(7) as x: list(x.map(lancer, P))
open('sonde.json', 'w').write('{}'); print(json.dumps(S, ensure_ascii=False, indent=1, default=str))
#
# envoi 103 1798267944
