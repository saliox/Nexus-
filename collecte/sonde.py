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


U = {'falco': 'https://www.franceinfo.fr/faits-divers/justice-proces/detournement-de-fonds-publics-15-mois-de-prison-avec-sursis-et-trois-ans-de-peine-d-ineligibilite-requis-contre-l-ancien-maire-de-toulon-hubert-falco_8335212.html', 'perdriau': 'https://www.franceinfo.fr/faits-divers/justice-proces/chantage-a-la-sextape-a-saint-etienne-la-demande-de-remise-en-liberte-de-gael-perdriau-mise-en-delibere-au-30-decembre_8328891.html', 'morano': 'https://www.franceinfo.fr/politique/ump/nadine-morano/la-cour-d-appel-ecarte-l-immunite-parlementaire-de-nadine-morano-et-relance-l-instruction-dans-l-affaire-d-un-tweet-contre-la-marche-des-fiertes_8341178.html', 'fedorova': 'https://www.franceinfo.fr/societe/justice/xenia-fedorova-visee-par-une-enquete-pour-non-declaration-d-activites-d-influence-etrangere_8332968.html', 'bollore': 'https://www.franceinfo.fr/economie/vincent-bollore/proces-bollore-le-delibere-sera-rendu-le-25-mars-2027-a-10h-annonce-le-tribunal-correctionnel-de-paris_8334084.html', 'ikea0': 'https://www.franceinfo.fr/economie/entreprises/ikea/espionnage-de-salaries-chez-ikea-france-un-ancien-pdg-condamne-en-appel-a-quatre-mois-de-prison-avec-sursis_5626259.html', 'ikea1': 'https://www.franceinfo.fr/economie/entreprises/ikea/espionnage-de-salaries-ikea-france-condamnee-a-un-million-d-euros-d-amende_4664475.html', 'dep0': 'https://www.franceinfo.fr/sante/grossesse/depakine/sanofi-condamne-dans-l-affaire-depakine-pourquoi-ce-jugement-est-particulierement-important-notamment-pour-les-victimes_6775228.html', 'dep1': 'https://www.franceinfo.fr/sante/grossesse/depakine/sanofi-condamne-dans-l-affaire-depakine-une-tres-grande-victoire-dans-ce-combat-d-une-rudesse-extraordinaire-salue-la-lanceuse-d-alerte-marine-martin_6773560.html', 'dep2': 'https://www.franceinfo.fr/sante/grossesse/depakine/affaire-de-la-depakine-sanofi-condamne-a-indemniser-une-famille-a-hauteur-de-450-000-euros-pour-manque-d-informations-sur-la-notice_5138155.html', 'dep3': 'https://www.franceinfo.fr/sante/grossesse/depakine/depakine-il-faut-que-la-culpabilite-change-de-camp-estime-le-pere-d-une-fille-handicapee-qui-porte-plainte-contre-x_7877972.html', 'dep4': 'https://www.franceinfo.fr/sante/grossesse/depakine/affaire-de-la-depakine-le-tribunal-de-paris-juge-sanofi-responsable-d-un-manque-de-vigilance-et-d-information-sur-les-risques-du-medicament_4905085.html', 'dep5': 'https://www.franceinfo.fr/sante/grossesse/depakine/scandale-de-la-depakine-l-agence-nationale-de-securite-du-medicament-annonce-sa-mise-en-examen-pour-homicides-involontaires_4175049.html', 'aubagne': 'https://www.franceinfo.fr/faits-divers/immeubles-effondres-a-marseille/proces-en-appel-des-effondrements-de-la-rue-d-aubagne-jusqu-a-trois-ans-de-prison-ferme-requis-contre-les-prevenus_8325363.html', 'payan': 'https://www.franceinfo.fr/faits-divers/justice-proces/le-maire-de-marseille-entendu-par-les-gendarmes-apres-une-plainte-pour-menaces_8325240.html', 'ce_dep': 'https://www.conseil-etat.fr/fr/arianeweb/CE/decision/2026-05-07/502487', 'brut': 'https://www.brut.media/fr/articles/france/justice-faits-divers/harcelement-moral-peine-confirmee-en-appel-pour-lex-deputee-laetitia-avia', 'elimas': 'https://thesun.my/world-news/former-french-ministry-official-convicted-for-work-place-harassment-IP14284387', 'elimas2': 'https://newswav.com/article/former-french-ministry-official-convicted-for-work-place-harassment-A2506_Tn3ZTK', 'elimas3': 'https://stephanelarue.com/?p=170486', 'chalus': 'https://la1ere.franceinfo.fr/guadeloupe/'}
LI = {'arif': 'https://www.franceinfo.fr/politique/affaire/affaire-kader-arif/', 'mercier': 'https://www.franceinfo.fr/politique/michel-mercier/', 'mariani': 'https://www.franceinfo.fr/politique/thierry-mariani/', 'fn': 'https://www.franceinfo.fr/politique/front-national/', 'eelv': 'https://www.franceinfo.fr/politique/eelv/', 'elimas': 'https://www.franceinfo.fr/politique/gouvernement-de-jean-castex/', 'la1': 'https://la1ere.franceinfo.fr/guadeloupe/', 'cjr': 'https://www.franceinfo.fr/politique/cour-de-justice-de-la-republique/', 'avia': 'https://www.franceinfo.fr/politique/laetitia-avia/', 'azf': 'https://www.franceinfo.fr/faits-divers/explosion-de-l-usine-azf/', 'dussopt': 'https://www.franceinfo.fr/politique/olivier-dussopt/', 'jp2': 'https://www.franceinfo.fr/faits-divers/justice-proces/2.html', 'aff2': 'https://www.franceinfo.fr/politique/affaire/2.html', 'soc': 'https://www.franceinfo.fr/societe/justice/', 'rn2': 'https://www.franceinfo.fr/politique/rn/', 'eco': 'https://www.franceinfo.fr/economie/entreprises/', 'env': 'https://www.franceinfo.fr/environnement/pollution/', 'sante': 'https://www.franceinfo.fr/sante/medicament/', '20j': 'https://www.20minutes.fr/justice/', '20p': 'https://www.20minutes.fr/politique/', 'ld': 'https://www.ladepeche.fr/faits-divers/justice/', 'fig': 'https://www.lefigaro.fr/actualite-france/justice', 'hum': 'https://www.humanite.fr/societe/justice', 'hufj': 'https://www.huffingtonpost.fr/justice/', 'bfm': 'https://www.bfmtv.com/police-justice/', 'rtl': 'https://www.rtl.fr/actu/justice-faits-divers', 'euro1': 'https://www.europe1.fr/Police-Justice', 'cdj': 'https://www.leclubdesjuristes.com/en-bref/', 'aj': 'https://www.actu-juridique.fr/penal/'}


