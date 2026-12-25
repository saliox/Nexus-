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


W = {'cambadelis': ('Jean-Christophe Cambadélis', '2025|frais de mandat|IRFM'), 'hulot': ('Nicolas Hulot', '2022|classé'), 'helvet': ('Affaire Helvet Immo', '2020|2023|condamn'), 'bretigny': ('Accident ferroviaire de Brétigny-sur-Orge', '300 ?000|euros d.amende|relax'), 'flosse': ('Gaston Flosse', '2014|cassation'), 'azf': ("Catastrophe de l'usine AZF", '2017|2019'), 'lubrizol': ("Incendie de l'usine Lubrizol à Rouen", 'mise en examen|mis en examen|procès|renvoy'), 'avia': ('Laetitia Avia', 'sursis'), 'huchon': ('Jean-Paul Huchon', 'Green|2024|2008'), 'guerrab': ("M'jid El Guerrab", 'sursis|ferme'), 'tapie': ('Bernard Tapie', 'OM|Valenciennes'), 'carignon': ('Alain Carignon', 'Dauphiné|1996'), 'pip': ('Poly Implant Prothèse', 'condamn|cassation'), 'ikea': ('Ikea', 'espionn'), 'squarcini': ('Bernard Squarcini', '2025|2026|LVMH'), 'rugy': ('François de Rugy', 'homard|diffam|HATVP|Mediapart'), 'deliveroo': ('Deliveroo', '2022|2023|2024|2025'), 'mellick': ('Jacques Mellick', 'condamn'), 'medecin': ('Jacques Médecin', 'condamn'), 'urba': ('Affaire Urba', 'condamn'), 'schuller': ('Affaire Schuller-Maréchal', 'condamn'), 'angola': ("Affaire des ventes d'armes à l'Angola", 'relax|condamn'), 'mnef': ('Affaire de la MNEF', 'condamn|relax'), 'dugoin': ('Xavier Dugoin', 'condamn'), 'dray': ('Julien Dray', 'class|enquête|rappel'), 'kucheida': ('Jean-Pierre Kucheida', 'condamn'), 'dalongeville': ('Gérard Dalongeville', 'condamn'), 'megret': ('Bruno Mégret', 'condamn'), 'bompard': ('Jacques Bompard', 'condamn'), 'tiberi': ('Jean Tiberi', 'condamn|faux')}
U = {'chalus': 'https://www.sudradio.fr/societe/guadeloupe-definitivement-declare-ineligible-le-president-de-region-contraint-de-quitter-ses-fonctions', 'arif': 'https://www.ouest-france.fr/societe/justice/l-ancien-ministre-kader-arif-condamne-par-la-cjr-a-un-an-de-prison-avec-sursis-pour-favoritisme-3c24469c-5546-11ed-839c-e6751279409d', 'mercier': 'https://www.leprogres.fr/faits-divers-justice/2023/02/06/emplois-familiaux-fictifs-suite-a-sa-condamnation-michel-mercier-ne-fait-pas-appel', 'mercier2': 'https://www.lepoint.fr/politique/emplois-fictifs-l-ex-garde-des-sceaux-michel-mercier-condamne-26-01-2023-2506361_20.php', 'huchon': 'https://www.ouest-france.fr/societe/justice/prise-illegale-dinterets-jean-paul-huchon-condamne-a-8-mois-de-prison-avec-sursis-386c5a5a-339b-11ef-bc20-1002f59f2c2c', 'cambadelis': 'https://www.connexionfrance.com/news/suspended-jail-term-and-fine-for-french-mp-in-114000-expenses-fraud/677459', 'camba2': 'https://ground.news/article/former-chief-of-ps-jean-christophe-cambadelis-convicted-for-embezzling-more-than-110-000-euros-of-personal-money-charges', 'guerrab': 'https://www.lemonde.fr/politique/article/2023/10/18/agression-d-un-ancien-responsable-ps-peine-confirmee-en-appel-pour-m-jid-el-guerrab_6195146_823448.html', 'avia': 'https://www.brut.media/fr/articles/france/justice-faits-divers/harcelement-moral-peine-confirmee-en-appel-pour-lex-deputee-laetitia-avia', 'lansade': 'https://france3-regions.franceinfo.fr/provence-alpes-cote-d-azur/var/saint-tropez/demissionne-d-office-apres-une-condamnation-pour-abus-de-faiblesse-marc-etienne-lansade-n-est-plus-maire-de-cogolin-3184317.html', 'mariani': 'https://www.lemonde.fr/societe/article/2024/11/13/les-enquetes-visant-l-association-dialogue-franco-russe-classees-sans-suite_6391882_3224.html', 'bareges': 'https://www.ladepeche.fr/2021/12/20/brigitte-bareges-relaxee-pas-de-pourvoi-en-cassation-du-parquet-10004738.php', 'baupin': 'https://www.francetvinfo.fr/politique/affaire/affaire-denis-baupin/denis-baupin-perd-son-proces-en-diffamation-contre-les-medias-et-ses-accusatrices_3406011.html', 'baupin2': 'https://www.lemonde.fr/societe/article/2019/04/19/affaire-baupin-relaxe-pour-les-journalistes-et-les-femmes-qui-accusaient-l-ancien-depute_5452575_3224.html', 'leotard': 'https://www.lemonde.fr/archives/article/2004/02/18/l-affaire-du-fondo-l-ump-et-leotard_4282700_1819218.html', 'ferme': 'https://www.ladepeche.fr/2022/01/21/qui-sont-ces-politiques-francais-deja-condamnes-a-de-la-prison-ferme-10060892.php', 'desir': 'https://www.lexpress.fr/actualite/politique/ces-elus-condamnes-et-reelus_769221.html', 'orpea': 'https://www.boursorama.com/actualite-economique/actualites/deux-anciens-dirigeants-d-orpea-places-en-detention-provisoire-9825f1bab9f23ce0e2cd8f34f368f035', 'depakine': 'https://www.leclubdesjuristes.com/societe/affaire-de-la-depakine-quelle-est-la-responsabilite-de-letat-8990/', 'depakine2': 'https://www.dalloz-actualite.fr/document/ce-7-mai-2026-n-502487', 'depakine3': 'https://informations.handicap.fr/a-sanofi-juge-en-faute-comprendre-affaire-depakine-32131.php', 'retro': 'https://www.sudradio.fr/politique/retro-2026-marine-le-pen-nicolas-sarkozy-rachida-dati-retour-sur-une-annee-marquee-par-les-affaires-judiciaires'}


@essai
def ecoles_():
    import ecoles as M, base64
    try:
        X = (c := M.collecter(None)).annexes['cache']; X['X'] = {k: v for k, v in X['X'].items() if k.startswith('14') or k in ('75056', '75111', '69123', '97411', '13055', '59350', '67482')}
        b = base64.b64encode(gzip.compress(json.dumps(X, ensure_ascii=False).encode())).decode(); return [str(c.notes), [b[i:i + 3000] for i in range(0, len(b), 3000)]]
    except Exception as e: return str(e)[:900]


@essai
def pages():
    with ThreadPoolExecutor(5) as x: return dict(zip(W, x.map(lambda v: tenter({'a': lambda: wiki(*v, n=6, large=1100)}), W.values())))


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
