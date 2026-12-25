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
def wiki(page, motif, n=5, large=900):
    """Paragraphes d'un article qui parlent de l'affaire, avec les adresses citées : sert seulement à trouver les sources à lire."""
    x = j('https://fr.wikipedia.org/w/api.php?action=parse&prop=wikitext&redirects=1&format=json&page=' + Q(page)); t = x['parse']['wikitext']['*']; out = []
    for p in t.split('\n'):
        if re.search(motif, p, re.I) and len(p) > 80:
            u = re.findall(r'(?:url|lire en ligne)\s*=\s*(https?://[^\s|}\]]+)', p) + re.findall(r'\[(https?://[^\s\]]+)', p); s = re.sub(r'<ref[^>]*/>|<ref.*?</ref>', '', p); s = re.sub(r'\{\{[^{}]*\}\}', '', s); out.append([propre(re.sub(r"\[\[(?:[^|\]]*\|)?([^\]]*)\]\]|'''?", r'\1', s))[:large], u[:6]])
    return out[:n]


W = {'lorho': ('Marie-France Lorho', 'condamn|appel|inéligib'), 'ybompard': ('Yann Bompard', 'condamn|appel|inéligib'), 'sanchez': ('Julien Sanchez', 'condamn|Cour européenne|haine'), 'bove': ('José Bové', 'condamn|prison'), 'nda': ('Nicolas Dupont-Aignan', 'condamn|enquête prélim|relax|perquisition|diffam'), 'bilongo': ('Carlos Martens Bilongo', 'enquête|blanchiment|class'), 'panot': ('Mathilde Panot', 'apologie|class'), 'penicaud': ('Muriel Pénicaud', 'Business France|témoin|favoritisme|relax'), 'firmin': ('Agnès Firmin-Le Bodo', 'cadeaux|Urgo|enquête|class'), 'elimas': ('Nathalie Élimas', 'harcèlement|class|enquête'), 'marcangeli': ('Laurent Marcangeli', 'enquête|class|mis en examen'), 'morin': ('Hervé Morin', 'enquête|class|mis en examen'), 'hortefeux': ('Brice Hortefeux', 'condamn|relax'), 'mouillot': ('Michel Mouillot', 'condamn'), 'pocrain': ('Stéphane Pocrain', 'condamn'), 'jmlp': ('Jean-Marie Le Pen', 'inéligib|détail|condamn'), 'odoul': ('Julien Odoul', 'condamn|relax|diffam|injure'), 'guiraud': ('David Guiraud', 'enquête|class|relax|condamn'), 'boyard': ('Louis Boyard', 'enquête|class|relax|condamn'), 'jadot': ('Yannick Jadot', 'condamn|relax'), 'rousseau': ('Sandrine Rousseau', 'diffam|condamn|relax'), 'taibi': ('Azzédine Taïbi', 'condamn|relax|enquête'), 'copeb': ('Jean-François Copé', 'mis en examen|témoin|non-lieu|relax'), 'collomb': ('Gérard Collomb', 'enquête|classé'), 'castaner': ('Christophe Castaner', 'enquête|plainte|classé'), 'muselier': ('Renaud Muselier', 'enquête|condamn|class'), 'coquerel': ('Éric Coquerel', 'class|enquête'), 'simonnet': ('Danielle Simonnet', 'enquête|class|condamn'), 'ruffin': ('François Ruffin', 'condamn|relax|enquête'), 'aliot': ('Louis Aliot', 'diffam|condamn|relax'), 'briois': ('Steeve Briois', 'condamn|relax|injure'), 'gollnisch': ('Bruno Gollnisch', 'condamn|cassation|relax'), 'sarnez': ('Emmanuel Pellerin', 'enquête|class|cocaïne'), 'vidal': ('Frédérique Vidal', 'plainte|class'), 'buzyn': ('Bernard Laporte', 'condamn|appel|relax'), 'laporte2': ('Affaire Altrad-Laporte', 'condamn|appel|relax'), 'corbeil': ('Jean-Pierre Bechter', 'condamn|relax'), 'dassault': ('Affaire de corruption à Corbeil-Essonnes', 'condamn|relax'), 'vigier': ('Jean-Pierre Giran', 'condamn|relax'), 'vassal': ('Martine Vassal', 'enquête|class|perquis'), 'gaudin': ('Jean-Claude Gaudin', 'condamn|plaid'), 'estrosib': ('Christophe Béchu', 'enquête|class'), 'geoffroy': ('Guy Geoffroy', 'condamn'), 'doucet': ('Grégory Doucet', 'mis en examen|enquête|Tour de table'), 'hurmic': ('Pierre Hurmic', 'enquête'), 'moudenc': ('Jean-Luc Moudenc', 'enquête|perquis|class'), 'delga': ('Carole Delga', 'enquête|class'), 'wauquiez': ('Laurent Wauquiez', 'enquête|dîner|favoritisme|class'), 'pecresse': ('Valérie Pécresse', 'enquête|class'), 'xbertrand': ('Xavier Bertrand', 'enquête|class')}
U = {'arif1': 'https://www.publicsenat.fr/actualites/politique/l-ex-ministre-kader-arif-condamne-a-un-an-de-prison-avec-sursis-par-la-cour-de', 'arif2': 'https://www.francetvinfo.fr/politique/affaire/l-ancien-ministre-kader-arif-condamne-a-un-an-de-prison-avec-sursis-par-la-cour-de-justice-de-la-republique_5440093.html', 'arif3': 'https://www.courdecassation.fr/la-cour/les-autres-juridictions/cour-de-justice-de-la-republique', 'camba1': 'https://www.leparisien.fr/faits-divers/prison-avec-sursis-pour-lex-patron-du-ps-jean-christophe-cambadelis-condamne-pour-avoir-utilise-ses-frais-de-mandat-a-des-fins-personnelles-27-05-2025-WISJK6AWYJFKTLAPQWXJVATRW4.php', 'camba2': 'https://www.lefigaro.fr/actualite-france/l-ex-chef-du-ps-jean-christophe-cambadelis-condamne-a-8-mois-de-prison-avec-sursis-pour-detournement-de-frais-de-mandat-20240904', 'mnef1': 'https://www.liberation.fr/societe/2006/06/03/mnef-cambadelis-condamne-a-la-prison-avec-sursis_43530/', 'mnef2': 'https://www.lexpress.fr/actualite/politique/un-verdict-symbolique_458643.html', 'hulot1': 'https://www.francetvinfo.fr/societe/harcelement-sexuel/affaire-nicolas-hulot-l-enquete-pour-viol-et-agression-sexuelle-sur-mineur-classee-sans-suite-en-raison-de-la-prescription_5356411.html', 'hulot2': 'https://www.francetvinfo.fr/politique/nicolas-hulot/la-justice-confirme-une-plainte-pour-viol-en-2008-a-l-encontre-de-nicolas-hulot-classee-pour-prescription_2601284.html', 'guerrab1': 'https://www.francetvinfo.fr/politique/la-republique-en-marche/agression-d-un-ancien-responsable-socialiste-l-ancien-depute-lrem-m-jid-el-guerrab-condamne-en-appel_6129867.html', 'guerrab2': 'https://www.lefigaro.fr/flash-actu/agression-d-un-ancien-responsable-ps-l-ex-depute-m-jid-el-guerrab-condamne-en-appel-20231018', 'guerrab3': 'https://www.20minutes.fr/justice/3284207-20220505-agression-ancien-cadre-ps-depute-jid-guerrab-condamne-an-prison-ferme', 'avia1': 'https://www.lcp.fr/actualites/harcelement-moral-l-ex-deputee-laetitia-avia-condamnee-a-six-mois-de-prison-avec-sursis-195436', 'avia2': 'https://www.ladepeche.fr/2022/07/26/laetitia-avia-accusee-de-harcelement-moral-lex-deputee-lrem-sera-jugee-en-mai-2023-10456627.php', 'huchon1': 'https://www.leparisien.fr/faits-divers/jean-paul-huchon-condamne-a-huit-mois-de-prison-avec-sursis-pour-prise-illegale-dinterets-26-06-2024-IOWFKSP7QNAXFFD3ZTC56WCV7E.php', 'huchon2': 'https://www.lemonde.fr/politique/article/2008/11/21/reconnu-coupable-de-prise-illegale-d-interets-jean-paul-huchon-reste-eligible_1121541_823448.html', 'bompard1': 'https://www.ledauphine.com/faits-divers-justice/2021/11/17/orange-ineligibilite-confirmee-jacques-bompard-devra-demissionner', 'bompard2': 'https://www.francebleu.fr/infos/politique/le-maire-d-orange-jacques-bompard-definitivement-condamne-a-5-ans-d-ineligibilite-1637163205', 'lorho1': 'https://www.lemonde.fr/societe/article/2026/01/26/le-maire-d-orange-yann-bompard-et-la-deputee-rn-marie-france-lorho-condamnes-a-cinq-ans-d-ineligibilite_6664128_3224.html', 'kuch1': 'https://www.liberation.fr/societe/2013/05/21/l-ex-depute-jean-pierre-kucheida-ecope-de-30-000-euros-d-amende_904442/', 'kuch2': 'https://www.lavoixdunord.fr/1105076/article/2021-11-26/corruption-passive-et-recel-d-abus-de-biens-sociaux-l-ancien-depute-maire-ps-de', 'dalon1': 'https://www.20minutes.fr/lille/1480787-20141114-ps-calais-gerard-dalongeville-condamne-jette-eponge', 'dalon2': 'https://www.lesechos.fr/economie-politique/politique/actu/0202955319994-detournement-de-fonds-publics-gerard-dalongeville-condamne-a-quatre-ans-de-prison-596203.php', 'dalon3': 'https://www.lexpress.fr/actualite/politique/gerard-dalongeville-condamne-a-quatre-ans-de-prison_1274317.html', 'angola1': 'https://www.lepoint.fr/societe/prison-ferme-pour-pierre-falcone-arcadi-gaydamak-et-charles-pasqua-sursis-pour-jean-christophe-mitterrand-27-10-2009-389400_23.php', 'angola2': 'https://www.lejdd.fr/Societe/Angolagate-Prison-pour-Pasqua-145484-3281768', 'angola3': 'https://www.liberation.fr/france/2009/10/27/angolagate-prison-ferme-pour-falcone-gaydamak-pasqua-et-marchiani_590313/', 'mellick1': 'https://www.lesechos.fr/07/03/1997/LesEchos/17351-165-ECH_lourde-condamnation-pour-jacques-mellick.htm', 'mellick2': 'https://www.liberation.fr/france/1995/04/15/jacques-mellick-a-ete-condamne-pour-subornation-de-temoin_130061/', 'carignon1': 'https://www.radiofrance.fr/franceinter/podcasts/affaires-sensibles/affaires-sensibles-du-mardi-14-septembre-2021-1381821', 'carignon2': 'https://www.liberation.fr/france-archive/1995/10/03/carignon-sous-le-feu-des-temoins-la-subornation-de-temoins-l-avait-conduit-en-detention-en-octobre-1_148059/', 'flosse1': 'https://www.liberation.fr/politiques/2014/09/06/grace-refusee-pour-flosse-qui-quitte-le-pouvoir_1094814/', 'azf1': 'https://www.20minutes.fr/justice/2160907-20171031-azf-ex-directeur-usine-toulouse-grande-paroisse-reconnus-coupables-total-mis-hors-cause', 'azf2': 'https://www.lexpress.fr/actualite/societe/justice/catastrophe-d-azf-l-ex-directeur-du-site-condamne-a-de-la-prison-avec-sursis_1956627.html', 'ikea1': 'https://www.francetvinfo.fr/economie/entreprises/ikea/espionnage-de-salaries-ikea-france-condamne-a-un-million-d-euros-d-amende-l-ancien-pdg-a-deux-ans-de-prison-avec-sursis_4663787.html', 'ikea2': 'https://www.lemonde.fr/societe/article/2021/06/15/espionnage-de-salaries-ikea-france-condamne-a-1-million-d-euros-d-amende_6084202_3224.html', 'breti1': 'https://www.lesechos.fr/industrie-services/tourisme-transport/catastrophe-de-bretigny-la-sncf-fixee-sur-son-sort-le-26-octobre-1414158', 'breti2': 'https://www.francetvinfo.fr/faits-divers/accident/catastrophe-ferroviaire-de-bretigny/catastrophe-ferroviaire-de-bretigny-la-sncf-reconnue-coupable-d-homicides-et-blessures-involontaires_5441050.html', 'helvet1': 'https://www.quechoisir.org/actualite-helvet-immo-bnp-paribas-personal-finance-condamnee-en-appel-n114538/', 'helvet2': 'https://www.clcv.org/helvet-immo', 'pip1': 'https://www.nicematin.com/justice/video-protheses-pip-la-condamnation-de-jean-claude-mas-confirmee-en-appel-46181', 'deliv1': 'https://www.francetvinfo.fr/economie/emploi/metiers/restauration-hotellerie-sports-loisirs/deliveroo-condamne-a-une-amende-de-375-000-euros-pour-travail-dissimule_5090107.html', 'mercier1': 'https://www.publicsenat.fr/actualites/politique/emplois-fictifs-l-ex-ministre-michel-mercier-condamne-a-trois-ans-de-prison-avec', 'baupin3': 'https://www.francetvinfo.fr/politique/affaire/affaire-denis-baupin/affaire-baupin-l-enquete-pour-harcelement-et-agressions-sexuelles-classee-sans-suite_2085211.html', 'mariani1': 'https://www.francetvinfo.fr/politique/front-national/thierry-mariani-et-yves-pozzo-di-borgo-les-enquetes-classees-sans-suite_6895970.html', 'rugy1': 'https://www.francetvinfo.fr/politique/francois-de-rugy/francois-de-rugy-deboute-en-appel-de-sa-plainte-en-diffamation-contre-mediapart_5777177.html', 'chalusb': 'https://la1ere.franceinfo.fr/guadeloupe/ary-chalus', 'squa': 'https://theedgemalaysia.com/node/747210'}


@essai
def pages():
    with ThreadPoolExecutor(5) as x: return dict(zip(W, x.map(lambda v: tenter({'a': lambda: wiki(*v, n=7, large=1000)}), W.values())))


@essai
def textes():
    with ThreadPoolExecutor(6) as x: return dict(zip(U, x.map(lambda u: tenter({'a': lambda: lu(u)}), U.values())))


def lancer(g):
    t = time.time()
    try: S[g.__name__] = g()
    except Exception as e:
        import traceback; S[g.__name__] = f'{type(e).__name__} {e}' + traceback.format_exc()[-900:]
    print(g.__name__, round(time.time() - t), 's', file=sys.stderr); S[g.__name__ + '_s'] = round(time.time() - t)


with ThreadPoolExecutor(7) as x: list(x.map(lancer, P))
open('sonde.json', 'w').write('{}'); print(json.dumps(S, ensure_ascii=False, indent=1, default=str))
#
