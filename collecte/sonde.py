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


@essai
def lus(): return {u: art(u) for u in ["https://www.franceinfo.fr/enquetes-franceinfo/karim-bouamrane-soupcon-d-emploi-de-complaisance-en-seine-saint-denis_8018957.html", "https://www.franceinfo.fr/replay-radio/le-choix-franceinfo/a-saint-denis-les-delicates-interventions-de-bally-bagayoko-en-faveur-de-deux-freres-condamnes-pour-trafic-de-drogue_8061467.html", "https://www.franceinfo.fr/enquetes-franceinfo/info-radio-france-c-est-une-bombe-a-retardement-comment-le-rn-a-laisse-en-place-un-depute-soupconne-de-detournements-d-argent-public_8195957.html", "https://www.franceinfo.fr/enquetes-franceinfo/enquete-deux-hommes-accusent-joaquim-pueyo-d-attouchements-sur-mineurs_8177357.html", "https://www.franceinfo.fr/enquetes-franceinfo/enquete-matthieu-pigasse-les-reseaux-du-banquier-de-gauche-au-pays-de-trump_8313234.html", "https://www.franceinfo.fr/culture/cinema/enquete-comment-le-milliardaire-d-extreme-droite-pierre-edouard-sterin-s-est-lance-dans-le-cinema-en-toute-discretion_8066567.html", "https://www.franceinfo.fr/faits-divers/justice-proces/detournement-de-fonds-publics-15-mois-de-prison-avec-sursis-et-trois-ans-de-peine-d-ineligibilite-requis-contre-l-ancien-maire-de-toulon-hubert-falco_8335212.html", "https://www.franceinfo.fr/economie/enquete-francetv-ce-genre-de-montant-en-caisse-n-existe-pas-comment-des-magasins-carrefour-sont-soupconnes-de-detourner-l-argent-des-promotions_8237773.html", "https://www.franceinfo.fr/france/guadeloupe/eau-detournee-pour-des-hotels-et-particuliers-80-000-personnes-sans-eau-potable-enquete-sur-le-scandale-des-robinets-a-sec-en-guadeloupe_8192612.html", "https://www.franceinfo.fr/monde/la-france-a-t-elle-leve-des-sanctions-contre-un-oligarque-proche-de-poutine-pour-faire-liberer-un-otage-francais_8215409.html", "https://www.franceinfo.fr/economie/fraude/le-parquet-national-financier-annonce-une-saisie-de-65-millions-d-euros-dans-l-enquete-pour-fraude-fiscale-autour-du-cabinet-de-conseil-mckinsey_8177375.html", "https://www.franceinfo.fr/enquetes-franceinfo/enquete-periscolaire-enquete-sur-les-origines-d-un-scandale_8175932.html", "https://www.franceinfo.fr/enquetes-franceinfo/scandale-du-periscolaire-a-paris-des-parents-toujours-sous-pression_8074436.html", "https://www.franceinfo.fr/replay-jt/france-2/20-heures/produits-importes-des-colonies-israeliennes-scandale-dans-nos-rayons_8288924.html", "https://www.franceinfo.fr/environnement/pollution/pollution-de-l-air/enquete-franceinfo-les-industriels-sont-tout-puissants-ici-comment-l-ammoniac-et-les-particules-fines-polluent-l-air-et-la-vie-des-habitants-de-saint-malo_8226484.html", "https://www.franceinfo.fr/faits-divers/justice-proces/sept-policiers-municipaux-de-villeneuve-saint-georges-juges-pour-violences-aggravees_8322999.html", "https://www.franceinfo.fr/faits-divers/police/violences-policieres/vous-etes-tellement-dans-le-deni-un-a-deux-ans-de-prison-avec-sursis-requis-contre-des-policiers-juges-pour-des-violences-lors-de-l-interpellation-de-flavel-a-noisiel_8329488.html", "https://www.franceinfo.fr/societe/drogue/j-etais-aveugle-par-l-argent-facile-a-marseille-le-proces-d-un-policier-soupconne-de-corruption-au-profit-de-narcotrafiquants_8322099.html", "https://www.franceinfo.fr/enquetes-franceinfo/enquete-scandale-du-logiciel-espion-pegasus-de-nouvelles-preuves-contre-le-maroc_8109245.html", "https://www.franceinfo.fr/politique/soupcons-d-ingerences-venues-d-israel-enquete-sur-la-tentative-de-destabilisation-qui-aurait-vise-des-candidats-lfi-aux-municipales_8031809.html", "https://www.franceinfo.fr/enquetes-franceinfo/enquete-francetv-faux-site-ecolo-photos-generees-par-ia-les-dessous-d-une-operation-d-ingerence-iranienne-en-france_8276882.html", "https://www.franceinfo.fr/enquetes-franceinfo/enquete-un-principe-actif-piquant-et-des-substances-pour-le-diffuser-la-composition-de-la-grenade-lacrymogene-mp7-devoilee_8314992.html", "https://www.franceinfo.fr/enquetes-franceinfo/un-scandale-de-sante-publique-qui-emerge-apres-la-mort-du-comedien-arnaud-denis-enquete-sur-les-protheses-de-hernies_8259347.html", "https://www.franceinfo.fr/enquetes-franceinfo/les-jeux-video-integres-au-parcours-scolaire-les-dessous-d-un-arbitrage-de-matignon-qui-pose-question_7987550.html", "https://www.franceinfo.fr/politique/affaire/affaire-alexis-kohler/affaire-alexis-kohler-le-parquet-national-financier-requiert-un-non-lieu-en-faveur-de-l-ancien-secretaire-general-de-l-elysee-mis-en-examen-pour-prise-illegale-d-interets_8206445.html", "https://www.franceinfo.fr/societe/justice/l-ancien-maire-de-levallois-perret-patrick-balkany-condamne-a-de-la-prison-ferme-dans-deux-affaires-de-detournement-de-fonds-publics_8033813.html", "https://www.franceinfo.fr/societe/justice/nicolas-sarkozy-et-carla-bruni-sont-renvoyes-en-proces-dans-l-affaire-de-la-fausse-retractation-de-ziad-takieddine-notamment-pour-association-de-malfaiteurs_8297655.html", "https://www.franceinfo.fr/politique/affaire/agression-d-yvan-colonna-en-prison/mort-d-yvan-colonna-les-juges-d-instruction-ordonnent-un-proces-pour-assassinat-en-relation-avec-une-entreprise-terroriste_7965989.html", "https://www.franceinfo.fr/politique/modem/assistants-parlementaires-du-modem/francois-bayrou-a-nouveau-relaxe-en-appel-dans-l-affaire-des-assistants-parlementaires-d-eurodeputes-du-modem_8333589.html", "https://www.franceinfo.fr/monde/russie/cnews-650-000-euros-d-amende-pour-des-sequences-sur-gaza-et-l-ukraine_8329272.html", "https://www.franceinfo.fr/monde/russie/enquete-franceinfo-on-l-appelait-poutine-girl-comment-la-france-verrouille-les-demandes-de-visas-diplomatiques-russes-pour-limiter-les-risques-d-espionnage_8204495.html", "https://www.franceinfo.fr/monde/russie/la-france-a-la-rescousse-d-un-oligarque-russe_8216800.html", "https://www.franceinfo.fr/environnement/pollution/qualite-de-l-eau/une-part-de-la-pollution-aux-pesticides-dans-l-eau-potable-est-invisibilisee-denonce-une-ong_8331336.html", "https://www.franceinfo.fr/politique/front-national/quatre-questions-sur-la-nouvelle-affaire-qui-eclabousse-le-rn-au-parlement-europeen-autour-de-soupcons-de-detournement-de-fonds-par-un-groupe-de-partis-d-extreme-droite_8087879.html", "https://www.franceinfo.fr/faits-divers/cambriolage-au-musee-du-louvre/enquete-un-an-apres-le-cambriolage-du-louvre-une-securite-toujours-defaillante_8243497.html", "https://www.franceinfo.fr/enquetes-franceinfo/ascenseurs-vieillissement-du-parc-reparations-et-surfacturation-les-dessous-d-un-marche-a-3-milliards-d-euros_8172737.html", "https://www.franceinfo.fr/societe/justice/un-milliard-d-euros-d-amendes-impayees-ce-qui-se-cache-derriere-le-chiffre-de-la-cour-des-comptes-enquete-aupres-des-agents-de-recouvrement_8160101.html", "https://www.franceinfo.fr/politique/rachida-dati/info-francetv-affaire-rachida-dati-gdf-suez-le-siege-du-geant-de-l-energie-a-ete-perquisitionne_7945349.html", "https://www.franceinfo.fr/politique/front-national/ce-que-l-on-sait-de-l-enquete-sur-les-frais-de-campagne-du-rn-en-2022-et-2024-apres-la-mise-en-examen-de-deux-ex-proches-de-marine-le-pen_8315916.html", "https://www.franceinfo.fr/faits-divers/jeux-casino/les-methodes-troubles-de-soft2bet-geant-des-jeux-en-ligne_8100656.html", "https://disclose.ngo/fr/article/derriere-les-parfums-de-loreal-le-travail-des-enfants-en-egypte", "https://disclose.ngo/fr/article/mobilisation-lyceenne-quinze-manifestant%c2%b7es-victimes-de-violences-sexuelles-commises-par-des-policiers", "https://disclose.ngo/fr/article/arcelormittal-derriere-lacier-made-in-france-les-terres-volees-du-liberia", "https://disclose.ngo/fr/article/reconnaissance-faciale-illegale-la-police-prise-en-flagrant-delit", "https://disclose.ngo/fr/article/le-gouvernement-detourne-les-aides-de-lademe-pour-financer-lun-des-plus-gros-pollueurs-de-france", "https://disclose.ngo/fr/article/thales-a-fourni-des-radars-de-surveillance-a-larmee-birmane-en-plein-massacre-des-rohingya-2", "https://disclose.ngo/fr/article/pfas-dans-les-boues-depandage-disclose-et-reporterre-devoilent-le-plan-du-gouvernement-pour-lutter-contre-la-contamination", "https://disclose.ngo/fr/article/arcelormittal-le-charbon-qui-arrive-a-dunkerque-provoque-des-ravages-au-mozambique", "https://disclose.ngo/fr/article/pfas-dans-lagriculture-ces-usines-qui-epandent-leurs-dechets-toxiques-dans-les-champs", "https://disclose.ngo/fr/investigations/decathlon-champion-de-lexploitation", "https://basta.media/Ces-pesticides-sont-dans-99-pourcent-urines-enfants-pyrethrinoides-affectent-systeme-nerveux-indifference-Etat", "https://basta.media/Nemesis-passerelle-entre-extremes-droites-neonazis-RN-Reconquete-AfD-Parlement-europeen-Alice-Cordier", "https://splann.org/enqu%C3%AAte/lycees-agricoles/financements-publics-conseil-regional-bretagne/", "https://splann.org/suite-revelations-2026/", "https://splann.org/impact-glomel-imerys/", "https://splann.org/erik-tegner-plainte/", "https://www.mediacites.fr/enquete/nantes/2026/12/24/a-nantes-les-surcouts-du-nouveau-chu-mettent-les-soignants-sous-haute-pression/", "https://www.mediacites.fr/enquete/lyon/2026/12/22/pfas-arkema-rejette-encore-des-polluants-dans-lair-et-dans-le-rhone/", "https://www.mediacites.fr/justice/lille/2026/12/16/le-maire-de-valenciennes-toujours-sous-la-menace-de-la-prison-avec-sursis-et-dune-peine-dineligibilite/", "https://www.leclubdesjuristes.com/en-bref/le-conseil-constitutionnel-valide-la-loi-instaurant-une-presomption-de-legitime-defense-pour-les-forces-de-lordre-dans-lexercice-de-leurs-fonctions-avec-deux-reserves-dinte-19165/", "https://www.leclubdesjuristes.com/en-bref/dsa-lue-condamne-tiktok-a-19-milliard-deuros-damende-19137/", "https://www.leclubdesjuristes.com/en-bref/budget-2027-examen-de-quatre-motions-de-censure-a-lassemblee-nationale-19023/", "https://www.leclubdesjuristes.com/en-bref/le-conseil-constitutionnel-valide-la-loi-instaurant-une-presomption-de-legitime-defense-pour-les-forces-de-lordre-dans-lexercice-de-leurs-fonctions-avec-deux-reserves-dinterpretation-19165/", "https://multinationales.org/fr/enquetes/fr/enquetes/faf40-enquetes-sur-l-extreme-droite-les-grandes-fortunes-et-les-milieux-d/", "https://multinationales.org/fr/enquetes/fr/enquetes/bernard-arnault-un-milliardaire-pas-tres-liberal/", "https://multinationales.org/fr/enquetes/fr/enquetes/cac40-le-veritable-bilan-annuel-2023/"]}


