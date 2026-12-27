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
def cp():
    L = ['https://www.tribunal-de-paris.justice.fr/sites/default/files/2026-11/COMMUNIQUE%20DE%20PRESSE%20-LH%20FRENCH%20TECH-30.10.2026.pdf', 'https://www.tribunal-de-paris.justice.fr/sites/default/files/2026-07/260709_CP%20CJIP%20SHAD.pdf', 'https://www.tribunal-de-paris.justice.fr/sites/default/files/2026-03/260319_CP%20CJIP%20BALT.pdf', 'https://www.tribunal-de-paris.justice.fr/sites/default/files/2026-02/260218_CP%20CJIP%20PMC.pdf', 'https://www.tribunal-de-paris.justice.fr/sites/default/files/2025-12/251216_CP%20RD%20MIMI%20-%20VD.pdf', 'https://www.tribunal-de-paris.justice.fr/sites/default/files/2025-10/251003-CP%20APPEL%20PNF.pdf', 'https://www.tribunal-de-paris.justice.fr/sites/default/files/2025-09/250908%20CP%20CJIP%20Cr%C3%A9dit%20Agricole%20CIB.pdf', 'https://www.tribunal-de-paris.justice.fr/sites/default/files/2025-09/CP%20SURYS.pdf', 'https://www.tribunal-de-paris.justice.fr/sites/default/files/2025-07/250723_CP%20ORTC%20RNBV%20Dati%20VD.pdf', 'https://www.tribunal-de-paris.justice.fr/sites/default/files/2025-07/250704_CP%20DELIBERE%20LIBYE.pdf', 'https://www.tribunal-de-paris.justice.fr/sites/default/files/2025-07/250619_CP%20CJIP%20EXN%20VD.pdf', 'https://www.tribunal-de-paris.justice.fr/sites/default/files/2025-02/250211_CP%20CJIP%20KLUBB%20VD.pdf', 'https://www.tribunal-de-paris.justice.fr/sites/default/files/2024-09/240918_CP%20CJIP%20Danske%20Bank%20-%20VD.pdf', 'https://www.tribunal-de-paris.justice.fr/sites/default/files/2023-12/CPCJIPADPI.pdf', 'https://www.tribunal-de-paris.justice.fr/sites/default/files/2023-05/230517_CP CJIP BBSE pour diffusion.pdf', 'https://www.tribunal-de-paris.justice.fr/sites/default/files/2023-05/230517_CP CJIP GDE pour diffusion.pdf', 'https://www.tribunal-de-paris.justice.fr/sites/default/files/2022-10/221024_CP%20CJIP%20Cr%C3%A9dit%20Suisse%20VD.pdf', 'https://www.tribunal-de-paris.justice.fr/sites/default/files/2022-07/CP%20CJIP%20IDEMIA.pdf', 'https://www.tribunal-de-paris.justice.fr/sites/default/files/2022-07/CP%20CJIP%20DORIS.pdf', 'https://www.tribunal-de-paris.justice.fr/sites/default/files/2021-09/CP%20CJIP%20JPMORGAN%202%20Septembre%202021.pdf', 'https://www.tribunal-de-paris.justice.fr/sites/default/files/2021-07/2021_07_13_CP_CJIP_SYSTRA.pdf', 'https://www.tribunal-de-paris.justice.fr/sites/default/files/2026-12/CP%202026.12.14%2017%C3%A8me%20chambre.pdf', 'https://www.tribunal-de-paris.justice.fr/sites/default/files/2026-10/CP2026.09.30%2035%C3%A8me%20chambre%20-%20Annexe.pdf', 'https://www.tribunal-de-paris.justice.fr/sites/default/files/2026-10/CP%202026.09.29%2013%C3%A8me%20chambre.pdf', 'https://www.tribunal-de-paris.justice.fr/sites/default/files/2026-09/CP%2018092026%203%C3%A8me%20chambre.pdf', 'https://www.tribunal-de-paris.justice.fr/sites/default/files/2026-09/2026.09.15%20-%20CP%2015%C3%A8me%20chambre.pdf', 'https://www.tribunal-de-paris.justice.fr/sites/default/files/2026-07/CP2026.07.10%2013%C3%A8me%20chambre.pdf', 'https://www.tribunal-de-paris.justice.fr/sites/default/files/2026-07/CP2026.07.10%2015%C3%A8me%20chambre.pdf', 'https://www.tribunal-de-paris.justice.fr/sites/default/files/2026-07/CP%2009072026%203%C3%A8me%20chambre_0.pdf', 'https://www.tribunal-de-paris.justice.fr/sites/default/files/2026-07/CP2026.07.08%2024%C3%A8me%20chambre.pdf', 'https://www.tribunal-de-paris.justice.fr/sites/default/files/2026-07/CP2026.07.07%2015%C3%A8me%20chambre.pdf', 'https://www.tribunal-de-paris.justice.fr/sites/default/files/2026-07/CP2026.07.02%2010%C3%A8me%20chambre.pdf', 'https://www.tribunal-de-paris.justice.fr/sites/default/files/2026-06/CP2026.06.16%2015%C3%A8me%20chambre_2.pdf', 'https://www.tribunal-de-paris.justice.fr/sites/default/files/2026-06/CP2026.05.05%2017%C3%A8me%20chambre_0.pdf', 'https://www.tribunal-de-paris.justice.fr/sites/default/files/2026-04/CP2026.04.16%2032eme%20chambre_0.pdf', 'https://www.tribunal-de-paris.justice.fr/sites/default/files/2026-04/CP2026.03.13%2013%C3%A8me%20chambre.pdf', 'https://www.tribunal-de-paris.justice.fr/sites/default/files/2026-04/Communiqu%C3%A9%20r%C3%A9f%C3%A9r%C3%A9s%2026092024%20-%20Mesure%20d%27instruction%20in%20futurum%20-%20r%C3%A9f%C3%A9r%C3%A9%20pr%C3%A9ventif_0.pdf', 'https://www.tribunal-de-paris.justice.fr/sites/default/files/2026-06/29072024%20-%20Communiqu%C3%A9%203%C3%A8me%20chambre%20-%20JO.pdf', 'https://www.tribunal-de-paris.justice.fr/sites/default/files/2026-04/CP3emai2024.pdf', 'https://www.tribunal-de-paris.justice.fr/sites/default/files/2026-04/CP%208e%201804l2024.pdf', 'https://www.tribunal-de-paris.justice.fr/sites/default/files/2026-07/Communiqu%C3%A9%20de%20presse%20-%201ere%20chambre%2022.03.2022.pdf', 'https://www.tribunal-de-paris.justice.fr/sites/default/files/2026-07/Communiqu%C3%A9%20de%20presse%20-%2017%C3%A8me%20chambre%20-%202022.pdf', 'https://www.tribunal-de-paris.justice.fr/sites/default/files/2026-07/Communiqu%C3%A9%20de%20presse%20-%20PRPC%20-%2005.01.2022.pdf', 'https://www.tribunal-de-paris.justice.fr/sites/default/files/2026-07/Communiqu%C3%A9%20de%20presse%20-%20Ordonnance%20de%20r%C3%A9f%C3%A9r%C3%A9%20relative%20au%20blocage%20d%27un%20site%20h%C3%A9bergeant%20des%20donn%C3%A9es%20m%C3%A9dicales%20ill%C3%A9galement%20collect%C3%A9es.pdf', 'https://www.tribunal-de-paris.justice.fr/sites/default/files/2026-07/Communiqu%C3%A9%20de%20presse%20-%2018%C3%A8me%20chambre%20-%2025.02.2021.pdf', 'https://www.tribunal-de-paris.justice.fr/sites/default/files/2026-07/Communiqu%C3%A9%20de%20presse%20-%20P%C3%B4le%20social%20-%2015.01.2021.pdf', 'https://www.tribunal-de-paris.justice.fr/sites/default/files/2026-07/Communiqu%C3%A9%20de%20presse%20-%20D%C3%A9cision%20Leetchi%20-%2006.01.2021.pdf']
    def f(u):
        try:
            b = telecharger(u.replace(' ', '%20'), essais=1, delai=60); p = '/tmp/%d.pdf' % abs(hash(u)); open(p, 'wb').write(b); return re.sub(r'\s+', ' ', subprocess.run(['pdftotext', p, '-'], capture_output=True, text=True).stdout)[:4200]
        except Exception as e: return repr(e)[:100]
    with ThreadPoolExecutor(6) as x: return dict(zip(L, x.map(f, L)))


