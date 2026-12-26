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


L = {'andrieux-subventions': [(1, 'https://www.publicsenat.fr/article/politique/dans-la-douleur-le-ps-marseillais-tente-de-tourner-la-page-andrieux-avant-les'), (2, 'https://www.mediaterranee.com/2232013-marseille-sylvie-andrieux-condamnee-un-de-prison-ferme.html')], 'bagayoko-ratp': [(1, 'https://www.tribunal-de-paris.justice.fr/sites/default/files/2026-08/260824_CP%20M.%20BAGAYOKO%20RATP.pdf')], 'balkany-fraude-fiscale': [(1, 'https://www.europe1.fr/node/158613'), (2, 'https://www.dalloz-actualite.fr/flash/condamnations-alourdies-en-appel-pour-epoux-balkany'), (3, 'https://www.dalloz-actualite.fr/flash/epoux-balkany-culpabilite-confirmee-mais-cassation-partielle'), (4, 'https://www.europe1.fr/node/49919'), (5, 'https://www.publicsenat.fr/actualites/non-classe/patrick-balkany-relaxe-pour-corruption-mais-condamne-pour-blanchiment-146411'), (6, 'https://www.europe1.fr/node/161008'), (7, 'https://www.cours-appel.justice.fr/sites/default/files/2020-05/2020%2005%2027%20CP%20Balkany%20-%20condamnation%20blanchiment_0.pdf')], 'bridey-frais-de-mandat': [(1, 'https://www.parlons-politique.fr/actualite-nationale/quand-des-frais-de-mandat-financent-spa-et-vin-la-confiance-publique-vacille-et-lineligibilite-devient-un-signal-fort_20379/'), (2, 'https://beninwebtv.bj/deux-ans-de-prison-avec-sursis-pour-lex-depute-lrem-jean-jacques-bridey-pour-detournement-de-fonds-publics/')], 'cahuzac-fraude': [(1, 'https://www.cours-appel.justice.fr/sites/default/files/2018-06/ComPresse_Cahuzac.pdf')], 'ciotti-parking-nice': [(1, 'https://www.leclubdesjuristes.com/en-bref/eric-ciotti-le-parquet-de-nice-ouvre-une-enquete-pour-detournement-de-fonds-publics-lors-de-sa-campagne-pour-pour-les-legislatives-de-2022-6277/')], 'corbeil-achat-de-votes': [(1, 'https://www.francebleu.fr/infos/faits-divers-justice/achat-de-votes-a-corbeil-essonnes-l-ex-maire-jean-pierre-bechter-condamne-a-deux-ans-de-prison-avec-1652800960'), (2, 'https://france3-regions.francetvinfo.fr/paris-ile-de-france/essonne/jean-pierre-bechter-ancien-maire-corbeil-essonnes-condamne-2-ans-prison-ferme-1906770.html')], 'dati-perquisitions-2025': [(1, 'https://www.tribunal-de-paris.justice.fr/sites/default/files/2025-12/CP%20PERQUISITION%20ALPHAONE%20VD.pdf')], 'epstein-files-aidan': [(1, 'https://www.tribunal-de-paris.justice.fr/sites/default/files/2026-03/260324-%20CP%20perquisitions%20dossier%20AIDAN.pdf')], 'falco-frigo': [(1, 'https://www.leclubdesjuristes.com/?p=10859'), (2, 'https://www.franceinfo.fr/faits-divers/justice-proces/detournement-de-fonds-publics-15-mois-de-prison-avec-sursis-et-trois-ans-de-peine-d-ineligibilite-requis-contre-l-ancien-maire-de-toulon-hubert-falco_8335212.html')], 'falco-metropole': [(1, 'https://www.franceinfo.fr/faits-divers/justice-proces/detournement-de-fonds-publics-15-mois-de-prison-avec-sursis-et-trois-ans-de-peine-d-ineligibilite-requis-contre-l-ancien-maire-de-toulon-hubert-falco_8335212.html'), (2, 'https://france3-regions.franceinfo.fr/provence-alpes-cote-d-azur/var/toulon/detournements-de-fonds-publics-15-mois-de-prison-avec-sursis-et-trois-ans-d-ineligibilite-requis-contre-hubert-falco-ex-maire-de-toulon-3468785.html'), (3, 'https://france3-regions.franceinfo.fr/provence-alpes-cote-d-azur/var/toulon/l-ancien-maire-de-toulon-hubert-falco-de-nouveau-renvoye-devant-la-justice-pour-detournements-de-fonds-publics-3446508.html')], 'fedorova-influence': [(1, 'https://www.franceinfo.fr/societe/justice/xenia-fedorova-visee-par-une-enquete-pour-non-declaration-d-activites-d-influence-etrangere_8332968.html')], 'fonds-josefa': [(1, 'https://www.tribunal-de-paris.justice.fr/sites/default/files/2026-10/CP%202026.10.01%2031%C3%A8me%20chambre.pdf')], 'gillibert-escroquerie': [(1, 'https://www.vie-publique.fr/eclairage/19542-la-cour-de-justice-de-la-republique-une-institution-contestee'), (2, 'https://www.leclubdesjuristes.com/justice/cour-de-justice-de-la-republique-dix-ministres-mis-en-cause-dans-le-passe-1430/')], 'hidalgo-deplacements': [(1, 'https://www.tribunal-de-paris.justice.fr/sites/default/files/2026-11/261123_CP%20Frais%20de%20repr%C3%A9sentation%20Paris.pdf')], 'hue-gifco': [(1, 'https://www.universalis.fr/evenement/14-novembre-2001-relaxe-de-robert-hue-dans-l-affaire-du-financement-du-p-c-f/')], 'karachi-balladur': [(1, 'https://www.actu-juridique.fr/droit-penal/volet-financier-de-karachi-edouard-balladur-relaxe-francois-leotard-condamne/'), (2, 'https://www.leclubdesjuristes.com/justice/cour-de-justice-de-la-republique-dix-ministres-mis-en-cause-dans-le-passe-1430/'), (3, 'https://www.leclubdesjuristes.com/en-bref/affaire-karachi-lex-directeur-de-campagne-dedouard-balladur-relaxe-en-appel-8891/'), (4, 'https://www.dalloz-actualite.fr/flash/affaire-karachi-condamnation-definitive-de-l-ancien-ministre-de-defense')], 'lang-institut-monde-arabe': [(1, 'https://www.tribunal-de-paris.justice.fr/sites/default/files/2026-02/260216_CP%20perquisitions%20IMA.pdf')], 'lefebvre-i24news': [(1, 'https://www.tribunal-de-paris.justice.fr/sites/default/files/2026-11/CP%202026.11.13%2017%C3%A8me%20chambre.pdf')], 'lorho-bompard-emploi': [(1, 'https://www.francebleu.fr/infos/faits-divers-justice/le-maire-d-orange-condamne-a-cinq-ans-d-ineligibilite-pour-detournement-de-fonds-publics-1357827'), (2, 'https://www.humanite.fr/politique/rassemblement-national/le-maire-dextreme-droite-dorange-yann-bompard-condamne-a-cinq-ans-dineligibilite'), (3, 'https://www.ledauphine.com/faits-divers-justice/2026/02/04/detournements-de-fonds-publics-yann-bompard-et-marie-france-lorho-font-appel'), (4, 'https://france3-regions.franceinfo.fr/provence-alpes-cote-d-azur/vaucluse/avignon/yann-bompard-perd-a-nouveau-son-siege-de-maire-son-pere-jacques-brigue-un-sixieme-mandat-3315426.html'), (5, 'https://conseil-etat.fr/Media/actualites/documents/2025/octobre-2025/505689.pdf')], 'mckinsey-campagnes': [(1, 'https://www.europe1.fr/node/75190'), (2, 'https://www.publicsenat.fr/actualites/politique/affaire-mckinsey-toute-la-lumiere-doit-etre-faite-demandent-les-senateurs-de'), (3, 'https://www.publicsenat.fr/actualites/politique/cabinet-de-conseils-le-parquet-national-financier-annonce-une-saisie-de-65-millions-deuros-dans-lenquete-pour-fraude-fiscale-autour-de-mckinsey'), (4, 'https://www.tribunal-de-paris.justice.fr/sites/default/files/2026-09/260904_CP%20McKINSEY.pdf')], 'mercier-emplois-familiaux': [(1, 'https://france3-regions.francetvinfo.fr/auvergne-rhone-alpes/rhone/lyon/michel-merciere-ex-president-du-departement-rhone-condamne-a-18-mois-de-prison-avec-sursis-et-20-000-euros-d-amende-2918982.html'), (2, 'https://www.leprogres.fr/faits-divers-justice/2023/02/06/emplois-familiaux-fictifs-suite-a-sa-condamnation-michel-mercier-ne-fait-pas-appel')], 'morandini-condamnations': [(1, 'https://www.leclubdesjuristes.com/en-bref/jean-marc-morandini-definitivement-condamne-pour-corruption-de-mineurs-13678/'), (2, 'https://www.lefigaro.fr/faits-divers/jean-marc-morandini-condamne-en-appel-a-18-mois-de-prison-avec-sursis-pour-harcelement-sexuel-20250127')], 'negre-ministere-culture': [(1, 'https://www.tribunal-de-paris.justice.fr/sites/default/files/2026-02/2026-02-05%20-%20information%20aux%20victimes%20-%20affaire%20Christian%20Negre.pdf')], 'pellerin-classement': [(1, 'https://www.tribunal-de-paris.justice.fr/sites/default/files/2021-07/2021_07_01%20-%20CP%20du%20PNF%20Fleur%20Pellerin.pdf')], 'retractation-takieddine': [(1, 'https://www.tribunal-de-paris.justice.fr/sites/default/files/2026-11/COMMUNIQUE%20DE%20PRESSE-CP%20ORTC%20r%C3%A9tractation%20Ziad%20TAKIEDDINE.pdf'), (2, 'https://www.leclubdesjuristes.com/en-bref/affaire-de-la-fausse-retractation-de-ziad-takieddine-nicolas-sarkozy-carla-bruni-et-mimi-marchand-renvoyes-en-proces-en-2027-18663/')], 'royal-ambassadrice-poles': [(1, 'https://www.tribunal-de-paris.justice.fr/sites/default/files/2021-07/2021_06_28%20-%20CP%20S%C3%A9gol%C3%A8ne%20ROYAL%20ambassadrice%20des%20p%C3%B4les.pdf'), (2, 'https://www.tribunal-de-paris.justice.fr/sites/default/files/2021-07/CP%20PNF%2015%20janvier%202020.pdf')], 'royal-diffamation': [(1, 'https://www.vie-publique.fr/eclairage/19542-la-cour-de-justice-de-la-republique-une-institution-contestee'), (2, 'https://www.leclubdesjuristes.com/justice/cour-de-justice-de-la-republique-dix-ministres-mis-en-cause-dans-le-passe-1430/')], 'rue-d-aubagne': [(1, 'https://www.franceinfo.fr/faits-divers/effondrement-d-immeubles-a-marseille/effondrements-de-la-rue-d-aubagne-le-parquet-de-marseille-fait-appel-vers-un-nouveau-proces-pour-15-des-16-prevenus_7391008.html'), (2, 'https://www.franceinfo.fr/faits-divers/immeubles-effondres-a-marseille/proces-en-appel-des-effondrements-de-la-rue-d-aubagne-jusqu-a-trois-ans-de-prison-ferme-requis-contre-les-prevenus_8325363.html'), (3, 'https://www.franceinfo.fr/faits-divers/effondrement-d-immeubles-a-marseille/proces-de-la-rue-d-aubagne-prison-ferme-pour-trois-proprietaires_7362750.html')], 'soral-axe-resistance': [(1, 'https://www.tribunal-de-paris.justice.fr/sites/default/files/2026-04/CP2026.02.2616%C3%A8mechambre_0.pdf')], 'strauss-kahn-carlton': [(1, 'https://france3-regions.franceinfo.fr/hauts-de-france/2015/06/12/carlton-dsk-le-jugement-pour-les-13-prevenus-745601.html'), (2, 'https://www.france24.com/fr/20150612-affaire-proces-carlton-lille-dsk-relaxe-accusation-proxenetisme-aggrave')], 'szpiner-logement': [(1, 'https://www.tribunal-de-paris.justice.fr/sites/default/files/2026-07/2026-07-16%20-%20CP%20mise%20en%20examen%20SZPINER.pdf')], 'telegram-durov': [(1, 'https://www.tribunal-de-paris.justice.fr/sites/default/files/2024-08/2024-08-28%20-%20CP%20TELEGRAM%20mise%20en%20examen.pdf')], 'villepin-statuettes': [(1, 'https://www.tribunal-de-paris.justice.fr/sites/default/files/2026-12/260412_CP%20DE%20VILLEPIN%20-%20Classement%20sans%20suite.pdf'), (2, 'https://www.tribunal-de-paris.justice.fr/sites/default/files/2026-06/20260520-CP%20PNF%20du%2020%20mai%202026.pdf')]}


