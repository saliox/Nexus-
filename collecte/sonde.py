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
def src():
    with ThreadPoolExecutor(6) as x: return dict(zip(['https://lcp.fr/actualites/le-milliardaire-pierre-edouard-sterin-juge-en-janvier-pour-avoir-seche-plusieurs', 'https://www.publicsenat.fr/actualites/parlementaire/audition-de-pierre-edouard-sterin-nous-navons-pas-obtenu-de-reponses-sur-la-transparence-de-ses-financements-constate-la-rapporteure-du-senat', 'https://rsf.org/fr/proces-squarcini-rsf-salue-la-condamnation-des-personnes-impliquees-dans-la-surveillance-et-l', 'https://www.politis.fr/articles/2025/03/barbouzerie-bernard-squarcini-ou-la-condamnation-inedite-dun-grand-flic/', 'https://www.justice.gov/opa/pr/alstom-pleads-guilty-and-agrees-pay-772-million-criminal-penalty-resolve-foreign-bribery', 'https://www.justice.gov/opa/pr/bnp-paribas-agrees-plead-guilty-and-pay-89-billion-illegally-processing-financial', 'https://www.justice.gov/opa/pr/soci-t-g-n-rale-sa-agrees-pay-860-million-criminal-penalties-bribing-gaddafi-era-libyan', 'https://www.lanouvellerepublique.fr/poitiers/androcur-une-poitevine-fait-condamner-les-laboratoires-a-poitiers', 'https://www.radio1.pf/toujours-pas-condamnee-definitivement-pascale-haiti-menera-bien-sa-liste-a-papeete/', 'https://www.radio1.pf/affaire-du-faux-bail-la-cour-de-cassation-annule-les-peines-prononcees-contre-le-couple-flosse/', 'https://thesentry.org/reports/cultivating-atrocity/', 'https://www.businesswire.com/news/home/20221221005486/fr', 'https://www.lequotidiendumedecin.fr/sante-societe/politique-de-sante/trois-ans-apres-le-scandale-des-ehpad-55-etablissements-ont-ecope-de-sanctions-graves', 'https://www.lequotidiendumedecin.fr/sante-societe/politique-de-sante/scandale-orpea-letat-saisit-la-justice-et-demande-la-restitution-des-dotations', 'https://www.capital.fr/immobilier/proces-apollonia-une-victime-temoigne-de-ses-galeres-1511366', 'https://www.lalibre.be/international/europe/2022/02/14/lancien-dg-dorpea-vise-par-une-enquete-pour-delit-dinitie-D74OQSEEGVB73PJE77BRLWM4U4/', 'https://www.assemblee-nationale.fr/dyn/17/rapports/ceseapf/l17b1558_rapport-enquete', 'https://www.lagazettefrance.fr/recherche?q=orpea', 'https://www.senat.fr/leg/ppl25-307.html'], x.map(lambda u: art(u, 5200), ['https://lcp.fr/actualites/le-milliardaire-pierre-edouard-sterin-juge-en-janvier-pour-avoir-seche-plusieurs', 'https://www.publicsenat.fr/actualites/parlementaire/audition-de-pierre-edouard-sterin-nous-navons-pas-obtenu-de-reponses-sur-la-transparence-de-ses-financements-constate-la-rapporteure-du-senat', 'https://rsf.org/fr/proces-squarcini-rsf-salue-la-condamnation-des-personnes-impliquees-dans-la-surveillance-et-l', 'https://www.politis.fr/articles/2025/03/barbouzerie-bernard-squarcini-ou-la-condamnation-inedite-dun-grand-flic/', 'https://www.justice.gov/opa/pr/alstom-pleads-guilty-and-agrees-pay-772-million-criminal-penalty-resolve-foreign-bribery', 'https://www.justice.gov/opa/pr/bnp-paribas-agrees-plead-guilty-and-pay-89-billion-illegally-processing-financial', 'https://www.justice.gov/opa/pr/soci-t-g-n-rale-sa-agrees-pay-860-million-criminal-penalties-bribing-gaddafi-era-libyan', 'https://www.lanouvellerepublique.fr/poitiers/androcur-une-poitevine-fait-condamner-les-laboratoires-a-poitiers', 'https://www.radio1.pf/toujours-pas-condamnee-definitivement-pascale-haiti-menera-bien-sa-liste-a-papeete/', 'https://www.radio1.pf/affaire-du-faux-bail-la-cour-de-cassation-annule-les-peines-prononcees-contre-le-couple-flosse/', 'https://thesentry.org/reports/cultivating-atrocity/', 'https://www.businesswire.com/news/home/20221221005486/fr', 'https://www.lequotidiendumedecin.fr/sante-societe/politique-de-sante/trois-ans-apres-le-scandale-des-ehpad-55-etablissements-ont-ecope-de-sanctions-graves', 'https://www.lequotidiendumedecin.fr/sante-societe/politique-de-sante/scandale-orpea-letat-saisit-la-justice-et-demande-la-restitution-des-dotations', 'https://www.capital.fr/immobilier/proces-apollonia-une-victime-temoigne-de-ses-galeres-1511366', 'https://www.lalibre.be/international/europe/2022/02/14/lancien-dg-dorpea-vise-par-une-enquete-pour-delit-dinitie-D74OQSEEGVB73PJE77BRLWM4U4/', 'https://www.assemblee-nationale.fr/dyn/17/rapports/ceseapf/l17b1558_rapport-enquete', 'https://www.lagazettefrance.fr/recherche?q=orpea', 'https://www.senat.fr/leg/ppl25-307.html'])))


