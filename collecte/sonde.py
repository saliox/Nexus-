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
    with ThreadPoolExecutor(6) as x: return dict(zip(['https://www.autoritedelaconcurrence.fr/fr/communiques-de-presse/publicite-en-ligne-lautorite-sanctionne-meta-hauteur-de-275-millions-deuros', 'https://www.autoritedelaconcurrence.fr/fr/decision/relative-des-pratiques-mises-en-oeuvre-dans-le-secteur-de-la-prise-de-rendez-vous-medicaux', 'https://www.challenges.fr/entreprise/industrie/pour-les-deputes-kron-n-a-pas-brade-alstom-aux-americains-afin-d-echapper-a-la-justice_583125', 'https://www.challenges.fr/entreprise/energie/malmene-par-les-deputes-sur-l-affaire-alstom-ge-patrick-kron-plaide-non-coupable_578688', 'https://www.lexpress.fr/actualite/societe/justice/proxes-azf-grande-paroisse-condamnee-total-mis-hors-de-cause_1165279.html', 'https://www.lexpress.fr/actualite/societe/justice/catastrophe-d-azf-l-ex-directeur-du-site-condamne-a-de-la-prison-avec-sursis_1956627.html', 'https://www.assemblee-nationale.fr/dyn/17/textes/l17t0382_texte-adopte-seance', 'https://www.rfi.fr/fr/afrique/20210326-g%C3%A9nocide-des-tutsi-au-rwanda-la-france-a-failli-selon-le-rapport-duclert', 'https://www.franceinfo.fr/monde/afrique/rwanda/genocide-au-rwanda/genocide-au-rwanda-la-cour-de-cassation-confirme-le-non-lieu-en-faveur-de-militaires-francais-lors-des-massacres-de-bisesero_8185073.html', 'https://asdevilm.org/le-proces-en-correctionnelle-de-laffaire-apollonia/', 'https://www.francetvinfo.fr/sante/medicament/enquete-femmes-victimes-de-l-androcur-dans-les-coulisses-d-un-scandale-sanitaire_6883736.html', 'https://www.francetvinfo.fr/enquetes-franceinfo/le-ministre-des-transports-philippe-tabarot-vise-par-une-enquete-pour-detournement-de-fonds-publics-et-prise-illegale-d-interets_7011494.html', 'https://www.francetvinfo.fr/replay-radio/le-choix-franceinfo/piratage-de-france-travail-la-direction-avait-ete-alertee-sur-une-faille-de-securite_6536786.html', 'https://www.letemps.ch/suisse/un-litige-800-millions-francs-entre-personnage-cle-laffaire-fregates-taiwan-groupe-francais', 'https://www.monde-diplomatique.fr/2008/11/PARINGAUX/16447', 'https://www.lagazettefrance.fr/recherche?q=lecornu+narcy', 'https://www.lagazettefrance.fr/recherche?q=tabarot', 'https://www.lagazettefrance.fr/recherche?q=squarcini', 'https://www.lagazettefrance.fr/recherche?q=raoult', 'https://www.lagazettefrance.fr/recherche?q=kerbrat', 'https://www.lagazettefrance.fr/recherche?q=wildenstein', 'https://www.lagazettefrance.fr/recherche?q=lagard%C3%A8re+PNF', 'https://www.lagazettefrance.fr/recherche?q=orpea+initi%C3%A9', 'https://www.lagazettefrance.fr/recherche?q=apollonia', 'https://www.lagazettefrance.fr/recherche?q=alliot-marie', 'https://www.lagazettefrance.fr/recherche?q=sol%C3%A8re', 'https://www.lagazettefrance.fr/recherche?q=prise+ill%C3%A9gale+d%27int%C3%A9r%C3%AAts', 'https://www.lagazettefrance.fr/recherche?q=mis+en+examen+maire'], x.map(lambda u: art(u, 7800), ['https://www.autoritedelaconcurrence.fr/fr/communiques-de-presse/publicite-en-ligne-lautorite-sanctionne-meta-hauteur-de-275-millions-deuros', 'https://www.autoritedelaconcurrence.fr/fr/decision/relative-des-pratiques-mises-en-oeuvre-dans-le-secteur-de-la-prise-de-rendez-vous-medicaux', 'https://www.challenges.fr/entreprise/industrie/pour-les-deputes-kron-n-a-pas-brade-alstom-aux-americains-afin-d-echapper-a-la-justice_583125', 'https://www.challenges.fr/entreprise/energie/malmene-par-les-deputes-sur-l-affaire-alstom-ge-patrick-kron-plaide-non-coupable_578688', 'https://www.lexpress.fr/actualite/societe/justice/proxes-azf-grande-paroisse-condamnee-total-mis-hors-de-cause_1165279.html', 'https://www.lexpress.fr/actualite/societe/justice/catastrophe-d-azf-l-ex-directeur-du-site-condamne-a-de-la-prison-avec-sursis_1956627.html', 'https://www.assemblee-nationale.fr/dyn/17/textes/l17t0382_texte-adopte-seance', 'https://www.rfi.fr/fr/afrique/20210326-g%C3%A9nocide-des-tutsi-au-rwanda-la-france-a-failli-selon-le-rapport-duclert', 'https://www.franceinfo.fr/monde/afrique/rwanda/genocide-au-rwanda/genocide-au-rwanda-la-cour-de-cassation-confirme-le-non-lieu-en-faveur-de-militaires-francais-lors-des-massacres-de-bisesero_8185073.html', 'https://asdevilm.org/le-proces-en-correctionnelle-de-laffaire-apollonia/', 'https://www.francetvinfo.fr/sante/medicament/enquete-femmes-victimes-de-l-androcur-dans-les-coulisses-d-un-scandale-sanitaire_6883736.html', 'https://www.francetvinfo.fr/enquetes-franceinfo/le-ministre-des-transports-philippe-tabarot-vise-par-une-enquete-pour-detournement-de-fonds-publics-et-prise-illegale-d-interets_7011494.html', 'https://www.francetvinfo.fr/replay-radio/le-choix-franceinfo/piratage-de-france-travail-la-direction-avait-ete-alertee-sur-une-faille-de-securite_6536786.html', 'https://www.letemps.ch/suisse/un-litige-800-millions-francs-entre-personnage-cle-laffaire-fregates-taiwan-groupe-francais', 'https://www.monde-diplomatique.fr/2008/11/PARINGAUX/16447', 'https://www.lagazettefrance.fr/recherche?q=lecornu+narcy', 'https://www.lagazettefrance.fr/recherche?q=tabarot', 'https://www.lagazettefrance.fr/recherche?q=squarcini', 'https://www.lagazettefrance.fr/recherche?q=raoult', 'https://www.lagazettefrance.fr/recherche?q=kerbrat', 'https://www.lagazettefrance.fr/recherche?q=wildenstein', 'https://www.lagazettefrance.fr/recherche?q=lagard%C3%A8re+PNF', 'https://www.lagazettefrance.fr/recherche?q=orpea+initi%C3%A9', 'https://www.lagazettefrance.fr/recherche?q=apollonia', 'https://www.lagazettefrance.fr/recherche?q=alliot-marie', 'https://www.lagazettefrance.fr/recherche?q=sol%C3%A8re', 'https://www.lagazettefrance.fr/recherche?q=prise+ill%C3%A9gale+d%27int%C3%A9r%C3%AAts', 'https://www.lagazettefrance.fr/recherche?q=mis+en+examen+maire'])))