@essai
def reponses():
    M = re.compile(r"avocat|conteste|contest[ée]|nie |a ni[ée]|affirm|assur|clam|innocen|sérénité|réag|dénonc|se défend|défense|communiqué|bonne foi|regrett|présent[ée] ses excuses|fait appel|pourvoi|reconn", re.I)
    def un(x):
        i, n, u = x
        try: t = art(u, 14000)
        except Exception as e: return [i, n, repr(e)[:60]]
        P = [p.strip() for p in re.split(r'(?<=[.!?»"])\s+|\|', t)]
        return [i, n, [p[:420] for p in P if M.search(p) and 40 < len(p)][:14]]
    with ThreadPoolExecutor(6) as ex: return list(ex.map(un, [(i, n, u) for i, S in L.items() for n, u in S]))


def lancer(g):
    t = time.time()
    try: S[g.__name__] = g()
    except Exception as e:
        import traceback; S[g.__name__] = f'{type(e).__name__} {e}' + traceback.format_exc()[-900:]
    print(g.__name__, round(time.time() - t), 's', file=sys.stderr); S[g.__name__ + '_s'] = round(time.time() - t)


with ThreadPoolExecutor(7) as x: list(x.map(lancer, P))
open('sonde.json', 'w').write('{}'); print(json.dumps(S, ensure_ascii=False, indent=1, default=str))
#
# envoi 118 1798293491