@essai
def tags():
    def f(u):
        try:
            if not permis(u): return 'robots'
            t = texte(telecharger(u, essais=1, delai=50)); return [[h[-170:], propre(html.unescape(re.sub('<[^>]+>', ' ', x)))[:110]] for h, x in re.findall(r'(?s)<a\b[^>]*href="([^"]+)"[^>]*>(.*?)</a>', t) if len(re.sub('<[^>]+>|\\s', '', x)) > 28][:45]
        except Exception as e: return repr(e)[:80]
    with ThreadPoolExecutor(6) as x: return dict(zip(['https://www.francetvinfo.fr/faits-divers/accident/deraillement-d-un-train-a-bretigny-sur-orge/', 'https://www.francetvinfo.fr/faits-divers/justice-proces/affaire-orpea/', 'https://www.francetvinfo.fr/sante/ehpad/orpea/', 'https://www.francetvinfo.fr/meteo/climat/tempete-xynthia/', 'https://www.francetvinfo.fr/faits-divers/explosion-de-l-usine-azf/', 'https://www.francetvinfo.fr/societe/essais-nucleaires/', 'https://www.franceinfo.fr/politique/sebastien-lecornu/', 'https://www.franceinfo.fr/politique/la-france-insoumise/andy-kerbrat/', 'https://www.franceinfo.fr/societe/abbe-pierre/', 'https://www.franceinfo.fr/societe/religion/abbe-pierre/', 'https://emmaus-france.org/presses/', 'https://www.autoritedelaconcurrence.fr/fr/liste-des-actualites', 'https://www.autoritedelaconcurrence.fr/fr/communiques-de-presse', 'https://www.asso-sherpa.org/category/communique-de-presse', 'https://www.asso-sherpa.org/vinci-qatar', 'https://la1ere.franceinfo.fr/essais-nucleaires/', 'https://www.asdevilm.org/'], x.map(f, ['https://www.francetvinfo.fr/faits-divers/accident/deraillement-d-un-train-a-bretigny-sur-orge/', 'https://www.francetvinfo.fr/faits-divers/justice-proces/affaire-orpea/', 'https://www.francetvinfo.fr/sante/ehpad/orpea/', 'https://www.francetvinfo.fr/meteo/climat/tempete-xynthia/', 'https://www.francetvinfo.fr/faits-divers/explosion-de-l-usine-azf/', 'https://www.francetvinfo.fr/societe/essais-nucleaires/', 'https://www.franceinfo.fr/politique/sebastien-lecornu/', 'https://www.franceinfo.fr/politique/la-france-insoumise/andy-kerbrat/', 'https://www.franceinfo.fr/societe/abbe-pierre/', 'https://www.franceinfo.fr/societe/religion/abbe-pierre/', 'https://emmaus-france.org/presses/', 'https://www.autoritedelaconcurrence.fr/fr/liste-des-actualites', 'https://www.autoritedelaconcurrence.fr/fr/communiques-de-presse', 'https://www.asso-sherpa.org/category/communique-de-presse', 'https://www.asso-sherpa.org/vinci-qatar', 'https://la1ere.franceinfo.fr/essais-nucleaires/', 'https://www.asdevilm.org/'])))


