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


U = {'dep_fin': 'https://www.dalloz-actualite.fr/document/ce-7-mai-2026-n-502487', 'guerrab': 'https://h24info.ma/?p=862488', 'guerrabb': 'https://lepetitjournal.com/expat-politique/actualites/boris-faure-coups-casque-339641', 'elimas': 'https://thesun.my/news/world-news/former-french-ministry-official-convicted-for-work-place-harassment-ip14284387/', 'elimasb': 'https://www.75secondes.fr/?p=93593', 'elimasc': 'https://ground.news/article/paris-moral-harassment-former-secretary-of-state-sentenced-to-10-months-suspended-imprisonment', 'olive': 'https://www.75secondes.fr/actualites/karl-olive-condamne-a-huit-mois-de-prison-avec-sursis', 'oliveb': 'https://stephanelarue.com/karl-olive-condamne-8-mois-avec-sursis-pour-lancien-maire-de-poissy/', 'olivec': 'https://www.infosyvelines.fr/articles/poissy-municipales-annulees-maire-fait-appel-conseil-etat', 'sarko': 'https://fr.euronews.com/2026/03/22/une-enquete-visant-nicolas-sarkozy-pour-trafic-dinfluence-en-russie-classee-sans-suite', 'camba': 'https://ground.news/article/former-chief-of-ps-jean-christophe-cambadelis-convicted-for-embezzling-more-than-110-000-euros-of-personal-money-charges', 'brut': 'https://www.brut.media/fr/articles/france/justice-faits-divers/harcelement-moral-peine-confirmee-en-appel-pour-lex-deputee-laetitia-avia', 'boyer': 'https://www.publicsenat.fr/actualites/politique/la-depute-lr-valerie-boyer-condamnee-pour-licenciement-sans-cause-et-harcelement', 'caussade': 'https://reporterre.net/Deux-ex-dirigeants-de-la-Coordination-rurale-condamnes-pour-prise-illegale-d-interets', 'mercier': 'https://www.publicsenat.fr/actualites/politique/emplois-fictifs-l-ex-garde-des-sceaux-michel-mercier-condamne-a-trois-ans-de-prison-avec-sursis', 'loi2026': 'https://www.vie-publique.fr/loi/loi-presomption-legitime-defense'}
LI = {'fi_affaire': 'https://www.franceinfo.fr/politique/affaire/', 'fi_justice': 'https://www.franceinfo.fr/faits-divers/justice-proces/', 'fi_rn': 'https://www.franceinfo.fr/politique/rassemblement-national/', 'fi_lfi': 'https://www.franceinfo.fr/politique/la-france-insoumise/', 'fi_lr': 'https://www.franceinfo.fr/politique/les-republicains/', 'fi_ps': 'https://www.franceinfo.fr/politique/ps/', 'fi_eelv': 'https://www.franceinfo.fr/politique/europe-ecologie-les-verts/', 'fi_ren': 'https://www.franceinfo.fr/politique/la-republique-en-marche/', 'fi_corr': 'https://www.franceinfo.fr/politique/corruption/', 'fi_ikea': 'https://www.franceinfo.fr/economie/entreprises/ikea/', 'fi_dep': 'https://www.franceinfo.fr/sante/grossesse/depakine/', 'lcp': 'https://lcp.fr/actualites', 'ps': 'https://www.publicsenat.fr/actualites/politique', 'ps_j': 'https://www.publicsenat.fr/thematique/justice', 'rep': 'https://reporterre.net/Justice', 'fi_pol': 'https://www.franceinfo.fr/politique/', 'bas': 'https://basta.media/justice', 'h_j': 'https://www.humanite.fr/mot-cle/justice', 'fi_azf': 'https://www.franceinfo.fr/faits-divers/azf/', 'euronews': 'https://fr.euronews.com/tag/justice', 'vak': 'https://vakita.fr/fr/enquetes', 'disc': 'https://disclose.ngo/fr/investigations', 'fi_orpea': 'https://www.franceinfo.fr/sante/maladie/orpea/'}


def art(h):
    try:
        b = telecharger(h, essais=1, delai=60)
        if b[:4] == b'%PDF' or b'%PDF' in b[:20]: return lu(h)
        if b[:2] == b'\x1f\x8b': b = gzip.decompress(b)
        t = re.sub(r'(?s)<(script|style|nav|footer|aside|svg)\b.*?</\1>', ' ', texte(b)); i = t.find('<h1'); t = t[max(i, 0):]; x = ' | '.join(x for x in (propre(html.unescape(re.sub('<[^>]+>', ' ', x))) for x in re.findall(r'(?s)<(?:p|h1|h2|li|time)\b[^>]*>(.*?)</(?:p|h1|h2|li|time)>', t)) if len(x) > 9)
        return x[:4600] if 'dalloz' not in h else x[-7000:]
    except Exception as e: return repr(e)[:120]


MOT = r'condamn|relax|enqu[êe]te|class[ée]e? sans|garde à vue|mis(?:e)? en examen|proc[èe]s|perquisition|d[ée]tournement|jug[ée]|corruption|scandale|non-lieu|appel|in[ée]ligib|plainte|cassation'


@essai
def listes():
    def f(h):
        try: t = texte(telecharger(h, essais=1, delai=40))
        except Exception as e: return repr(e)[:100]
        o, vu = [], set()
        for u, x in re.findall(r'(?s)<a\b[^>]*href="([^"]+)"[^>]*>(.*?)</a>', t):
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
