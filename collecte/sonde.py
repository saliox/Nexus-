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


W = {'elimas': ('Nathalie Élimas', 'condamn[ée].*(harc|appel)|harc.*condamn'), 'arif': ('Kader Arif', '2022|Cour de justice|favorit|sursis'), 'mercier': ('Michel Mercier (homme politique)', 'condamn|sursis'), 'vassal': ('Martine Vassal', '2026|garde à vue|examen'), 'gdoucet': ('Grégory Doucet', '2025|2026|renvoy|examen'), 'chalus': ('Ary Chalus', '2026|2025|condamn'), 'lubrizol': ("Incendie de l'usine Lubrizol", 'examen|condamn|procès'), 'orpea': ('Emeis (entreprise)', 'examen|procès|2025|2026'), 'depa': ('Affaire de la Dépakine', '2023|2024|2025|2026'), 'delivcondamn': ('Deliveroo', 'condamn|375|travail dissimul'), 'squarc': ('Affaire Squarcini', '2025|2026|appel'), 'barbarin': ('Christian Estrosi', 'mis en examen|octobre 2026|novembre 2026|décembre 2026'), 'moudenc': ('Jean-Luc Moudenc', '2026|enquête'), 'bilongo2': ('Louis Boyard', 'garde à vue|Tel|cannabis|condamn'), 'erika': ('Erika (pétrolier)', 'cassation|2012|condamn'), 'pech': ('Pechiney-Triangle', 'condamn'), 'irreg': ('Affaire Elf', 'condamn'), 'credly': ('Affaire du Crédit lyonnais', 'condamn'), 'morandini': ('Jean-Marc Morandini', 'définitive|cassation|condamn'), 'hanouna': ('Cyril Hanouna', 'condamn'), 'depardieu': ('Gérard Depardieu', 'condamn|appel'), 'lpf': ('Gaston Flosse', 'définitiv|cassation|2014'), 'ozoux': ('Philippe Pemezec', 'condamn'), 'tapie2': ('Affaire VA-OM', 'condamn')}
U = {'lorho1': 'https://www.ledauphine.com/faits-divers-justice/2026/02/04/detournements-de-fonds-publics-yann-bompard-et-marie-france-lorho-font-appel', 'lorho2': 'https://france3-regions.franceinfo.fr/provence-alpes-cote-d-azur/vaucluse/avignon/yann-bompard-perd-a-nouveau-son-siege-de-maire-son-pere-jacques-brigue-un-sixieme-mandat-3315426.html', 'lorho3': 'https://www.francebleu.fr/infos/faits-divers-justice/le-maire-d-orange-condamne-a-cinq-ans-d-ineligibilite-pour-detournement-de-fonds-publics-1357827', 'lorho4': 'https://www.humanite.fr/politique/rassemblement-national/le-maire-dextreme-droite-dorange-yann-bompard-condamne-a-cinq-ans-dineligibilite', 'lorho5': 'https://www.echodumardi.com/politiqueetterritoire/affaire-bompard-une-demission-doffice-suspendue-par-le-droit/', 'sanchez1': 'https://france3-regions.francetvinfo.fr/occitanie/gard/commentaires-haineux-sur-facebook-julien-sanchez-maire-de-beaucaire-deboute-par-la-cour-europeenne-2233480.html', 'sanchez2': 'https://www.liberation.fr/politique/appel-a-la-haine-des-musulmans-lelu-rn-julien-sanchez-de-nouveau-condamne-par-la-cedh-20230515_7ENRMB5NGRDZVCVNYDK7UCKCQE/', 'sanchez3': 'https://hudoc.echr.coe.int/app/conversion/docx/html/body?library=ECHR&id=001-224928', 'briois1': 'https://france3-regions.franceinfo.fr/hauts-de-france/pas-calais/rassemblement-national-steeve-briois-relaxe-pour-sa-preface-du-guide-de-l-elu-fn-de-2014-3026303.html', 'briois2': 'https://www.20minutes.fr/politique/2166559-20171109-front-national-steeve-briois-relaxe-apres-tweet-faisant-lien-entre-migrants-agressions-sexuelles', 'bilongo1': 'https://www.huffingtonpost.fr/politique/article/carlos-martens-bilongo-accuse-de-fraude-fiscale-voit-l-enquete-qui-le-visait-etre-classee-sans-suite_247581.html', 'bilongo2': 'https://www.20minutes.fr/politique/4180632-20251021-depute-lfi-carlos-martens-bilongo-victime-cabale-faux-signalement-tracfin', 'bilongo3': 'https://www.rtl.fr/actu/politique/info-rtl-carlos-martens-bilongo-l-enquete-pour-fraude-fiscale-visant-le-depute-lfi-classee-sans-suite-7900484055', 'bilongo4': 'https://www.francetvinfo.fr/politique/le-depute-lfi-carlos-martens-bilongo-vise-par-une-enquete-notamment-pour-blanchiment-de-fraude-fiscale_5819813.html', 'panot1': 'https://www.lefigaro.fr/politique/lfi-mathilde-panot-convoquee-par-la-police-pour-apologie-du-terrorisme-20240423', 'panot2': 'https://www.lemonde.fr/politique/article/2025/01/30/mathilde-panot-annonce-le-classement-sans-suite-de-la-procedure-la-visant-pour-apologie-du-terrorisme_6523960_823448.html', 'coquerel1': 'https://www.francetvinfo.fr/politique/la-france-insoumise/l-enquete-visant-le-depute-lfi-eric-coquerel-pour-harcelement-et-agression-sexuels-classee-sans-suite-annonce-le-parquet-de-paris_5669843.html', 'coquerel2': 'https://www.francetvinfo.fr/faits-divers/justice-proces/la-militante-sophie-tisser-porte-plainte-avec-constitution-de-partie-civile-pour-agression-et-harcelement-sexuels-contre-eric-coquerel_6623364.html', 'firmin1': 'https://www.huffingtonpost.fr/justice/article/l-ex-ministre-agnes-firmin-le-bodo-condamnee-pour-ses-liens-avec-les-laboratoires-pharmaceutiques_241014.html', 'firmin2': 'https://www.francetvinfo.fr/politique/accusations-visant-agnes-firmin-le-bodo-dans-le-cadre-de-ma-fonction-de-pharmacienne-une-enquete-est-en-cours-confirme-la-ministre_6259953.html', 'pocrain1': 'https://www.20minutes.fr/politique/208685-Politique-Stephane-Pocrain-condamne-pour-avoir-frappe-sa-femme.php', 'pocrain2': 'https://www.lefigaro.fr/actualites/2008/01/25/01001-20080125ARTFIG00476-stephane-pocrain-condamne-pour-violences-conjugales.php', 'cope1': 'https://www.lefigaro.fr/actualite-france/2015/09/09/01016-20150909ARTFIG00125-la-justice-prononce-un-non-lieu-dans-l-affaire-des-frais-de-campagne-de-sarkozy.php', 'cope2': 'https://www.europe1.fr/faits-divers/non-lieu-dans-laffaire-des-penalites-de-sarkozy-payees-par-lump-2512255', 'cope3': 'https://www.lefigaro.fr/politique/le-scan/coulisses/2016/02/08/25006-20160208ARTFIG00349-affaire-bygmalion-cope-echappe-a-la-mise-en-examen-et-exulte.php', 'gaudin1': 'https://www.lefigaro.fr/flash-actu/marseille-gaudin-condamne-a-6-mois-de-prison-avec-sursis-dans-l-affaire-des-heures-supplementaires-indues-des-agents-municipaux-20220322', 'gaudin2': 'https://marsactu.fr/proces-des-heures-sup-bidons-jean-claude-gaudin-condamne-en-visio-a-6-mois-avec-sursis/', 'vassal1': 'https://www.20minutes.fr/faits_divers/4254868-20261016-marseille-martine-vassal-directeur-cabinet-entendu-garde-vue-detournement-fonds-publics', 'vassal2': 'https://www.20minutes.fr/politique/4169185-20250823-marseille-accusee-detournement-fonds-publics-martine-vassal-denonce-infractions-imaginaires', 'bechter1': 'https://www.francebleu.fr/infos/faits-divers-justice/achat-de-votes-a-corbeil-essonnes-l-ex-maire-jean-pierre-bechter-condamne-a-deux-ans-de-prison-avec-1652800960', 'bechter2': 'https://france3-regions.francetvinfo.fr/paris-ile-de-france/essonne/jean-pierre-bechter-ancien-maire-corbeil-essonnes-condamne-2-ans-prison-ferme-1906770.html', 'bechter3': 'https://www.vosgesmatin.fr/faits-divers-justice/2020/12/17/achat-de-votes-a-corbeil-essonnes-2-ans-de-prison-pour-bechter-ancien-maire-et-bras-droit-de-dassault', 'horte1': 'https://www.lefigaro.fr/flash-actu/2012/11/27/97001-20121127FILWWW00580-racisme-hortefeux-definitivement-relaxe.php', 'morin1': 'https://actu.fr/normandie/epaignes_27218/foyer-du-grand-lieu-dans-leure-une-enquete-pour-prise-illegale-dinterets-seme-le-doute-sur-herve-morin_56935587.html', 'moudenc1': 'https://www.sudouest.fr/justice/l-enquete-pour-detournement-de-fonds-publics-visant-le-maire-de-toulouse-depaysee-au-parquet-d-agen-25618216.php', 'moudenc2': 'https://www.franceinfo.fr/societe/justice/la-plainte-d-anticor-pour-detournement-de-fonds-publics-contre-le-maire-de-toulouse-jean-luc-moudenc-sera-examinee-par-le-parquet-d-auch_7525606.html', 'guerrab3': 'https://www.20minutes.fr/justice/3284207-20220505-agression-ancien-cadre-ps-depute-jid-guerrab-condamne-an-prison-ferme', 'guerrab4': 'https://www.lemonde.fr/politique/article/2023/10/18/agression-d-un-ancien-responsable-ps-peine-confirmee-en-appel-pour-m-jid-el-guerrab_6195146_823448.html', 'dalon1': 'https://www.20minutes.fr/lille/1480787-20141114-ps-calais-gerard-dalongeville-condamne-jette-eponge', 'azf1': 'https://www.20minutes.fr/justice/2160907-20171031-azf-ex-directeur-usine-toulouse-grande-paroisse-reconnus-coupables-total-mis-hors-cause', 'ikea1': 'https://www.francetvinfo.fr/economie/entreprises/ikea/', 'elimas1': 'https://www.parismatch.com/Actu/Politique/L-ex-secretaire-d-Etat-Nathalie-Elimas-signalee-a-la-justice-pour-harcelement-porte-plainte-1793608', 'carignon': 'https://www.radiofrance.fr/franceinter/podcasts/affaires-sensibles/affaires-sensibles-du-mardi-14-septembre-2021-1381821', 'collomb1': 'https://www.lefigaro.fr/actualite-france/gerard-collomb-pris-dans-le-maelstrom-judiciaire-20190605', 'bove1': 'https://www.ladepeche.fr/article/2009/08/12/652989-mc-do-de-millau-dix-ans-apres.html', 'gollnisch1': 'https://www.ina.fr/ina-eclaire-actu/video/2669795001006/gollnisch-et-ses-propos-negationnistes', 'bareges2': 'https://www.ladepeche.fr/2021/12/14/brigitte-bareges-relaxee-par-la-cour-dappel-de-toulouse-9990526.php', 'lesechosmellick': 'https://www.lesechos.fr/1997/03/lourde-condamnation-pour-jacques-mellick-1039327'}