@essai
def brut():
    W = {'azf': ("Explosion de l'usine AZF de Toulouse", '2019'), 'kerbrat': ('Andy Kerbrat', 'amende|tribunal|rembours'), 'nucl': ('Essais nucléaires français', '2025|2026'), 'pierre': ('Abbé Pierre', '2026|réparation|indemnis'), 'mam': ('Michèle Alliot-Marie', 'Luz'), 'solere': ('Thierry Solère', '202[2-6]'), 'boc': ('Fabrice Leggeri', '2026|instruction|plainte'), 'tabarot': ('Philippe Tabarot', '2026|PNF|parquet'), 'lecornu': ('Sébastien Lecornu', 'favoritisme|Narcy|PNF'), 'bretigny': ('Accident ferroviaire de Brétigny-sur-Orge', 'octobre 2022|appel|définitiv|300'), 'orpea': ('Emeis', '2025|2026'), 'raoult': ('Didier Raoult', 'mis en examen|information judiciaire|2026'), 'habib': ('Meyer Habib', 'enquête|perquisition|PNF|assistant|emploi')}; o = {}
    for k, (p, m) in W.items():
        try:
            t = j('https://fr.wikipedia.org/w/api.php?action=parse&prop=wikitext&redirects=1&format=json&page=' + Q(p))['parse']['wikitext']['*']
            o[k] = [x[:1500] for x in t.split('\n') if re.search(m, x, re.I) and len(x) > 100 and re.search('justice|tribunal|condamn|enqu|cassation|loi|commission|parquet|rembours|répar|amende', x, re.I)][-5:]
        except Exception as e: o[k] = repr(e)[:80]
    return o


@essai
def onu():
    t = lu('https://legal.un.org/riaa/cases/vol_XIX/199-221.pdf'); i = t.find('7 million'); return [len(t), t[max(0, i - 2500):i + 900], [t[m.start() - 200:m.start() + 400] for m in re.finditer('apolog', t)][:3]]


@essai
def cass():
    o = {}
    for u in ('https://www.courdecassation.fr/recherche-judilibre?search_api_fulltext=trusts+blanchiment+fraude+fiscale+tableaux&date_du=2025-01-01', 'https://www.courdecassation.fr/decision/60794d439ba5988459c49a71'):
        o[u] = art(u, 4000)
    return o


def lancer(g):
    t = time.time()
    try: S[g.__name__] = g()
    except Exception as e:
        import traceback; S[g.__name__] = f'{type(e).__name__} {e}' + traceback.format_exc()[-900:]
    print(g.__name__, round(time.time() - t), 's', file=sys.stderr); S[g.__name__ + '_s'] = round(time.time() - t)


with ThreadPoolExecutor(7) as x: list(x.map(lancer, P))
open('sonde.json', 'w').write('{}'); print(json.dumps(S, ensure_ascii=False, indent=1, default=str))
#
# envoi 132 1798396698
