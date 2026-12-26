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



LIENS = {'8018957': 'https://www.franceinfo.fr/enquetes-franceinfo/karim-bouamrane-soupcon-d-emploi-de-complaisance-en-seine-saint-denis_8018957.html', '8061467': 'https://www.franceinfo.fr/replay-radio/le-choix-franceinfo/a-saint-denis-les-delicates-interventions-de-bally-bagayoko-en-faveur-de-deux-freres-condamnes-pour-trafic-de-drogue_8061467.html', '8237773': 'https://www.franceinfo.fr/economie/enquete-francetv-ce-genre-de-montant-en-caisse-n-existe-pas-comment-des-magasins-carrefour-sont-soupconnes-de-detourner-l-argent-des-promotions_8237773.html', '8259347': 'https://www.franceinfo.fr/enquetes-franceinfo/un-scandale-de-sante-publique-qui-emerge-apres-la-mort-du-comedien-arnaud-denis-enquete-sur-les-protheses-de-hernies_8259347.html', '8175932': 'https://www.franceinfo.fr/enquetes-franceinfo/enquete-periscolaire-enquete-sur-les-origines-d-un-scandale_8175932.html', '7987550': 'https://www.franceinfo.fr/enquetes-franceinfo/les-jeux-video-integres-au-parcours-scolaire-les-dessous-d-un-arbitrage-de-matignon-qui-pose-question_7987550.html', '8100656': 'https://www.franceinfo.fr/faits-divers/jeux-casino/les-methodes-troubles-de-soft2bet-geant-des-jeux-en-ligne_8100656.html', '8226484': 'https://www.franceinfo.fr/environnement/pollution/pollution-de-l-air/enquete-franceinfo-les-industriels-sont-tout-puissants-ici-comment-l-ammoniac-et-les-particules-fines-polluent-l-air-et-la-vie-des-habitants-de-saint-malo_8226484.html', '8195957': 'https://www.franceinfo.fr/enquetes-franceinfo/info-radio-france-c-est-une-bombe-a-retardement-comment-le-rn-a-laisse-en-place-un-depute-soupconne-de-detournements-d-argent-public_8195957.html', '8313234': 'https://www.franceinfo.fr/enquetes-franceinfo/enquete-matthieu-pigasse-les-reseaux-du-banquier-de-gauche-au-pays-de-trump_8313234.html', '8066567': 'https://www.franceinfo.fr/culture/cinema/enquete-comment-le-milliardaire-d-extreme-droite-pierre-edouard-sterin-s-est-lance-dans-le-cinema-en-toute-discretion_8066567.html', '8192612': 'https://www.franceinfo.fr/france/guadeloupe/eau-detournee-pour-des-hotels-et-particuliers-80-000-personnes-sans-eau-potable-enquete-sur-le-scandale-des-robinets-a-sec-en-guadeloupe_8192612.html', '8333577': 'https://www.franceinfo.fr/societe/justice/le-maire-de-noisy-le-sec-en-garde-a-vue-pour-apologie-du-terrorisme-apres-avoir-nomme-une-place-du-nom-d-un-militant-propalestinien_8333577.html', '8293574': 'https://www.franceinfo.fr/france/centre-val-de-loire/loiret/prefet-soupconne-de-fuites-vers-le-rn-il-doit-etre-mis-a-pied-estime-la-depute-ecologiste-sandrine-rousseau_8293574.html', '8109245': 'https://www.franceinfo.fr/enquetes-franceinfo/enquete-scandale-du-logiciel-espion-pegasus-de-nouvelles-preuves-contre-le-maroc_8109245.html', '8061275': 'https://www.franceinfo.fr/politique/faux-sites-accusations-trompeuses-contre-des-candidats-anatomie-d-une-operation-d-ingerence-contre-la-france-insoumise-pendant-les-municipales_8061275.html'}