@essai
def src():
    U = {'cnil': ['https://www.cnil.fr/fr/conservation-des-mots-de-passe-sanction-5-millions-deuros', 'https://www.cnil.fr/fr/sanctions-cybersecurite-collectivites-territoriales', 'https://www.cnil.fr/fr/sanction-france-travail-2026', 'https://www.cnil.fr/fr/sanction-france-travail', 'https://www.cnil.fr/fr/violation-de-donnees-sanction-france-travail', 'https://www.clubic.com/actualite-595087-grosse-sanction-de-la-cnil-contre-free-lourdement-condamne-apres-la-cyberattaque-d-octobre-2024.html'], 'nucl': ['https://www.vie-publique.fr/loi/301926-essais-nucleaires-reconnaissance-des-victimes-proposition-de-loi'], 'rwanda': ['https://www.vie-publique.fr/rapport/279186-rapport-duclert-la-france-le-rwanda-et-le-genocide-des-tutsi-1990-1994', 'https://www.rfi.fr/fr/afrique/20210326-g%C3%A9nocide-des-tutsi-au-rwanda-la-france-a-failli-selon-le-rapport-duclert'], 'castel': ['https://www.challenges.fr/politique/une-filiale-du-groupe-castel-accusee-de-financer-des-groupes-armes-en-centrafrique_777460', 'https://www.francetvinfo.fr/monde/afrique/centrafrique/centrafrique-le-groupe-castel-accuse-d-avoir-finance-des-milices_4742879.html'], 'helvet': ['https://www.quechoisir.org/actualite-prets-toxiques-en-francs-suisses-helvet-immo-condamnation-record-pour-bnp-paribas-n76327/'], 'crecheppb': ['https://www.20minutes.fr/societe/4120759-20241112-creche-groupe-people-baby-vise-plainte-escroqueries', 'https://www.franceinfo.fr/faits-divers/bebe-retrouve-alcoolise-dans-une-creche-il-s-agit-d-un-un-incident-isole-assure-le-groupe-people-baby-gestionnaire-de-l-etablissement_8001000.html'], 'castera': ['https://www.europe1.fr/sport/noel-le-graet-retire-sa-plainte-contre-amelie-oudea-castera-qui-ne-sera-pas-jugee-pour-diffamation-par-la-cjr-4280445'], 'pericles': ['https://www.rfi.fr/fr/france/20250520-france-pierre-edouard-st%C3%A9rin-refuse-%C3%A0-nouveau-de-se-rendre-%C3%A0-une-audition-de-l-assembl%C3%A9e'], 'daubresse': ['https://www.francetvinfo.fr/politique/les-republicains/nord-le-senateur-marc-philippe-daubresse-mis-en-examen-pour-prise-illegale-d-interets_6032177.html'], 'rugy': ['http://www.rfi.fr/france/20190711-diners-travaux-rugy-rembourser-chaque-euro-conteste', 'https://www.francetvinfo.fr/replay-radio/8h30-fauvelle-dely/francois-de-rugy-a-rembourse-sans-contester-les-diners-a-lassemblee-nationale-et-a-quitte-son-logement-social_3587105.html'], 'kering': ['https://www.francetvinfo.fr/economie/entreprises/kering/']}
    def f(k): return {u: art(u, 3800) for u in U[k]}
    with ThreadPoolExecutor(8) as x: return dict(zip(U, x.map(f, U)))


def lancer(g):
    t = time.time()
    try: S[g.__name__] = g()
    except Exception as e:
        import traceback; S[g.__name__] = f'{type(e).__name__} {e}' + traceback.format_exc()[-900:]
    print(g.__name__, round(time.time() - t), 's', file=sys.stderr); S[g.__name__ + '_s'] = round(time.time() - t)


with ThreadPoolExecutor(7) as x: list(x.map(lancer, P))
open('sonde.json', 'w').write('{}'); print(json.dumps(S, ensure_ascii=False, indent=1, default=str))
#
# envoi 130 1798396336