def art(h):
    """Texte d'un article, à partir de son titre principal."""
    try:
        b = telecharger(h, essais=1, delai=60)
        if b[:2] == b'\x1f\x8b': b = gzip.decompress(b)
        t = re.sub(r'(?s)<(script|style|nav|footer|aside|svg)\b.*?</\1>', ' ', texte(b)); i = t.find('<h1'); t = t[max(i, 0):]
        return ' | '.join(x for x in (propre(html.unescape(re.sub('<[^>]+>', ' ', x))) for x in re.findall(r'(?s)<(?:p|h1|h2|li|time)\b[^>]*>(.*?)</(?:p|h1|h2|li|time)>', t)) if len(x) > 9)[:4600]
    except Exception as e: return repr(e)[:120]


@essai
def pages():
    with ThreadPoolExecutor(5) as x: return dict(zip(W, x.map(lambda v: tenter({'a': lambda: wiki(*v, n=6, large=900)}), W.values())))


@essai
def textes():
    with ThreadPoolExecutor(6) as x: return dict(zip(U, x.map(art, U.values())))


def lancer(g):
    t = time.time()
    try: S[g.__name__] = g()
    except Exception as e:
        import traceback; S[g.__name__] = f'{type(e).__name__} {e}' + traceback.format_exc()[-900:]
    print(g.__name__, round(time.time() - t), 's', file=sys.stderr); S[g.__name__ + '_s'] = round(time.time() - t)


with ThreadPoolExecutor(7) as x: list(x.map(lancer, P))
open('sonde.json', 'w').write('{}'); print(json.dumps(S, ensure_ascii=False, indent=1, default=str))
#
