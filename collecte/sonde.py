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
import tarfile
def dep(u, d=240): return telecharger(u, essais=1, delai=d)
DR = 'https://data.drees.solidarites-sante.gouv.fr/api/explore/v2.1/catalog/datasets/'
from campagnes import lignes_xlsx
def feuilles(b, mots=''):
    z = zipfile.ZipFile(io.BytesIO(b)); n = re.findall(r'<sheet [^>]*name="([^"]+)"', z.read('xl/workbook.xml').decode()); ch = [html.unescape(re.sub('<[^>]+>', '', m)) for m in re.findall(r'(?s)<si>(.*?)</si>', z.read('xl/sharedStrings.xml').decode())]; o = {}
    for i, t in enumerate(n):
        if mots and not re.search(mots, t, re.I): continue
        x = z.read('xl/worksheets/sheet%d.xml' % (i + 1)).decode(); R = re.findall(r'(?s)<row [^>]*>(.*?)</row>', x); o[t] = [len(R), [[(ch[int(v)] if ty == 's' else v)[:60] for ty, v in re.findall(r'<c [^>]*?(?:t="(\w+)")?[^>]*><v>([^<]*)</v>', re.sub(r'<f[^>]*>.*?</f>|<f[^>]*/>', '', r))][:12] for r in R[:14]]]
    return [n, o]


@essai
def prison():
    b = dep('https://www.justice.gouv.fr/sites/default/files/2026-10/STMF_2026_10_1.xlsx'); n, o = feuilles(b, 'xxxxx'); k = [x for x in n]; return [k, feuilles(b, 'etab|densit|occup|établ|_1$|T1$|^1')[1]]


@essai
def mensuel():
    B = 'https://www.justice.gouv.fr/documentation/etudes-et-statistiques'; return tenter({k: (lambda u=u: [x for x in liens(u, 'détenu|incarc|mensuel|densit|occup')]) for k, u in {'p': B, 'l': B + '/infos-rapides-justice-liste-tous-numeros', 'm': B + '/statistiques-mensuelles-population-detenue-ecrouee', 'm2': B + '/mesure-lincarceration', 'm3': B + '/statistique-mensuelle-personnes-ecrouees-detenues-france'}.items()})


@essai
def apl():
    a = j(DR + '530_l-accessibilite-potentielle-localisee-apl/attachments')['attachments']; L = [x['href'] for x in a if 'generalist' in x['href']]; b = dep(L[0]); return [L, len(b), feuilles(b, '20|note|lisez|desc')]


@essai
def eurostat():
    def e(q):
        code, q = q.split('?'); x = j('https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/%s?format=JSON&lang=FR&geo=FR&geo=EU27_2020&%s&sinceTimePeriod=2014' % (code, q)); return [x['label'][:80], [[i, s, list(x['dimension'][i]['category']['label'].items())[:9]] for i, s in zip(x['id'], x['size']) if s > 1 and i != 'time'], len(x['value']), list(x['value'].values())[-3:], list(x['dimension']['time']['category']['index'])[-1:]]
    return tenter({k: (lambda q=q: e(q)) for k, q in {'asile': 'migr_asyappctza?citizen=EXT_EU27_2020&applicant=FRST&sex=T&age=TOTAL', 'asile1000': 'tps00191?', 'sejour': 'migr_resfirst?reason=TOTAL&citizen=TOTAL&duration=TOTAL&unit=PER', 'etrangers': 'migr_pop1ctz?citizen=TOTAL&citizen=FOR&sex=T&age=TOTAL&unit=NR', 'nes': 'migr_pop3ctb?c_birth=FOR&c_birth=TOTAL&sex=T&age=TOTAL&unit=NR', 'policiers': 'crim_just_job?isco08=OC5412&sex=T&unit=P_HTHAB', 'juges': 'crim_just_job?isco08=PRISJ&sex=T&unit=P_HTHAB', 'juges2': 'crim_just_job?isco08=OC2612A&sex=T&unit=P_HTHAB', 'medecins': 'hlth_rs_prs2?unit=P_HTHAB&wstatus=PRACT&med_spec=PHYS', 'lits': 'hlth_rs_bds1?unit=P_HTHAB&facility=HBEDT&hlthcare=TOTAL', 'pauvrete': 'ilc_li02?statinfo=MED_EI&unit=PC&rskpovth=A_60&sex=T&age=TOTAL', 'ecart': 'sdg_05_20?nace_r2=B-S_X_O', 'elec': 'nrg_pc_204?siec=E7000&nrg_cons=KWH2500-4999&unit=KWH&tax=I_TAX&currency=EUR', 'ges': 'sdg_13_10?', 'renouv': 'nrg_ind_ren?nrg_bal=REN&unit=PC', 'educ': 'gov_10a_exp?sector=S13&na_item=TE&unit=PC_GDP&cofog99=GF09', 'sante': 'gov_10a_exp?sector=S13&na_item=TE&unit=PC_GDP&cofog99=GF07', 'defense': 'gov_10a_exp?sector=S13&na_item=TE&unit=PC_GDP&cofog99=GF02', 'vieillesse': 'gov_10a_exp?sector=S13&na_item=TE&unit=PC_GDP&cofog99=GF1002', 'smic': 'earn_mw_cur?currency=EUR', 'logement': 'ilc_lvho07a?incgrp=TOTAL&sex=T&age=TOTAL', 'prixlog': 'prc_hpi_a?purchase=TOTAL&unit=I15_A_AVG', 'decrochage': 'edat_lfse_14?sex=T&wstatus=POP&age=Y18-24', 'retraite': 'lfsi_dwl_a?sex=T', 'route': 'sdg_11_40?unit=RT', 'emploi': 'lfsi_emp_a?indic_em=EMP_LFS&sex=T&age=Y20-64&unit=PC_POP', 'jeunes': 'une_rt_a?sex=T&age=Y15-24&unit=PC_ACT', 'femmesv': 'crim_hom_soff?', 'natalite': 'demo_find?indic_de=TOTFERRT', 'bio': 'org_cropar?crops=UAAXK0000&agprdmet=TOTAL&unit=PC_UAA'}.items()})


