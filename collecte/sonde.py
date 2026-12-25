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
def dgc(q, n=5, r=4):
    return [[d[0][:90], d[1], d[2], d[3], [[x[0][:45], x[1], x[2], x[3]] for x in d[4][:r]]] for d in dg(q, n)]


@essai
def jeux():
    Q2 = ['accessibilité médecins', 'médecins généralistes communes', 'maternités', 'prisons', 'établissements pénitentiaires', 'personnes détenues', 'catastrophes naturelles', 'GASPAR', 'émissions polluantes', 'taxe foncière taux', 'fiscalité locale particuliers', 'représentativité syndicale', 'cabinets ministériels', 'asile', 'titres de séjour', "aides d'Etat", 'France 2030', 'plan de relance', 'jeux argent opérateurs', 'nucléaire', 'urgences', 'magistrats', 'justice délais', 'dépenses communication gouvernement', 'publicité', 'logements vacants', 'passoires DPE communes', 'autoroutes', 'participations État', 'salaires fonction publique', 'hauts fonctionnaires', 'rémunération dirigeants', 'logement ministres', 'véhicules', 'gens du voyage', 'SDF hébergement', 'expulsions locatives', 'surendettement', 'pauvreté communes', 'RSA', 'fraude fiscale', 'fraude sociale', 'contrôle fiscal', 'amendes', 'radars', 'vidéoprotection', 'police municipale effectifs', 'armes']
    with ThreadPoolExecutor(6) as x: return dict(zip(Q2, x.map(lambda q: tenter({'x': lambda: dgc(q, 5, 2)})['x'], Q2)))


@essai
def drees():
    B = 'https://data.drees.solidarites-sante.gouv.fr/api/explore/v2.1/catalog/datasets?limit=12&where='
    return tenter({q: (lambda q=q: [[d['dataset_id'], d['metas']['default']['title'][:90], (d['metas']['default'].get('modified') or '')[:10]] for d in j(B + Q('search("%s")' % q))['results']]) for q in ['accessibilité potentielle', 'urgences', 'maternité', 'lits', 'médecins', 'hospitalière']})


@essai
def elec():
    d = j('https://www.data.gouv.fr/api/1/datasets/6481e741d4cf002ec0efec9d/'); return [[r['title'], r['format'], (r.get('filesize') or 0) // 1000000, r['url'], (r.get('description') or '')[:300]] for r in d['resources']]


@essai
def eurostat():
    def e(code, q): 
        x = j('https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/%s?format=JSON&lang=FR&%s' % (code, q)); return [x['label'][:90], x['size'], x['id'], {k: list(v['category']['label'].items())[:6] for k, v in x['dimension'].items()}, list(x['value'].items())[:4]]
    return tenter({k: (lambda c=c, q=q: e(c, q)) for k, (c, q) in {'asile': ('migr_asyappctza', 'geo=FR&lastTimePeriod=3'), 'sejour': ('migr_resfirst', 'geo=FR&citizen=TOTAL&duration=TOTAL&lastTimePeriod=3'), 'immi': ('migr_imm8', 'geo=FR&sex=T&age=TOTAL&lastTimePeriod=2'), 'homicide': ('crim_off_cat', 'geo=FR&iccs=ICCS0101&lastTimePeriod=3'), 'prison': ('crim_pris_cap', 'geo=FR&lastTimePeriod=3'), 'juges': ('crim_just_job', 'geo=FR&lastTimePeriod=2'), 'medecins': ('hlth_rs_prs2', 'geo=FR&lastTimePeriod=2'), 'lits': ('hlth_rs_bds1', 'geo=FR&lastTimePeriod=2'), 'gini': ('ilc_di12', 'geo=FR&lastTimePeriod=2'), 'pauvrete': ('ilc_li02', 'geo=FR&sex=T&age=TOTAL&lastTimePeriod=2'), 'femmes': ('earn_gr_gpgr2', 'geo=FR&lastTimePeriod=2'), 'elec': ('nrg_pc_204', 'geo=FR&lastTimePeriod=2')}.items()})


@essai
def divers():
    def t(u, n=600):
        b = telecharger(u, essais=1, delai=60); return len(b), texte(b[:n * 3])[:n]
    return tenter({
        'justice_det': lambda: liens('https://www.justice.gouv.fr/documentation/etudes-et-statistiques', 'détenu|pénitent|écrou'),
        'justice_det2': lambda: liens('https://www.justice.gouv.fr/documentation/etudes-et-statistiques/mesure-incarceration', 'incarc|écrou|détenu'),
        'acpr': lambda: liens('https://acpr.banque-france.fr/fr/reglementation/recueil-de-jurisprudence', 'décision|sanction|procédure'),
        'acpr2': lambda: liens('https://acpr.banque-france.fr/', 'sanction'),
        'anj': lambda: liens('https://anj.fr/', 'sanction'),
        'asnr': lambda: liens('https://www.asnr.fr/controle/installations-nucleaires', 'événement|incident|inspection|centrale'),
        'armes': lambda: liens('https://www.defense.gouv.fr/dga/actualites', 'export'),
        'cc_anciens': lambda: liens('https://www.conseil-constitutionnel.fr/les-membres', 'membres|président|nommé|depuis'),
        'cc_liste': lambda: liens('https://www.conseil-constitutionnel.fr/le-conseil-constitutionnel/les-membres', 'membres|président|nommé|depuis'),
        'indem': lambda: lu('https://www.assemblee-nationale.fr/dyn/synthese/deputes-groupes-parlementaires/la-situation-materielle-du-depute')[:5000],
        'indem_s': lambda: liens('https://www.senat.fr/connaitre-le-senat/role-et-fonctionnement.html', 'indemnit|budget|situation'),
        'elus_ind': lambda: liens('https://www.collectivites-locales.gouv.fr/collectivites-locales-elus/regime-indemnitaire-des-elus', 'indemn|barème|montant'),
        'telepac': lambda: t('https://www1.telepac.agriculture.gouv.fr/telepac/tbp/feader/afficher.action', 300),
        'tam': lambda: t('https://webgate.ec.europa.eu/competition/transparency/public/search/home', 300)})

def lancer(g):
    t = time.time()
    try: S[g.__name__] = g()
    except Exception as e:
        import traceback; S[g.__name__] = f'{type(e).__name__} {e}' + traceback.format_exc()[-900:]
    print(g.__name__, round(time.time() - t), 's', file=sys.stderr); S[g.__name__ + '_s'] = round(time.time() - t)


with ThreadPoolExecutor(7) as x: list(x.map(lancer, P))
open('sonde.json', 'w').write('{}'); print(json.dumps(S, ensure_ascii=False, indent=1, default=str))
#
