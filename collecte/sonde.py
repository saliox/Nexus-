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
FI = 'https://www.franceinfo.fr/'
def liste_(r, mo):
    time.sleep(1.5)
    try: t = texte(telecharger(FI + Q(r) if not r.startswith('http') else r, essais=1, delai=50))
    except Exception as e: return []
    L = [[u if u.startswith('http') else 'https://www.franceinfo.fr' + u, propre(html.unescape(re.sub('<[^>]+>', ' ', x)))[:150]] for u, x in re.findall(r'(?s)<a\b[^>]*href="([^"]+_\d{6,8}\.html)"[^>]*>(.*?)</a>', t)]; vu, o = set(), []
    for u, x in L:
        if u not in vu and len(x) > 25 and re.search(mo, x, re.I): vu.add(u); o.append([u, x])
    return o
def art(h):
    time.sleep(1.5)
    try:
        b = telecharger(h, essais=1, delai=60)
        if b[:4] == b'%PDF' or b'%PDF' in b[:20]: return lu(h)
        if b[:2] == b'\x1f\x8b': b = gzip.decompress(b)
        t = re.sub(r'(?s)<(script|style|nav|footer|aside|svg)\b.*?</\1>', ' ', texte(b)); i = t.find('<h1'); t = t[max(i, 0):]; x = ' | '.join(x for x in (propre(html.unescape(re.sub('<[^>]+>', ' ', x))) for x in re.findall(r'(?s)<(?:p|h1|h2|li|time)\b[^>]*>(.*?)</(?:p|h1|h2|li|time)>', t)) if len(x) > 9)
        d = re.search(r'"datePublished"\s*:\s*"([^"]+)', texte(b)); return (d.group(1) if d else '?') + ' ' + (x[:4600] if 'conseil-etat' not in h else x[-7000:])
    except Exception as e: return repr(e)[:120]





