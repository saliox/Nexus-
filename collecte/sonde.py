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

def wiki(page, motif, n=5, large=900):
    """Paragraphes d'un article qui parlent de l'affaire, avec les adresses citées : sert seulement à trouver les sources à lire."""
    x = j('https://fr.wikipedia.org/w/api.php?action=parse&prop=wikitext&redirects=1&format=json&page=' + Q(page)); t = x['parse']['wikitext']['*']; out = []
    for p in t.split('\n'):
        if re.search(motif, p, re.I) and len(p) > 80:
            u = re.findall(r'(?:url|lire en ligne)\s*=\s*(https?://[^\s|}\]]+)', p) + re.findall(r'\[(https?://[^\s\]]+)', p); s = re.sub(r'<ref[^>]*/>|<ref.*?</ref>', '', p); s = re.sub(r'\{\{[^{}]*\}\}', '', s); out.append([propre(re.sub(r"\[\[(?:[^|\]]*\|)?([^\]]*)\]\]|'''?", r'\1', s))[:large], u[:6]])
    return out[:n]


U = {'grenon1': 'https://france3-regions.franceinfo.fr/bourgogne-franche-comte/yonne/juge-pour-avoir-tenu-des-propos-racistes-le-depute-ex-rn-de-l-yonne-daniel-grenon-partiellement-relaxe-3335999.html', 'grenon2': 'https://www.ici.fr/infos/faits-divers-justice/le-depute-de-l-yonne-daniel-grenon-condamne-en-appel-pour-propos-racistes-relaxe-pour-l-incitation-a-la-haine-2202274', 'jacob': 'https://www.franceinfo.fr/politique/front-national/le-porte-parole-du-rassemblement-national-laurent-jacobelli-condamne-a-300-euros-d-amende-avec-sursis-pour-outrage-et-diffamation_7468933.html', 'arif1': 'https://www.leparisien.fr/politique/favoritisme-lancien-ministre-de-francois-hollande-kader-arif-condamne-a-un-an-de-prison-avec-sursis-26-10-2022-BUCUT4FEFZEZVN3MS6JMXS2VLA.php', 'arif2': 'https://www.ouest-france.fr/societe/justice/l-ancien-ministre-kader-arif-condamne-par-la-cjr-a-un-an-de-prison-avec-sursis-pour-favoritisme-3c24469c-5546-11ed-839c-e6751279409d', 'merc1': 'https://www.leparisien.fr/faits-divers/emplois-fictifs-michel-mercier-ancien-ministre-de-la-justice-condamne-a-trois-ans-de-prison-avec-sursis-26-01-2023-ZCF2N3AHGBFOBBJA6W7EYAN23Y.php', 'merc2': 'https://www.leprogres.fr/faits-divers-justice/2023/02/06/emplois-familiaux-fictifs-suite-a-sa-condamnation-michel-mercier-ne-fait-pas-appel', 'merc3': 'https://www.ouest-france.fr/politique/francois-bayrou/affaire-des-assistants-deurodeputes-du-modem-francois-bayrou-a-nouveau-relaxe-en-appel-22960da6-f9fb-11f1-8d3c-6c4c1e8f88a2', 'huchon': 'https://www.ouest-france.fr/societe/justice/prise-illegale-dinterets-jean-paul-huchon-condamne-a-8-mois-de-prison-avec-sursis-386c5a5a-339b-11ef-bc20-1002f59f2c2c', 'nkm1': 'https://www.ouest-france.fr/politique/accusations-contre-melenchon-juppe-cope-et-nkm-et-condamnes-3248504', 'nkm2': 'https://www.ouest-france.fr/societe/justice/nkm-et-alain-juppe-condamnes-pour-avoir-diffame-jean-luc-melenchon-3849501', 'tib': 'https://www.lemonde.fr/politique/article/2013/03/12/faux-electeurs-16-ans-d-affaire-pour-le-couple-tiberi_1846735_823448.html', 'floss': 'http://www.liberation.fr/politiques/2014/09/06/grace-refusee-pour-flosse-qui-quitte-le-pouvoir_1094814', 'gol': 'https://www.lemonde.fr/politique/article/2009/06/24/la-cour-de-cassation-annule-la-condamnation-de-bruno-gollnisch_1210645_823448.html', 'wild1': 'https://www.lefigaro.fr/arts-expositions/un-troisieme-proces-pour-l-affaire-wildenstein-20230916', 'wild2': 'https://www.leparisien.fr/faits-divers/relaxe-des-wildenstein-le-parquet-national-financier-fait-appel-13-01-2017-6564264.php', 'erika': 'http://www.leparisien.fr/environnement/naufrage-de-l-erika-total-fait-appel-de-sa-condamnation-06-04-2010-876240.php', 'azf1': 'https://www.lexpress.fr/actualite/societe/justice/proxes-azf-grande-paroisse-condamnee-total-mis-hors-de-cause_1165279.html', 'azf2': 'https://www.lexpress.fr/actualite/societe/justice/catastrophe-d-azf-l-ex-directeur-du-site-condamne-a-de-la-prison-avec-sursis_1956627.html', 'edf1': 'https://www.lemonde.fr/societe/article/2011/11/10/edf-condamnee-pour-l-espionnage-de-greenpeace_1602078_3224.html', 'edf2': 'https://www.franceinter.fr/economie/edf-relaxee-en-appel-pour-espionnage-de-greenpeace', 'edf3': 'https://www.lemonde.fr/planete/article/2013/02/06/espionnage-de-greenpeace-edf-relaxe-en-appel_1827937_3244.html', 'jmlp': 'https://www.francetvinfo.fr/politique/jean-marie-le-pen/mort-de-jean-marie-le-pen-on-a-liste-ses-nombreuses-condamnations-par-la-justice_2811103.html', 'sol': 'https://www.ouest-france.fr/societe/justice/affaire-thierry-solere-la-belle-mere-du-depute-et-le-cabinet-deloitte-mis-en-examen-18620e7c-cb00-11ec-b8ac-24494cad7a04', 'perp1': 'https://www.liberation.fr/politique/a-perpignan-louis-aliot-force-par-la-justice-de-debaptiser-son-esplanade-rendant-hommage-a-une-figure-de-loas-20250204_7QJZS6PCHFGUJGD7PZSKVPCFTM/', 'perp2': 'https://www.lefigaro.fr/flash-actu/perpignan-l-esplanade-pierre-sergent-co-fondateur-de-l-oas-devient-place-des-victimes-du-fln-algerien-20250404', 'vann': 'https://www.courdecassation.fr/decision/6140270d0d2ae3f9c25d5bba', 'c8': 'https://www.lesechos.fr/tech-medias/medias/nouvelle-amende-pour-la-chaine-c8-a-cause-de-lemission-de-cyril-hanouna-1948064'}
W = {'jois': ('Maryse Joissains-Masini', 'prise ill.gale|favoritisme|chauffeur|d.tournement'), 'flo': ('Gaston Flosse', 'emplois fictifs|OPT|Atiti|citerne|Erima'), 'obo': ('Danièle Obono', 'tribunal|cassation|coupable|parquet'), 'va': ('Valeurs actuelles', 'condamn.*Obono|Obono.*condamn|cassation'), 'wil': ('Guy Wildenstein', '202[4-6]|pourvoi'), 'lub': ("Incendie de l'usine Lubrizol à Rouen", 'mis(e|es)? en examen|renvoi|correctionnel'), 'tuv': ('Poly Implant Prothèse', 'T.V'), 'sole': ('Thierry Solère', '202[3-6]|renvoi|non-lieu'), 'tib2': ('Jean Tiberi', 'cour d.appel|dix mois|pourvoi|rejette'), 'er': ("Naufrage de l'Erika", 'cassation|Cour de cassation'), 'azf3': ("Explosion de l'usine AZF de Toulouse", 'rejet|2019'), 'hel': ('BNP Paribas', 'Helvet'), 'veo': ('Société générale', 'Kerviel|Libye|corruption'), 'rai': ('SNCF', 'Br.tigny|condamn'), 'bre': ('Accident ferroviaire de Brétigny-sur-Orge', 'condamn|tribunal'), 'eck': ('Accident de TGV à Eckwersheim', 'condamn|tribunal'), 'mil': ('Accident de Millas', 'condamn|tribunal'), 'cum': ('CumEx Files', 'condamn|perquis'), 'egi': ('Ghislaine Arabian', 'condamn'), 'flo2': ('Église Saint-Nicolas-des-Champs', 'condamn'), 'cap': ('Thierry Carcenac', 'condamn'), 'val': ('Naomi Musenga', 'condamn|tribunal'), 'sivens': ('Mort de Rémi Fraisse', 'non-lieu|cassation|CEDH|Cour europ'), 'theo': ('Affaire Théo', 'condamn|appel'), 'zineb': ('Mort de Zineb Redouane', 'non-lieu|cassation|juge')}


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


@essai
def wikis():
    def f(k):
        try: return wiki(W[k][0], W[k][1], 6, 1100)
        except Exception as e: return repr(e)[:150]
    with ThreadPoolExecutor(5) as x: return dict(zip(W, x.map(f, W)))


def lancer(g):
    t = time.time()
    try: S[g.__name__] = g()
    except Exception as e:
        import traceback; S[g.__name__] = f'{type(e).__name__} {e}' + traceback.format_exc()[-900:]
    print(g.__name__, round(time.time() - t), 's', file=sys.stderr); S[g.__name__ + '_s'] = round(time.time() - t)


with ThreadPoolExecutor(7) as x: list(x.map(lancer, P))
open('sonde.json', 'w').write('{}'); print(json.dumps(S, ensure_ascii=False, indent=1, default=str))
#