def tete(u, n=700):
    with urlopen(Request(u, headers={**UA, 'Range': 'bytes=0-3000'}), timeout=60) as r: return texte(r.read(3000))[:n]
def rs(i, mo='.'):
    d = j('https://www.data.gouv.fr/api/1/datasets/%s/' % i); return [d['title'], d['last_update'][:10], [[r['title'][:60], r['format'], (r.get('filesize') or 0) // 1000, r['url']] for r in d['resources'] if re.search(mo, r['title'], re.I)][:40]]


@essai
def donnees():
    return tenter({'carb': lambda: [str(rec('data.economie.gouv.fr', 'prix-des-carburants-en-france-flux-instantane-v2', 1))[:1500], str(rec('data.economie.gouv.fr', 'prix-carburants-quotidien', 1))[:1200]],
      'alim': lambda: j('https://dgal.opendatasoft.com/api/explore/v2.1/catalog/datasets/export_alimconfiance/records?limit=20&select=synthese_eval_sanit,count(*)%20as%20n&group_by=synthese_eval_sanit'), 'alimd': lambda: j('https://dgal.opendatasoft.com/api/explore/v2.1/catalog/datasets/export_alimconfiance/records?limit=2&select=min(date_inspection)%20as%20a,max(date_inspection)%20as%20b,count(*)%20as%20n'),
      'alimt': lambda: j('https://dgal.opendatasoft.com/api/explore/v2.1/catalog/datasets/export_alimconfiance/records?limit=40&select=ods_type_activite,count(*)%20as%20n&group_by=ods_type_activite'), 'route': lambda: rs('53698f4ca3a729239d2036df', 'caract|usagers'),
      'ehpad': lambda: [rs('5fc113baffccb502d3fe204e'), ], 'esatis': lambda: [[d['title'], d['last_update'][:10], d['id']] for q in ('e-satis recueil 2025', 'HAS satisfaction patients hospitalisés 2026', 'indicateurs de qualité et de sécurité des soins recueil 2024 MCO') for d in j('https://www.data.gouv.fr/api/1/datasets/?page_size=6&q=' + Q(q))['data']], 'fibre': lambda: [[d['title'], (d.get('organization') or {}).get('name'), d['last_update'][:10], d['id']] for q in ('arcep fibre', 'haut et très haut débit fixe déploiements', 'ma connexion internet') for d in j('https://www.data.gouv.fr/api/1/datasets/?page_size=5&q=' + Q(q))['data']],
      'air': lambda: [[d['title'], (d.get('organization') or {}).get('name'), d['last_update'][:10], d['id']] for q in ('exposition pollution atmosphérique communes ineris', 'qualité de l\'air concentration moyenne commune', 'ineris') for d in j('https://www.data.gouv.fr/api/1/datasets/?page_size=6&q=' + Q(q))['data']],
      'artif': lambda: [[d['title'], (d.get('organization') or {}).get('name'), d['last_update'][:10], d['id']] for q in ('consommation d\'espaces naturels agricoles forestiers', 'artificialisation cerema') for d in j('https://www.data.gouv.fr/api/1/datasets/?page_size=5&q=' + Q(q))['data']],
      'lovac': lambda: tete('https://static.data.gouv.fr/resources/logements-vacants-du-parc-prive-par-commune-departement-region-france/20260625-163627/lovac-opendata-communes26.csv'),
      'prison': lambda: [[d['title'], (d.get('organization') or {}).get('name'), d['last_update'][:10], d['id'], [r['title'][:60] for r in d['resources'][:5]] if isinstance(d['resources'], list) else ''] for q in ('établissements pénitentiaires densité carcérale', 'prison détenus', 'population carcérale') for d in j('https://www.data.gouv.fr/api/1/datasets/?page_size=5&q=' + Q(q))['data']],
      'prison2': lambda: [str(liens(u, 'incarc|détenu|écrou|prison|pénitent'))[:900] for u in ('https://www.justice.gouv.fr/documentation/etudes-et-statistiques', 'https://www.justice.gouv.fr/documentation/etudes-et-statistiques?theme=prison', 'https://www.justice.gouv.fr/recherche?search_api_fulltext=statistique+mensuelle+population+d%C3%A9tenue')],
      'secur': lambda: rs('621df2954fa5a3b5a023e23c'), 'afd': lambda: j('https://opendata.afd.fr/api/explore/v2.1/catalog/datasets/les-projets-de-l-afd/records?limit=2'),
      'hicp': lambda: [str(j('https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/%s?format=JSON&lang=FR&geo=FR&sinceTimePeriod=2026-10' % d))[:900] for d in ('prc_hicp_minr', 'prc_hicp_midx')],
      'onu': lambda: re.findall(r'href="([^"]+(?:csv|xlsx)[^"]*)"', texte(telecharger('https://digitallibrary.un.org/record/4060887/files/?ln=en', essais=1, delai=60)))[:12],
      'educ10': lambda: j('https://data.education.gouv.fr/api/explore/v2.1/catalog/datasets/fr-en-dix-plus-hautes-remunerations/records?limit=20&order_by=annee%20desc'), 'sup10': lambda: j('https://data.enseignementsup-recherche.gouv.fr/api/explore/v2.1/catalog/datasets/fr-en-dix-plus-hautes-remunerations/records?limit=20'),
      'hauts': lambda: [[d['title'], (d.get('organization') or {}).get('name'), d['last_update'][:10], d['id']] for q in ('10 plus hautes rémunérations ministère', 'dix plus hautes rémunérations ministère', 'plus hautes rémunérations') for d in j('https://www.data.gouv.fr/api/1/datasets/?page_size=20&q=' + Q(q))['data']]})


@essai
def senat():
    o = {}
    for u in ('https://www.senat.fr/rap/r24-808-1/r24-808-1.html', 'https://www.senat.fr/rap/r24-808-1/r24-808-1_mono.html', 'https://www.senat.fr/rap/r24-808-1/r24-808-1-syn.pdf'):
        try:
            b = telecharger(u, essais=1, delai=90)
            if b[:4] == b'%PDF': open('/tmp/syn.pdf', 'wb').write(b); t = re.sub(r'\s+', ' ', subprocess.run(['pdftotext', '/tmp/syn.pdf', '-'], capture_output=True, text=True).stdout)
            else: t = propre(html.unescape(re.sub(r'<[^>]+>', ' ', re.sub(r'(?s)<(script|style)\b.*?</\1>', ' ', texte(b)))))
            o[u] = [len(t), t[7000:21000] if 'syn' in u else [t[max(0, m.start() - 200):m.start() + 260] for m in re.finditer(r'millions? d.euros[^.]{0,60}(?:aides|subventions|CIR|crédit d.impôt)|211 milliards', t)][:60]]
        except Exception as e: o[u] = repr(e)[:150]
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
# envoi 102 1798267708