F = 'https://www.franceinfo.fr/'
@essai
def longs():
    U = ['enquetes-franceinfo/karim-bouamrane-soupcon-d-emploi-de-complaisance-en-seine-saint-denis_8018957.html', 'x_8061467.html', 'x_8237773.html', 'x_8259347.html', 'x_8175932.html', 'x_7987550.html', 'x_8100656.html', 'x_8226484.html', 'x_8195957.html', 'x_8313234.html', 'x_8066567.html', 'x_8192612.html', 'x_8333577.html', 'x_8293574.html', 'x_8109245.html', 'x_8061275.html']
    import json as J
    o = {}
    for u in U:
        n = re.search(r'_(\d+)\.html', u)[1]; o[n] = None
        v = LIENS.get(n) or F + u
        try: o[n] = art(v, 17000)
        except Exception as e: o[n] = repr(e)[:80]
        time.sleep(1.4)
    return o


@essai
def web():
    U = ['https://info.fr/tag/prise-illegale-dinterets/', 'https://www.sudradio.fr/societe/intox-sur-garrido-et-corbiere-proces-ordonne-contre-lagarde-son-ancien-chauffeur-et-un-ex-policier', 'https://www.europe1.fr/node/235116', 'https://www.boursedirect.fr/fr/actualites/categorie/politique/intox-sur-garrido-et-corbiere-proces-ordonne-contre-lagarde-son-ancien-chauffeur-et-un-ex-policier-afp-2661fe7190d959ddea247f04f1eef8b3f12b103c', 'https://mediaterranee.com/1952026-erik-tegner-condamne-pour-avoir-expose-des-avocats-specialises-en-immigration.html', 'https://www.amnesty.fr/chronique/france-avocats-pris-pour-cibles/', 'https://www.politis.fr/articles/2026/05/valenciennes-a-peine-reelu-le-maire-aussitot-condamne/', 'https://www.va-infos.fr/?s=Degallaix', 'https://www.mediacites.fr/?s=Degallaix', 'https://www.franceinfo.fr/politique/', 'https://www.leclubdesjuristes.com/?s=Degallaix', 'https://www.leclubdesjuristes.com/?s=Tegn%C3%A9r', 'https://france3-regions.franceinfo.fr/recherche?q=Degallaix']
    def l(u):
        t = texte(telecharger(u, essais=1, delai=50)); return [art(u, 5500), [x for x in sorted(set(re.findall(r'href="([^"]+)"', t))) if re.search('degallaix|valenciennes|lagarde|tegn|burillon|condamn', x, re.I)][:15]]
    return tenter({u: (lambda u=u: l(u)) for u in U})


@essai
def colonnes():
    return tenter({'conso': lambda: csvt('https://static.data.gouv.fr/resources/consommation-despaces-naturels-agricoles-et-forestiers-du-1er-janvier-2011-au-1er-janvier-2025/20260724-142909/conso-com.csv', 3500), 'arcep': lambda: texte(telecharger('https://data.arcep.fr/fixe/maconnexioninternet/statistiques/last/commune/'))[:1800], 'ope10': lambda: csvt('https://data.economie.gouv.fr/api/explore/v2.1/catalog/datasets/plf-2027-pap-operateurs-les-10-plus-hautes-remunerations/exports/csv?use_labels=true', 1600), 'mef10': lambda: csvt('https://data.economie.gouv.fr/api/explore/v2.1/catalog/datasets/mef-somme-des-10-plus-hautes-remunerations/exports/csv?use_labels=true', 1200), 'edu10': lambda: csvt('https://data.education.gouv.fr/api/explore/v2.1/catalog/datasets/fr-en-dix-plus-hautes-remunerations/exports/csv?use_labels=true', 1500), 'sup10': lambda: rs('5f0d1fc8ff462cdb2a6dcf0a')[2][:3], 'cult10': lambda: csvt('https://static.data.gouv.fr/resources/somme-des-dix-plus-hautes-remunerations-directement-versees-par-le-ministere-de-la-culture/20250827-131033/somme-des-dix-plus-hautes-remunerations-directement-versees-par-le-ministere-de-.csv', 1200),
      'dixmin': lambda: [[d['title'][:120], (d.get('organization') or {}).get('name'), d['last_update'][:10], d['id']] for q in ('somme des dix plus hautes rémunérations ministère', 'dix plus hautes rémunérations armées', 'dix plus hautes rémunérations justice', 'dix plus hautes rémunérations transition écologique', 'dix plus hautes rémunérations ministère agriculture', 'dix plus hautes rémunérations ville de Paris', 'dix plus hautes rémunérations région', 'dix plus hautes rémunérations affaires étrangères') for d in (j('https://www.data.gouv.fr/api/1/datasets/?page_size=12&q=' + Q(q)).get('data') or []) if 'minist' in ((d.get('organization') or {}).get('name') or '').lower() or 'premier' in ((d.get('organization') or {}).get('name') or '').lower()],
      'carbunat': lambda: j('https://data.economie.gouv.fr/api/explore/v2.1/catalog/datasets/prix-des-carburants-en-france-flux-instantane-v2/records?select=' + Q('avg(gazole_prix) as g, avg(e10_prix) as e, avg(sp98_prix) as s, avg(e85_prix) as x, avg(gplc_prix) as p, count(*) as n') + '&limit=1'), 'finess': lambda: [[d['title'][:120], (d.get('organization') or {}).get('name'), d['last_update'][:10], d['id']] for d in j('https://www.data.gouv.fr/api/1/datasets/?page_size=8&q=' + Q('FINESS extraction établissements'))['data']]})


