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
def liens():
    def f(q):
        L = {}
        try:
            t = texte(telecharger('https://www.lagazettefrance.fr/recherche?q=' + Q(q), essais=1, delai=40))
            for b in re.split(r'(?=<a\b[^>]*href="[^"]*/article/)', t)[1:]:
                u = re.search(r'/article/([^"?]+)', b).group(1); d = re.search(r'\d\d/\d\d/20\d\d', b[:2500]); L.setdefault(u, d.group(0) if d else '?')
                if L[u] == '?' and d: L[u] = d.group(0)
        except Exception as e: L[repr(e)[:50]] = 1
        time.sleep(.5); return L
    QS = ['Proglio relaxé', 'Proglio condamné', 'Romanet relaxé', 'Caisse des dépôts relaxés', 'Orpea Biot condamné', 'Biot Ehpad jugement', 'Alain Lambert appel', 'Tarbes Trémège appel', 'Olivier Bouygues condamné chasse', 'Olivier Bouygues Rouzaud', 'Ratenon', 'Renson PSG', 'Thales corruption', 'RN Loustau', 'Al-Khelaïfi', 'Bardella Anticor', 'Brétigny SNCF condamnée', 'Xynthia procès', 'Millas appel', 'député mis en examen 2026', 'ministre mis en examen 2026', 'préfet condamné', 'Ubisoft appel harcèlement', 'affaire Pierucci Alstom', 'Kering fraude fiscale', 'Free amende Cnil', 'France Travail amende Cnil', 'People & Baby crèche', 'Helvet Immo', 'Stérin tribunal', 'Rwanda Cour de cassation Bisesero', 'essais nucléaires Polynésie loi indemnisation']
    with ThreadPoolExecutor(4) as x: return dict(zip(QS, x.map(f, QS)))


@essai
def src():
    S = ['affaire-abbe-pierre-la-justice-n-ouvrira-pas-d-enquete-la-non-denonciation-des-faits-est-prescrite', 'affaire-abbe-pierre-un-an-apres-douze-nouvelles-victimes-et-un-fonds-de-reparation', 'anticor-va-demander-qu-un-juge-d-instruction-enquete-pour-detournement-de-fonds-publics-contre-bardella', 'apollonia-sept-ans-ferme-pour-le-couple-au-centre-de-l-enorme-escroquerie-immobiliere', 'arnaud-lagardere-la-chute-de-l-heritier-d-un-empire-francais', 'arnaud-lagardere-reprend-la-tete-de-son-groupe-apres-une-decision-de-justice-en-sa-faveur', 'barbouzeries-au-profit-de-lvmh-bernard-squarcini-condamne-a-deux-ans-ferme', 'condamne-dans-une-affaire-de-marches-publics-le-maire-de-tarbes-bientot-destitue', 'doctolib-condamne-a-4-6-millions-d-euros-d-amende-pour-abus-de-position-dominante', 'drogue-et-frais-de-mandat-braun-pivet-saisit-le-deontologue-du-cas-du-depute-lfi-andy-kerbrat', 'droits-tele-le-president-du-psg-nasser-al-khelaifi-vise-en-france-par-une-enquete-pour-prise-illegale-d-interets', 'enquete-sur-les-campagnes-electorales-du-rn-loustau-poursuivi-chatillon-aussi-presente-a-la-justice', 'harcelement-chez-ubisoft-jusqu-a-trois-ans-avec-sursis-pour-trois-ex-cadres', 'hydroxychloroquine-contre-le-covid-une-etude-fondatrice-de-l-ere-raoult-retractee', 'inondations-de-biot-le-recit-du-chaos-au-proces-d-orpea-et-de-l-ex-maire', 'l-ancien-ministre-alain-lambert-condamne-pour-trafic-d-influence-passif', 'l-ex-pdg-d-edf-henri-proglio-vise-par-une-enquete-pour-corruption-et-abus-de-biens-sociaux', 'la-reunion-un-depute-lfi-condamne-a-six-mois-de-prison-avec-sursis-pour-conduite-en-etat-d-ivresse', 'le-maire-lr-de-tarbes-juge-pour-favoritisme-plaide-des-erreurs', 'lidl-condamne-a-payer-plus-de-23-millions-d-euros-a-carrefour-pour-des-publicites-trompeuses', 'orpea-deux-ex-dirigeants-en-detention-provisoire-apres-l-ouverture-d-une-information-judiciaire', 'orpea-perquisitions-en-france-et-en-europe-dans-l-enquete-sur-des-soupcons-d-infractions-financieres', 'premiere-demande-d-indemnisation-d-une-victime-de-l-abbe-pierre', 'proces-d-olivier-bouygues-pour-chasse-illegale-le-milliardaire-attend-son-jugement', 'soupcons-de-corruption-le-parquet-national-financier-enquete-sur-les-activites-de-thales-en-azerbaidjan', 'soupcons-de-favoritisme-a-la-caisse-des-depots-le-proces-de-six-hommes-dont-le-patron-d-adp-renvoye-au-25-novembre', 'soupcons-de-favoritisme-a-la-caisse-des-depots-proces-de-six-hommes-dont-le-patron-d-adp', 'soupcons-de-favoritisme-deux-ans-de-prison-avec-sursis-requis-contre-l-ex-pdg-d-edf-henri-proglio', 'trafic-d-influence-autour-du-psg-l-ancien-vice-president-macroniste-de-l-assemblee-hugues-renson-mis-en-examen']
    with ThreadPoolExecutor(5) as x: return dict(zip(S, x.map(lambda u: art('https://www.lagazettefrance.fr/article/' + u, 5200), S)))


def lancer(g):
    t = time.time()
    try: S[g.__name__] = g()
    except Exception as e:
        import traceback; S[g.__name__] = f'{type(e).__name__} {e}' + traceback.format_exc()[-900:]
    print(g.__name__, round(time.time() - t), 's', file=sys.stderr); S[g.__name__ + '_s'] = round(time.time() - t)


with ThreadPoolExecutor(7) as x: list(x.map(lancer, P))
open('sonde.json', 'w').write('{}'); print(json.dumps(S, ensure_ascii=False, indent=1, default=str))
#
# envoi 135 1798397192
