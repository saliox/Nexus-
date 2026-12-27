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



def cherche(q, c):
    time.sleep(.8)
    try: t = texte(telecharger('https://www.franceinfo.fr/recherche/?request=%s' % Q(q), delai=40))
    except Exception as e: return repr(e)[:80]
    return [h for h in dict.fromkeys(x for x in re.findall(r'href="([^"#]+)"', t) if re.search(c, x) and 'recherche' not in x and '.html' in x)][:9]


@essai
def src():
    U = ['https://www.franceinfo.fr/faits-divers/justice-proces/caisse-des-depots-les-hauts-fonctionnaires-jean-pierre-jouyet-et-augustin-de-romanet-condamnes-pour-des-contrats-de-complaisance-avec-le-criminologue-alain-bauer_7111860.html', 'https://france3-regions.franceinfo.fr/occitanie/hautes-pyrenees/tarbes/le-maire-de-tarbes-condamne-a-2-ans-de-prison-avec-sursis-75-000-euros-d-amende-et-2-ans-d-ineligibilite-3262625.html', 'https://france3-regions.franceinfo.fr/occitanie/hautes-pyrenees/tarbes/condamne-par-la-justice-le-maire-de-tarbes-demis-de-ses-fonctions-par-le-prefet-3266867.html', 'https://france3-regions.franceinfo.fr/normandie/eure/justice-sebastien-lecornu-a-t-il-favorise-un-ancien-journaliste-de-tf1-lors-de-la-commande-d-une-exposition-photo-dans-l-eure-3168216.html', 'https://www.franceinfo.fr/sports/foot/nasser-al-khelaifi/affaire-lagardere-le-president-du-psg-nasser-al-khelaifi-mis-en-examen-pour-complicite-d-abus-de-pouvoir_7072548.html', 'https://france3-regions.franceinfo.fr/centre-val-de-loire/loiret/orleans/charnier-d-oiseaux-proteges-liste-d-especes-a-eliminer-systeme-de-primes-l-accablante-enquete-sur-le-domaine-d-olivier-bouygues-en-sologne-3185991.html', 'https://www.franceinfo.fr/faits-divers/info-franceinfo-elle-etait-en-train-de-secouer-mon-fils-en-pleurs-le-groupe-people-baby-a-nouveau-face-a-des-soupcons-de-maltraitance-dans-une-de-ses-creches_5250568.html', 'https://france3-regions.francetvinfo.fr/provence-alpes-cote-d-azur/alpes-maritimes/je-ne-vois-pas-ce-qu-on-pourrait-me-reprocher-en-2022-philippe-tabarot-s-expliquait-deja-sur-ces-accusations-de-detournement-de-fonds-publics-3090352.html']
    with ThreadPoolExecutor(4) as x: return dict(zip(U, x.map(lambda u: art(u, 4600), U)))


@essai
def fi():
    o = {}
    for q, c in (('ancien ministre trafic influence décharge Orne', 'lambert|nonant|orne|decharge'), ('EDF ancien PDG favoritisme relaxe', 'proglio|edf'), ('EDF consultants favoritisme condamné', 'proglio|edf'), ('Ehpad inondations Biot condamnés', 'biot|ehpad'), ('inondations Biot maison de retraite procès', 'biot|ehpad|orpea'), ('PSG barbouzeries député mis en examen', 'renson|psg'), ('milliardaire Stérin commission enquête jugé', 'sterin'), ('Andy Kerbrat', 'kerbrat'), ('IHU Marseille information judiciaire', 'ihu|raoult'), ('Orpea ex-dirigeants jugés', 'orpea'), ('sous-marins Malaisie Thales procès', 'malaisie|sous-marins'), ('Kering accord fisc', 'kering'), ('maire condamné favoritisme 2026', 'maire'), ('sénateur mis en examen 2026', 'senat'), ('Parti socialiste maire condamné détournement 2026', 'socialiste|ps-|maire'), ('écologiste élu condamné 2026', 'ecolo|eelv')):
        o[q] = cherche(q, c)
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
# envoi 141 1798398155