@essai
def liens():
    o = {}
    for q in ('lecornu', 'tabarot', 'squarcini', 'raoult', 'kerbrat', 'wildenstein', 'lagardere', 'orpea', 'apollonia', 'alliot-marie', 'solere', 'brétigny', 'azf', 'androcur', 'doctolib', 'castel', 'abbé pierre', 'détournement de fonds publics', 'prise illégale', 'favoritisme'):
        try:
            t = texte(telecharger('https://www.lagazettefrance.fr/recherche?q=' + Q(q), essais=1, delai=40)); o[q] = list(dict.fromkeys(re.findall(r'href="([^"]*/article/[^"]+)"', t)))[:14]
        except Exception as e: o[q] = repr(e)[:60]
    return o


@essai
def onu():
    b = telecharger('https://legal.un.org/riaa/cases/vol_XIX/199-221.pdf', essais=1, delai=60); open('/tmp/rw.pdf', 'wb').write(b)
    t = re.sub(r'\\s+', ' ', subprocess.run(['pdftotext', '/tmp/rw.pdf', '-'], capture_output=True, text=True).stdout); return [len(t), [t[max(0, m.start() - 600):m.start() + 700] for m in re.finditer('7 million', t)][:2], [t[max(0, m.start() - 100):m.start() + 500] for m in re.finditer('10 July 1985|Hao', t)][:3]]


def lancer(g):
    t = time.time()
    try: S[g.__name__] = g()
    except Exception as e:
        import traceback; S[g.__name__] = f'{type(e).__name__} {e}' + traceback.format_exc()[-900:]
    print(g.__name__, round(time.time() - t), 's', file=sys.stderr); S[g.__name__ + '_s'] = round(time.time() - t)


with ThreadPoolExecutor(7) as x: list(x.map(lancer, P))
open('sonde.json', 'w').write('{}'); print(json.dumps(S, ensure_ascii=False, indent=1, default=str))
#
# envoi 133 1798396888