SUJ = {  # clé : (rubriques franceinfo, motif des titres, adresses connues)
    'penicaud': (['politique/muriel-penicaud/', 'politique/affaire/business-france/'], 'Business France|favorit|Las Vegas|procès|juge|mise en examen|non-lieu', ['https://www.sudouest.fr/justice/muriel-penicaud-mise-en-examen-pour-complicite-de-favoritisme-17921987.php']),
    'solere': (['politique/thierry-solere/'], 'procès|juge|mis en examen|renvo|condamn|tribunal', []),
    'arif': (['politique/kader-arif/', 'politique/cour-de-justice-de-la-republique/'], 'Arif', ['https://www.ouest-france.fr/societe/justice/l-ancien-ministre-kader-arif-condamne-par-la-cjr-a-un-an-de-prison-avec-sursis-pour-favoritisme-6e5b7f5e-5a4e-11ed', 'https://www.leparisien.fr/politique/favoritisme-lancien-ministre-de-francois-hollande-kader-arif-condamne-a-un-an-de-prison-avec-sursis-26-10-2022.php']),
    'mariani': (['politique/thierry-mariani/'], 'russe|enqu', ['https://www.lemonde.fr/societe/article/2024/11/13/les-enquetes-visant-l-association-dialogue-franco-russe-classees-sans-suite_6391827_3224.html', 'https://www.lefigaro.fr/actualite-france/l-association-dialogue-franco-russe-visee-par-deux-enquetes-en-france-20221024']),
    'panot': (['politique/mathilde-panot/', 'politique/la-france-insoumise/mathilde-panot/'], 'apologie|class|convoqu', []),
    'bouhafs': (['politique/taha-bouhafs/'], 'condamn|injure', ['https://www.courdecassation.fr/decision/6582bbc8747015f3f52007eb', 'https://www.marianne.net/societe/police-et-justice/je-m-en-cogne-taha-bouhafs-definitivement-condamne-pour-injure-raciste-envers-la-policiere-linda-kebbab']),
    'bay': (['politique/nicolas-bay/'], 'enqu|procès|condamn|immunit|juge|relax', []),
    'wauquiez': (['politique/les-republicains/laurent-wauquiez/'], 'enqu|perquis|dîner|emplois|PNF|justice', []),
    'laporte': (['sports/rugby/bernard-laporte/', 'sports/rugby/ffr/', 'sports/rugby/'], 'Laporte|Altrad', []),
    'jo': (['les-jeux-olympiques/paris-2024/', 'sports/jo/tony-estanguet/'], 'enqu|PNF|parquet|class|perquis', ['https://www.lequipe.fr/Jo-2024-paris/Tous-sports/Actualites/L-enquete-sur-la-remuneration-de-tony-estanguet-president-du-cojo-classee-sans-suite/1547443']),
    'orpea': (['sante/politique-de-sante/orpea/', 'sante/ehpad/', 'societe/orpea/', 'economie/entreprises/orpea/'], 'Orpea|Emeis', []),
    'levo': (['sante/affaires/levothyrox/', 'sante/levothyrox/', 'sante/medicament/levothyrox/'], 'Levothyrox|Merck', []),
    'lubrizol': (['faits-divers/incendie/incendie-d-un-site-seveso-a-rouen/', 'environnement/lubrizol/'], 'Lubrizol|Normandie Logistique', []),
    'deliveroo': (['economie/deliveroo/', 'economie/entreprises/deliveroo/', 'economie/emploi/uberisation/'], 'Deliveroo', ['https://www.lefigaro.fr/flash-eco/deliveroo-renonce-a-faire-appel-de-sa-condamnation-pour-travail-dissimule-20240523']),
    'ubisoft': (['internet/jeux-videos/ubisoft/', 'internet/jeux-videos/', 'economie/entreprises/ubisoft/'], 'Ubisoft', []),
    'bretigny': (['faits-divers/accident/accident-ferroviaire-de-bretigny-sur-orge/', 'faits-divers/accident/train/', 'faits-divers/accident-de-bretigny/'], 'Brétigny', []),
    'pfas': (['sante/environnement-et-sante/pfas/', 'environnement/pfas/', 'sante/polluants-eternels/'], 'Arkema|Daikin|procès|plainte|enqu|justice|condamn', ['https://www.lemonde.fr/planete/article/2026/01/31/pollution-aux-pfas-pres-de-200-riverains-de-la-vallee-de-la-chimie-pres-de-lyon-demandent-reparation-aux-industriels_6664877_3244.html']),
    'gi': (['politique/generation-identitaire/', 'societe/generation-identitaire/'], 'dissol|relax|condamn|Conseil', []),
    'obono': (['politique/daniele-obono/', 'economie/medias/valeurs-actuelles/', 'economie/medias/presse/'], 'Valeurs actuelles|Obono', []),
    'lepenjm': (['politique/jean-marie-le-pen/'], 'condamn|détail|chambres', ['https://www.lemonde.fr/police-justice/article/2018/03/27/jean-marie-le-pen-definitivement-condamne-pour-ses-propos-sur-les-chambres-a-gaz_5277009_1653578.html']),
    'betharram': (['societe/education/notre-dame-de-betharram/', 'faits-divers/affaire/betharram/', 'societe/education/violences-a-notre-dame-de-betharram/', 'faits-divers/betharram/', 'societe/betharram/'], 'Bétharram', []),
    'morandini': (['faits-divers/affaire/jean-marc-morandini/', 'economie/medias/jean-marc-morandini/'], 'condamn|cassation|définitiv', []),
    'gallet': (['economie/medias/mathieu-gallet/', 'economie/medias/radio-france/'], 'Gallet.*(condamn|appel)|favorit', ['https://www.lemonde.fr/societe/article/2021/02/04/favoritisme-a-l-ina-peine-allegee-en-appel-pour-mathieu-gallet-condamne-a-30-000-euros-d-amende_6068802_3224.html']),
    'vinci': (['economie/entreprises/vinci/', 'monde/qatar/'], 'Vinci', ['https://www.huffingtonpost.fr/international/article/chantiers-au-qatar-vinci-convoque-par-la-justice-pour-travail-force-et-reduction-en-servitude_209865.html']),
    'durov': (['internet/telegram/', 'internet/reseaux-sociaux/telegram/', 'internet/pavel-durov/'], 'Durov|Telegram', []),
    'air': (['environnement/pollution/', 'environnement/pollution-de-l-air/'], "Conseil d'Etat|Cour de justice|condamn|astreinte|manqué", []),
    'facies': (['faits-divers/police/controle-au-facies/', 'societe/discriminations/controles-au-facies/', 'faits-divers/police/'], 'faciès', []),
    'siecle': (['environnement/crise-climatique/affaire-du-siecle/', 'environnement/l-affaire-du-siecle/', 'environnement/climat/'], 'affaire du siècle|inaction', []),
    'paprec': (['economie/entreprises/paprec/'], 'Paprec', ['https://www.franceinfo.fr/societe/justice/la-machine-redemarre-et-me-prend-le-crane-enquete-sur-les-accidents-du-travail-mortels-chez-paprec-le-geant-du-recyclage-des-dechets_8320755.html']),
    'noisy': ([], 'x', ['https://www.franceinfo.fr/societe/justice/le-maire-de-noisy-le-sec-brievement-place-en-garde-a-vue-pour-un-hommage-rendu-a-georges-ibrahim-abdallah_8333577.html']),
    'cumcum': (['economie/impots/cumcum/', 'economie/banques/', 'economie/impots/fraude/'], 'CumCum|dividendes', []),
    'zecler': (['faits-divers/police/violences-policieres/', 'faits-divers/police/producteur-de-musique-frappe-a-paris/', 'faits-divers/police/violences-policieres/michel-zecler/'], 'Zecler', []),
    'takata': ([], 'x', ['https://www.franceinfo.fr/economie/automobile/airbags-takata/airbags-takata-quelles-conditions-faut-il-remplir-pour-toucher-l-indemnisation-proposee-par-stellantis-a-ses-clients_8330301.html']),
}


@essai
def sujets():
    def f(k):
        R, mo, U = SUJ[k]; L = []
        for r in R: L += [x for x in liste_(r, mo) if x not in L]
        L = sorted(L, key=lambda x: -int(re.search(r'_(\d+)\.html', x[0])[1])); return {'L': [[x[0][-60:], x[1][:120]] for x in L[:9]], 'A': {u: art(u)[:2700] for u in [x[0] for x in L[:3]]}}
    out = {}
    for k in SUJ: out[k] = tenter({"x": lambda: f(k)})["x"]
    return out


def lancer(g):
    t = time.time()
    try: S[g.__name__] = g()
    except Exception as e:
        import traceback; S[g.__name__] = f'{type(e).__name__} {e}' + traceback.format_exc()[-900:]
    print(g.__name__, round(time.time() - t), 's', file=sys.stderr); S[g.__name__ + '_s'] = round(time.time() - t)


with ThreadPoolExecutor(7) as x: list(x.map(lancer, P))
open('sonde.json', 'w').write('{}'); print(json.dumps(S, ensure_ascii=False, indent=1, default=str))
#
# envoi 89 1798224413