@essai
def undl():
    import csv as C, collections
    u = 'https://digitallibrary.un.org/record/4060887/files/2026_10_15_votes_ga.csv?version=1'; n = 0; V = collections.Counter(); T = collections.Counter(); ex = []
    with urlopen(Request(u, headers=UA), timeout=200) as r:
        L = C.DictReader(io.TextIOWrapper(r, 'utf-8', 'replace', newline=''))
        for l in L:
            n += 1
            if l['ms_code'] == 'FRA':
                V[l['date'][:4]] += 1; T[l['ms_vote']] += 1
                if l['date'] >= '2025-12': ex.append([l['date'], l['resolution'], l['title'][:200], l['subjects'][:120], l['ms_vote'], l['total_yes'], l['total_no'], l['total_abstentions']])
    return [n, sorted(V.items())[-12:], T, ex[-25:]]


@essai
def senat2():
    t = propre(html.unescape(re.sub(r'<[^>]+>', ' ', re.sub(r'(?s)<(script|style)\b.*?</\1>', ' ', texte(telecharger('https://www.senat.fr/rap/r24-808-1/r24-808-1_mono.html', delai=90))))))
    M = ['211 milliards', '108 milliards', 'Google', 'Microsoft', 'TotalEnergies', 'LVMH', 'Carrefour', 'Lactalis', 'ExxonMobil', 'Lidl', 'Kering', 'Accor', 'Vencorex', 'allègements? de cotisations[^.]{0,80}Auchan', 'Sanofi', 'IBM', 'CMA CGM', 'EDF', 'Orange', 'Renault', 'Stellantis', 'Vinci', 'Danone', "L'Oréal", 'Air Liquide']
    return {m: [t[max(0, x.start() - 220):x.start() + 380] for x in list(re.finditer(m + r"[^.]{0,260}millions?" if len(m) < 16 and 'milliards' not in m else m, t))[:5]] for m in M}


def lancer(g):
    t = time.time()
    try: S[g.__name__] = g()
    except Exception as e:
        import traceback; S[g.__name__] = f'{type(e).__name__} {e}' + traceback.format_exc()[-900:]
    print(g.__name__, round(time.time() - t), 's', file=sys.stderr); S[g.__name__ + '_s'] = round(time.time() - t)


with ThreadPoolExecutor(7) as x: list(x.map(lancer, P))
open('sonde.json', 'w').write('{}'); print(json.dumps(S, ensure_ascii=False, indent=1, default=str))
#
# envoi 105 1798268348
