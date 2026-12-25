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


U = {'chenu': 'https://www.franceinfo.fr/politique/front-national/deux-enquetes-ouvertes-concernant-le-depute-rn-sebastien-chenu-notamment-pour-detournement-de-fonds-publics_8313609.html', 'rancourt': 'https://www.franceinfo.fr/politique/front-national/dans-l-affaire-des-fuites-au-profit-du-rn-le-bureau-et-le-domicile-d-ambroise-de-rancourt-coordinateur-du-programme-presidentiel-du-parti-ont-ete-perquisitionnes_8304285.html', 'procureur': 'https://www.franceinfo.fr/politique/front-national/liens-avec-rn-enquete-ouverte-sur-un-magistrat_8300337.html', 'prefet_fin': 'https://www.franceinfo.fr/politique/front-national/enquete-sur-des-soupcons-de-fuites-vers-le-rn-hugues-moutouh-a-ete-officiellement-demis-de-ses-fonctions-remplace-par-le-prefet-pierre-ory_8299428.html', 'prefet_quoi': 'https://www.franceinfo.fr/politique/front-national/perquisition-enquete-ouverte-prefet-mis-en-cause-ce-que-l-on-sait-des-soupcons-de-fuites-d-informations-dont-aurait-beneficie-le-rassemblement-national_8291804.html', 'siege': 'https://www.franceinfo.fr/politique/front-national/le-siege-du-rn-perquisitionne-dans-le-cadre-d-une-information-judiciaire-notamment-pour-violation-du-secret-de-l-enquete_8290280.html', 'moutouh_dem': 'https://www.franceinfo.fr/politique/front-national/le-prefet-hugues-moutouh-soupconne-d-avoir-transmis-au-rn-des-informations-confidentielles-sur-des-enquetes-visant-le-parti-demande-a-etre-releve-de-ses-fonctions_8294069.html', 'beaurain': 'https://www.franceinfo.fr/politique/front-national/info-radio-france-le-depute-rn-jose-beaurain-vise-par-une-enquete-pour-detournement-de-fonds-publics_8254816.html', 'id': 'https://www.franceinfo.fr/politique/front-national/quatre-questions-sur-la-nouvelle-affaire-qui-eclabousse-le-rn-au-parlement-europeen-autour-de-soupcons-de-detournement-de-fonds-par-un-groupe-de-partis-d-extreme-droite_8087879.html', 'penicaud': 'https://www.franceinfo.fr/politique/affaire/deplacement-de-macron-a-las-vegas/affaire-business-france-mise-en-examen-l-ex-ministre-du-travail-muriel-penicaud-dit-n-avoir-rien-a-se-reprocher_6262305.html', 'avia': 'https://www.franceinfo.fr/politique/l-ex-deputee-lrem-laetitia-avia-voit-sa-condamnation-pour-harcelement-moral-confirmee-en-appel_7355475.html', 'benbassa': 'https://www.franceinfo.fr/societe/affaire/info-france-2-l-ex-senatrice-ecologiste-esther-benbassa-condamnee-pour-harcelement-moral-sur-une-ancienne-collaboratrice_7264035.html', 'brun': 'https://www.franceinfo.fr/elections/presidentielle/les-avocats-de-philippe-brun-annoncent-leur-intention-de-porter-plainte-pour-denonciation-calomnieuse_8200673.html', 'lemaire': 'https://www.franceinfo.fr/politique/bruno-le-maire/l-ex-ministre-de-l-economie-bruno-le-maire-vise-par-une-plainte-pour-faux-et-usage-de-faux-concernant-l-ampleur-du-deficit-public_8312418.html', 'barcares': 'https://www.franceinfo.fr/politique/affaire/le-maire-du-barcares-alain-ferrand-a-nouveau-autorise-a-se-rendre-sur-la-commune-des-pyrenees-orientales_7220346.html', 'foulon': 'https://www.franceinfo.fr/elections/le-maire-lr-d-arcachon-yves-foulon-insulte-et-menace-son-rival-de-gauche-une-enquete-est-ouverte_7875518.html', 'delogu': 'https://www.franceinfo.fr/politique/la-france-insoumise/le-depute-insoumis-sebastien-delogu-place-en-garde-a-vue-dans-l-enquete-sur-son-altercation-avec-des-policiers-a-marseille_8165207.html', 'bagayoko': 'https://www.franceinfo.fr/societe/education/blocages-de-lycees-le-prefet-de-police-saisit-la-justice-contre-bally-bagayoko-pour-provocation-a-commettre-un-delit_8216851.html', 'colonna_etat': 'https://www.franceinfo.fr/politique/affaire/agression-d-yvan-colonna-en-prison/mort-d-yvan-colonna-l-etat-condamne-par-la-justice-a-verser-75-000-euros-a-sa-femme-et-ses-enfants_7081860.html', 'colonna_proces': 'https://www.franceinfo.fr/politique/affaire/agression-d-yvan-colonna-en-prison/mort-d-yvan-colonna-les-juges-d-instruction-ordonnent-un-proces-pour-assassinat-en-relation-avec-une-entreprise-terroriste_7965989.html', 'colonna_class': 'https://www.franceinfo.fr/politique/affaire/agression-d-yvan-colonna-en-prison/mort-d-yvan-colonna-classement-sans-suite-d-une-enquete-visant-l-administration-penitentiaire_7551025.html', 'rnproc': 'https://www.franceinfo.fr/politique/l-elu-rn-qui-a-recu-un-procureur-au-siege-du-parti-evoque-une-discussion-entre-professionnels-qui-se-connaissent-depuis-pres-de-trente-ans_8292344.html', 'bardella_reac': 'https://www.franceinfo.fr/politique/front-national/jordan-bardella-affirme-qu-a-sa-connaissance-personne-au-rn-n-a-beneficie-de-fuites-et-juge-etrange-le-timing-de-la-perquisition-du-siege-de-son-parti_8296713.html', 'bardella_plainte': 'https://www.franceinfo.fr/politique/jordan-bardella/le-president-du-rassemblement-national-jordan-bardella-porte-plainte-pour-faux-et-usage-de-faux-apres-les-accusations-d-antisemitisme-portees-par-mediapart_8279252.html', 'nitrates': 'https://www.franceinfo.fr/environnement/pollution/qualite-de-l-eau/la-france-condamnee-par-la-cour-de-justice-europeenne-pour-des-concentrations-trop-elevees-de-nitrates-dans-l-eau-potable_8333793.html', 'campagnes': 'https://www.franceinfo.fr/politique/front-national/ce-que-l-on-sait-de-l-enquete-sur-les-frais-de-campagne-du-rn-en-2022-et-2024-apres-la-mise-en-examen-de-deux-ex-proches-de-marine-le-pen_8315916.html', 'policiers': 'https://www.franceinfo.fr/faits-divers/justice-proces/sept-policiers-municipaux-de-villeneuve-saint-georges-juges-pour-violences-aggravees_8322999.html'}


def art(h):
    try:
        b = telecharger(h, essais=1, delai=60)
        if b[:4] == b'%PDF' or b'%PDF' in b[:20]: return lu(h)
        if b[:2] == b'\x1f\x8b': b = gzip.decompress(b)
        t = re.sub(r'(?s)<(script|style|nav|footer|aside|svg)\b.*?</\1>', ' ', texte(b)); i = t.find('<h1'); t = t[max(i, 0):]; x = ' | '.join(x for x in (propre(html.unescape(re.sub('<[^>]+>', ' ', x))) for x in re.findall(r'(?s)<(?:p|h1|h2|li|time)\b[^>]*>(.*?)</(?:p|h1|h2|li|time)>', t)) if len(x) > 9)
        d = re.search(r'"datePublished"\s*:\s*"([^"]+)', texte(b)); return (d.group(1) if d else '?') + ' ' + (x[:4600] if 'conseil-etat' not in h else x[-7000:])
    except Exception as e: return repr(e)[:120]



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
