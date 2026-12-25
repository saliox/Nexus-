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
import html, subprocess

U = {'jois': 'https://gomet.net/maryse-joissains-condamnee-cassation/', 'jois2': 'https://www.liberation.fr/politique/aix-en-provence-de-maire-en-fille-20210924_3D5TQFZO55ABLOTHXGHCGRP2FY/', 'jois3': 'https://www.francebleu.fr/infos/faits-divers-justice/maryse-joissains-demissionne-de-ses-fonctions-a-la-ville-d-aix-en-provence-et-a-la-metropole-1637159986', 'flo1': 'https://la1ere.francetvinfo.fr/polynesie/affaire-de-la-citerne-5-ans-d-ineligibilite-pour-gaston-flosse-901778.html', 'flo2': 'https://la1ere.francetvinfo.fr/polynesie/tahiti/affaire-haddad-flosse-close-apres-11-ans-procedure-773091.html', 'flo3': 'https://ladepeche.pf/2023/01/06/affaire-haddad-flosse-cest-reparti-pour-un-tour/', 'flo4': 'https://www.liberation.fr/politiques/2014/09/06/grace-refusee-pour-flosse-qui-quitte-le-pouvoir_1094814', 'flo5': 'https://www.lepoint.fr/justice/gaston-flosse-condamne-a-5-ans-d-ineligibilite-11-12-2020-2405239_2386.php', 'va1': 'https://www.liberation.fr/societe/police-justice/valeurs-actuelles-condamne-pour-injure-raciste-pour-son-dessin-de-daniele-obono-en-esclave-20210929_QDJFVWF5S5E4REOSKKBXWMW4ZA', 'va2': 'https://www.mediapart.fr/journal/france/290921/valeurs-actuelles-condamne-pour-injure-raciste-contre-daniele-obono', 'tuv1': 'https://france3-regions.francetvinfo.fr/provence-alpes-cote-d-azur/scandale-des-protheses-pip-la-cour-d-appel-d-aix-en-provence-confirme-la-responsabilite-de-la-societe-tuv-1952095.html', 'tuv2': 'https://www.franceinter.fr/societe/scandale-des-protheses-pip-11-ans-apres-la-cour-d-appel-de-paris-condamne-l-organisme-certificateur-tuv', 'helv': 'https://www.quechoisir.org/actualite-prets-toxiques-en-francs-suisses-helvet-immo-condamnation-record-pour-bnp-paribas-n76327/', 'erika': 'https://www.justice.gouv.fr/actualites/actualite/proces-erika', 'tib': 'https://www.liberation.fr/politiques/2013/03/14/jean-tiberi-a-depose-son-pourvoi-en-cassation_888540', 'eck': 'https://www.francebleu.fr/infos/faits-divers-justice/deraillement-d-un-tgv-a-eckwersheim-en-alsace-le-proces-aura-lieu-au-printemps-2024-4014781', 'jmlp': 'https://www.francetvinfo.fr/politique/jean-marie-le-pen/mort-de-jean-marie-le-pen-on-a-liste-ses-nombreuses-condamnations-par-la-justice_2811103.html', 'perp1': 'https://www.liberation.fr/politique/a-perpignan-louis-aliot-force-par-la-justice-de-debaptiser-son-esplanade-rendant-hommage-a-une-figure-de-loas-20250204_7QJZS6PCHFGUJGD7PZSKVPCFTM/', 'eck2': 'https://www.francetvinfo.fr/faits-divers/accident/deraillement-d-un-tgv-en-alsace/accident-du-tgv-est-en-2015-l-avocat-d-une-quarantaine-de-parties-civiles-satisfait-du-jugement_6830138.html', 'eck3': 'https://www.ici.fr/grand-est/alsace-cea/strasbourg/dix-ans-apres-l-accident-de-tgv-a-eckwersheim-les-lecons-tirees-par-la-sncf-1121600', 'va3': 'https://www.liberation.fr/societe/police-justice/valeurs-actuelles-condamne-pour-injure-raciste-pour-son-dessin-de-daniele-obono-en-esclave-20210929_QDJFVWF5S5E4REOSKKBXWMW4ZA/', 'jois4': 'https://www.huffingtonpost.fr/2018/07/18/maryse-joissains-masini-la-maire-daix-en-provence-condamnee-en-premiere-instance_a_23484345/', 'tibj': 'https://www.lemonde.fr/politique/article/2013/03/12/faux-electeurs-16-ans-d-affaire-pour-le-couple-tiberi_1846735_823448.html', 'sncf': 'https://www.lemonde.fr/police-justice/article/2018/01/31/la-sncf-condamnee-en-appel-pour-discrimination-envers-des-cheminots-marocains_5249818_1653578.html', 'lyon': 'https://france3-regions.francetvinfo.fr/auvergne-rhone-alpes/rhone/lyon/michel-merciere-ex-president-du-departement-rhone-condamne-a-18-mois-de-prison-avec-sursis-et-20-000-euros-d-amende-2918982.html'}
L = {'t_bret': 'https://www.franceinfo.fr/faits-divers/accident/accident-de-train-a-bretigny-sur-orge/', 't_eck': 'https://www.franceinfo.fr/faits-divers/accident/deraillement-d-un-tgv-en-alsace/', 't_pip': 'https://www.franceinfo.fr/sante/affaires/affaire-des-protheses-mammaires-pip/', 't_azf': 'https://www.franceinfo.fr/faits-divers/justice-proces/proces-azf/', 't_helv': 'https://www.quechoisir.org/recherche-t1/?q=helvet+immo', 't_lub': 'https://www.franceinfo.fr/faits-divers/incendie/incendie-d-un-site-seveso-a-rouen/', 't_flo': 'https://www.franceinfo.fr/politique/gaston-flosse/', 't_mercier': 'https://www.publicsenat.fr/actualites/politique/emplois-fictifs-michel-mercier-condamne', 't_med': 'https://www.franceinfo.fr/economie/medias/', 't_sp': 'https://www.franceinfo.fr/faits-divers/justice-proces/3.html', 't_corr': 'https://www.franceinfo.fr/politique/affaire/3.html', 't_ps': 'https://www.franceinfo.fr/politique/ps/2.html', 't_lfi': 'https://www.franceinfo.fr/politique/la-france-insoumise/2.html', 't_lr': 'https://www.franceinfo.fr/politique/les-republicains/2.html', 't_ens': 'https://www.franceinfo.fr/politique/la-republique-en-marche/', 'jac': 'https://www.franceinfo.fr/politique/front-national/'}


