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
def art(h):
    try:
        b = telecharger(h, essais=1, delai=60)
        if b[:4] == b'%PDF' or b'%PDF' in b[:20]: return lu(h)
        if b[:2] == b'\x1f\x8b': b = gzip.decompress(b)
        t = re.sub(r'(?s)<(script|style|nav|footer|aside|svg)\b.*?</\1>', ' ', texte(b)); i = t.find('<h1'); t = t[max(i, 0):]; x = ' | '.join(x for x in (propre(html.unescape(re.sub('<[^>]+>', ' ', x))) for x in re.findall(r'(?s)<(?:p|h1|h2|li|time)\b[^>]*>(.*?)</(?:p|h1|h2|li|time)>', t)) if len(x) > 9)
        d = re.search(r'"datePublished"\s*:\s*"([^"]+)', texte(b)); return (d.group(1) if d else '?') + ' ' + (x[:4600] if 'conseil-etat' not in h else x[-7000:])
    except Exception as e: return repr(e)[:120]




def rech(m):
    q = Q(m)
    def f(u, mo):
        try: t = texte(telecharger(u, essais=1, delai=40))
        except Exception as e: return repr(e)[:60]
        vu, o = set(), []
        for a, x in re.findall(r'(?s)<a\b[^>]*href="([^"]+)"[^>]*>(.*?)</a>', t):
            x = propre(html.unescape(re.sub('<[^>]+>', ' ', x)))
            if len(x) > 30 and a not in vu and re.search(mo, x + ' ' + a, re.I): vu.add(a); o.append([urllib.parse.urljoin(u, a), x[:110]])
        return o[:7]
    mo = '|'.join(re.escape(norm(w))[:9] for w in m.split() if len(w) > 4)
    return {'fig': f('https://recherche.lefigaro.fr/recherche/%s/' % q, mo), 'club': f('https://www.leclubdesjuristes.com/?s=' + q, mo), 'ps': f('https://www.publicsenat.fr/recherche?q=' + q, mo), 'rep': f('https://reporterre.net/spip.php?page=recherche&recherche=' + q, mo), 'lcp': f('https://lcp.fr/recherche?keys=' + q, mo), 'eur': f('https://www.europe1.fr/recherche?q=' + q, mo)}


@essai
def cherche():
    M = ['Estanguet enquête classée', 'Mariani Dialogue franco-russe', 'Lubrizol mise en examen', 'Morandini cassation']; return {m: rech(m) for m in M}


@essai
def lus():
    U = ['https://www.leclubdesjuristes.com/en-bref/affaire-betharram-une-seconde-mise-en-examen-pour-viol-14160/', 'https://www.leclubdesjuristes.com/en-bref/affaire-betharram-deux-signalements-a-la-cour-de-justice-de-la-republique-visant-francois-bayrou-classes-sans-suite-9583/', 'https://www.sudradio.fr/societe/a-betharram-des-crimes-de-masse-et-des-centaines-de-victimes-trop-longtemps-ignorees-conclut-une-enquete', 'https://ansm.sante.fr/actualites/communique-levothyrox', 'https://www.quechoisir.org/actualite-levothyrox-merck-en-examen-pour-tromperie-n103739', 'https://www.europe1.fr/node/755867', 'https://questions.assemblee-nationale.fr/q17/17-19494QE.htm', 'https://reporterre.net/Lubrizol-mise-en-examen-pour-atteinte-grave-a-la-sante-et-l-environnement', 'https://www.tendanceouest.com/actualite-386290-rouen-lubrizol-l-etat-doit-indemniser-un-agriculteur.html', 'https://www.rugbypass.com/fr/news/lappel-du-proces-altrad-laporte-aura-lieu-en-decembre-2025', 'https://www.europe1.fr/node/73507', 'https://www.publicsenat.fr/actualites/non-classe/soiree-macron-a-las-vegas-fin-des-investigations-vers-une-mise-hors-de-cause-de', 'https://www.lefigaro.fr/flash-eco/affaire-business-france-muriel-penicaud-dit-n-avoir-rien-a-se-reprocher-20231226', 'https://www.lefigaro.fr/flash-actu/l-affaire-paul-francois-contre-monsanto/bayer-proche-d-un-denouement-20201019', 'https://www.quechoisir.org/actualite-prets-en-francs-suisses-helvet-immo-condamnation-confirmee-en-appel-pour-une-filiale-de-bnp-paribas-n112736/', 'https://www.ladepeche.fr/2022/09/14/ex-generation-identitaire-deux-militants-relaxes-en-appel-10543853.php', 'https://www.politis.fr/articles/2024/03/polluants-eternels-pfas-perfluores-au-sud-de-lyon-le-scandale-sanitaire-arkema/', 'https://www.franceinfo.fr/societe/justice/le-maire-de-noisy-le-sec-brievement-place-en-garde-a-vue-pour-un-hommage-rendu-a-georges-ibrahim-abdallah_8333577.html', 'https://www.lefigaro.fr/faits-divers/jean-marc-morandini-condamne-en-appel-a-18-mois-de-prison-avec-sursis-pour-harcelement-sexuel-20250127', 'https://www.lefigaro.fr/faits-divers/condamne-pour-injures-raciales-envers-linda-kebbab-taha-bouhafs-n-a-toujours-pas-dedommage-la-policiere-20240', 'https://www.conseil-etat.fr/actualites/controles-d-identite-au-facies-le-conseil-d-etat-rejette-l-action-de-groupe-des-associations', 'https://www.mediapart.fr/journal/fil-dactualites/300323/le-petrolier-perenco-vise-en-france-par-plusieurs-enquetes-pour-corruption', 'https://disclose.ngo/fr/article/petrole-et-paradis-fiscaux-les-interets-caches-de-la-ministre-de-la-transition-energetique']
    out = {}
    for u in U: out[u] = art(u)[:3300]; time.sleep(1)
    return out


def lancer(g):
    t = time.time()
    try: S[g.__name__] = g()
    except Exception as e:
        import traceback; S[g.__name__] = f'{type(e).__name__} {e}' + traceback.format_exc()[-900:]
    print(g.__name__, round(time.time() - t), 's', file=sys.stderr); S[g.__name__ + '_s'] = round(time.time() - t)


with ThreadPoolExecutor(7) as x: list(x.map(lancer, P))
open('sonde.json', 'w').write('{}'); print(json.dumps(S, ensure_ascii=False, indent=1, default=str))
#
# envoi 88 1798224319