def art(h):
    try:
        b = telecharger(h, essais=1, delai=60)
        if b[:4] == b'%PDF' or b'%PDF' in b[:20]: return lu(h)
        if b[:2] == b'\\x1f\\x8b': b = gzip.decompress(b)
        t = re.sub(r'(?s)<(script|style|nav|footer|aside|svg)\\b.*?</\\1>', ' ', texte(b)); i = t.find('<h1'); t = t[max(i, 0):]; x = ' | '.join(x for x in (propre(html.unescape(re.sub('<[^>]+>', ' ', x))) for x in re.findall(r'(?s)<(?:p|h1|h2|li|time)\\b[^>]*>(.*?)</(?:p|h1|h2|li|time)>', t)) if len(x) > 9)
        d = re.search(r'"datePublished"\s*:\s*"([^"]+)', texte(b)); return (d.group(1) if d else '?') + ' ' + (x[:4600] if 'conseil-etat' not in h else x[-7000:])
    except Exception as e: return repr(e)[:120]


MOT = r'condamn|relax|enqu[êe]te|class[ée]e? sans|garde à vue|mis(?:e)? en examen|proc[èe]s|perquisition|d[ée]tournement|jug[ée]|corruption|scandale|non-lieu|appel|in[ée]ligib|plainte|cassation'


@essai
def listes():
    def f(h):
        try: t = texte(telecharger(h, essais=1, delai=40))
        except Exception as e: return repr(e)[:100]
        o, vu = [], set()
        for u, x in re.findall(r'(?s)<a\\b[^>]*href="([^"]+)"[^>]*>(.*?)</a>', t):
            x = propre(html.unescape(re.sub('<[^>]+>', ' ', x)))[:170]
            if len(x) > 34 and re.search(MOT, x, re.I) and u not in vu: vu.add(u); o.append([u, x])
        return o[:45]
    with ThreadPoolExecutor(6) as x: return dict(zip(LI, x.map(f, LI.values())))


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