def art(h):
    try:
        b = telecharger(h, essais=1, delai=60)
        if b[:4] == b'%PDF' or b'%PDF' in b[:20]: return lu(h)
        if b[:2] == b'\x1f\x8b': b = gzip.decompress(b)
        t = re.sub(r'(?s)<(script|style|nav|footer|aside|svg)\b.*?</\1>', ' ', texte(b)); i = t.find('<h1'); t = t[max(i, 0):]; x = ' | '.join(x for x in (propre(html.unescape(re.sub('<[^>]+>', ' ', x))) for x in re.findall(r'(?s)<(?:p|h1|h2|li|time)\b[^>]*>(.*?)</(?:p|h1|h2|li|time)>', t)) if len(x) > 9)
        d = re.search(r'"datePublished"\s*:\s*"([^"]+)', texte(b)); return (d.group(1) if d else '?') + ' ' + (x[:4600] if 'conseil-etat' not in h else x[-7000:])
    except Exception as e: return repr(e)[:120]




def liens(h):
    try:
        b = telecharger(h, essais=1, delai=60); b = gzip.decompress(b) if b[:2] == b'\x1f\x8b' else b
        G = {}
        for u, t in re.findall(r'(?s)<a [^>]*href="([^"#?]+(?:_\d+\.html|/[^"]*-n\d+/?))"[^>]*>(.*?)</a>', texte(b)):
            x = propre(html.unescape(re.sub('<[^>]+>', ' ', t)))
            if len(x) > 25: G.setdefault(u, x[:190])
        return list(G.items())[:60] or texte(b)[:300]
    except Exception as e: return repr(e)[:120]


@essai
def textes():
    with ThreadPoolExecutor(6) as x: return dict(zip(U, x.map(art, U.values())))


@essai
def listes():
    with ThreadPoolExecutor(6) as x: return dict(zip(L, x.map(liens, L.values())))


def lancer(g):
    t = time.time()
    try: S[g.__name__] = g()
    except Exception as e:
        import traceback; S[g.__name__] = f'{type(e).__name__} {e}' + traceback.format_exc()[-900:]
    print(g.__name__, round(time.time() - t), 's', file=sys.stderr); S[g.__name__ + '_s'] = round(time.time() - t)


with ThreadPoolExecutor(7) as x: list(x.map(lancer, P))
open('sonde.json', 'w').write('{}'); print(json.dumps(S, ensure_ascii=False, indent=1, default=str))
#