@essai
def jo():
    z = tarfile.open(fileobj=io.BytesIO(dep('https://echanges.dila.gouv.fr/OPENDATA/JORF/JORF_20261223-220122.tar.gz'))); o, N = [], Counter()
    for m in z:
        if '/article/' in m.name and m.name.endswith('.xml'):
            s = z.extractfile(m).read().decode('utf-8', 'replace'); t = re.search(r'<TITRE_TXT[^>]*>([^<]*)', s); t = t.group(1) if t else ''; k = 'cab' if re.search(r'(?:nomination|cessation|fin de fonctions)[^<]{0,60}cabinet', t) else 'dec' if re.match('Décret', t) and re.search(r'nomination|cessation|fin de fonctions', t) else ''
            N[k] += 1
            if k: c = re.search(r'(?s)<BLOC_TEXTUEL>(.*?)</BLOC_TEXTUEL>', s); o.append([k, t[:200], re.search('cid="([^"]+)"', s).group(1), re.sub(r'\s+', ' ', re.sub('<[^>]+>', ' ', c.group(1) if c else ''))[:420]])
    return [N, [x for x in o if x[0] == 'cab'][:5], [x for x in o if x[0] == 'dec'][:12]]


@essai
def acpr():
    B = 'https://acpr.banque-france.fr'; L = []
    for p in range(1, 9):
        try: L += [u for u in re.findall(r'<loc>([^<]+)', texte(dep(B + '/sitemaps/acpr/sitemap.xml?page=%d' % p))) if 'sanction' in u and '/fr/' in u]
        except Exception as e: L.append(repr(e)[:80]); break
    r = texte(dep(B + '/fr/reglementation/recueil-des-sanctions')); return [len(L), L[:6], L[-6:], liens(B + '/fr/reglementation/recueil-des-sanctions', 'décision|sanction|société'), len(r)]


@essai
def geo():
    return tenter({'g': lambda: len(dep('https://files.georisques.fr/GASPAR/gaspar.zip', 60)), 'dg': lambda: [[r['title'], r['url']] for r in j('https://www.data.gouv.fr/api/1/datasets/675ccaefca9ad114f7b02f30/')['resources']][:4]})


def lancer(g):
    t = time.time()
    try: S[g.__name__] = g()
    except Exception as e:
        import traceback; S[g.__name__] = f'{type(e).__name__} {e}' + traceback.format_exc()[-900:]
    print(g.__name__, round(time.time() - t), 's', file=sys.stderr); S[g.__name__ + '_s'] = round(time.time() - t)


with ThreadPoolExecutor(7) as x: list(x.map(lancer, P))
open('sonde.json', 'w').write('{}'); print(json.dumps(S, ensure_ascii=False, indent=1, default=str))
#
