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


U = ['https://france3-regions.franceinfo.fr/paris-ile-de-france/yvelines/tres-difficile-pour-la-famille-le-policier-condamne-en-appel-pour-le-meurtre-d-olivio-gomes-se-pourvoit-en-cassation-3460583.html', 'https://france3-regions.francetvinfo.fr/bretagne/ille-et-vilaine/rennes/mort-de-steve-maia-canico-la-question-n-est-pas-celle-de-la-responsabilite-mais-de-la-culpabilite-analyse-l-avocate-de-la-famille-3035474.html', 'https://france3-regions.francetvinfo.fr/paris-ile-de-france/hauts-de-seine/violences-policieres-un-bicot-comme-ca-ca-nage-pas-des-policiers-relaxes-de-faits-de-violence-lors-d-une-interpellation-2873423.html', 'https://france3-regions.francetvinfo.fr/pays-de-la-loire/loire-atlantique/nantes/mort-de-steve-a-nantes-il-n-y-aura-pas-de-proces-en-appel-3038060.html', 'https://france3-regions.francetvinfo.fr/pays-de-la-loire/mayenne/affaire-du-lait-contamine-lactalis-reclame-plus-d-un-milliard-d-euros-au-laboratoire-eurofins-2876294.html', 'https://france3-regions.francetvinfo.fr/provence-alpes-cote-d-azur/bouches-du-rhone/marseille/mort-de-zineb-redouane-le-crs-auteur-du-tir-de-grenade-lacrymogene-mis-en-examen-pour-homicide-involontaire-3067927.html', 'https://lessentieldeleco.fr/9718-prisma-media-touche-106-millions-et-prevoit-de-supprimer-40-de-ses-postes/', 'https://www.acrimed.org/Medias-francais-qui-possede-quoi', 'https://www.cbnews.fr/medias/bauer-media-group-nouveau-proprietaire-tele-7-jours', 'https://www.cbnews.fr/medias/clap-fin-c8-nrj-12-tnt-maintenant', 'https://www.cbnews.fr/medias/unify-group-finalise-rachat-sciences-avenir-recherche', 'https://www.cbnews.fr/medias/vente-valeurs-actuelles-trio-investisseurs-dont-pierre-edouard-sterin-finalisee', 'https://www.cours-appel.justice.fr/sites/default/files/2026-03/20260305_CP_Affaire_NAHEL.pdf', 'https://www.franceinfo.fr/faits-divers/adama-traore/dix-ans-apres-la-mort-d-adama-traore-la-cour-europeenne-des-droits-de-l-homme-va-reexaminer-le-dossier_8341478.html', 'https://www.franceinfo.fr/faits-divers/adolescent-tue-par-un-policier-a-nanterre/mort-de-nahel-merzouk-en-2023-la-cour-d-appel-de-versailles-confirme-le-renvoi-du-policier-devant-les-assises-pour-meurtre_8295785.html', 'https://www.franceinfo.fr/faits-divers/arrestation-violente-a-aulnay-sous-bois/affaire-theo-luhaka-les-trois-policiers-condamnes-a-des-peines-de-trois-a-douze-mois-de-prison-avec-sursis-pour-la-violente-interpellation-du-jeune-homme_6313650.html', 'https://www.franceinfo.fr/faits-divers/justice-proces/le-proces-de-trois-policiers-juges-pour-la-mort-de-cedric-chouviat-renvoye-au-mois-de-juin-2027_8254462.html', 'https://www.franceinfo.fr/faits-divers/police/violences-policieres/un-policier-condamne-en-appel-a-huit-ans-de-prison-pour-le-meurtre-d-olivio-gomes-en-2020_8288852.html', 'https://www.franceinfo.fr/internet/reseaux-sociaux/auditions-de-pavel-dourov-devant-la-justice-le-patron-de-telegram-assure-que-le-reseau-n-a-pas-ete-cree-pour-les-criminels_7020596.html', 'https://www.franceinfo.fr/internet/reseaux-sociaux/telegram-la-justice-allege-le-controle-judiciaire-de-pavel-durov-fondateur-de-la-messagerie-chiffree-a-partir-du-10-juillet_7324476.html', 'https://www.franceinfo.fr/politique/affaire/affaire-alexis-kohler/affaire-alexis-kohler-le-parquet-national-financier-requiert-un-non-lieu-en-faveur-de-l-ancien-secretaire-general-de-l-elysee-mis-en-examen-pour-prise-illegale-d-interets_8206445.html', 'https://www.franceinfo.fr/politique/gouvernement-d-edouard-philippe/abandon-de-l-aeroport-evacuation-de-la-zad-ce-qu-il-faut-retenir-des-annonces-d-edouard-philippe-sur-notre-dame-des-landes_2566121.html', 'https://www.franceinfo.fr/politique/les-republicains/la-metropole-de-nice-dirigee-par-eric-ciotti-a-ete-perquisitionnee_6909293.html', 'https://www.lagazettefrance.fr/article/le-fondateur-de-telegram-pavel-durov-a-quitte-temporairement-la-france-pour-dubai', 'https://www.letemps.ch/economie/les-magazines-challenges-sciences-et-avenir-et-la-recherche-passent-aux-mains-de-lvmh', 'https://www.louishachettegroup.com/en/press-releases-lhg/louis-hachette-group-announces-the-sale-of-prisma-medias-luxury-division-and-vivendis-acquisition-of-a-stake-in-prisma-group/', 'https://www.lvmh.com/fr/publications/lvmh-acquires-les-editions-croque-futur', 'https://www.lyonmag.com/article/132686/grenoble-eric-piolle-mal-a-l-aise-face-a-son-opposition-qui-reclame-sa-demission', 'https://www.publicsenat.fr/actualites/politique/soumission-chimique-lancien-senateur-joel-guerriau-condamne-a-4-ans-de-prison-va-faire-appel']


@essai
def adresses():
    from urllib.request import Request, urlopen
    from commun import UA
    o = {}
    for u in U:
        time.sleep(.5)
        try:
            with urlopen(Request(u, headers=UA), timeout=40) as r:
                b = r.read(900000).decode('utf-8', 'replace'); c = re.search(r'rel="canonical"[^>]*href="([^"]+)"|href="([^"]+)"[^>]*rel="canonical"', b); o[u] = [r.status, r.geturl() if r.geturl() != u else '=', (c.group(1) or c.group(2)) if c else None]
        except Exception as e: o[u] = repr(e)[:90]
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
# envoi 119 1798293686
