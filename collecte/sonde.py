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
def lu_long(h, f='/tmp/x%d.pdf'):
    f = f % (abs(hash(h)) % 9999); open(f, 'wb').write(dep(h)); return re.sub(r'[ ]{3,}', '   ', subprocess.run(['pdftotext', '-layout', f, '-'], capture_output=True, text=True).stdout)
def feuilles(b, n=4, lignes=8):
    import openpyxl
    w = openpyxl.load_workbook(io.BytesIO(b), read_only=True, data_only=True); return {s.title: [s.max_row, [[str(c)[:38] for c in r[:14] if c is not None] for r in s.iter_rows(min_row=1, max_row=lignes, values_only=True)]] for s in w.worksheets[:n]}
DR = 'https://data.drees.solidarites-sante.gouv.fr/api/explore/v2.1/catalog/datasets/'


@essai
def geo():
    def z(u):
        b = dep(u, 90); z = zipfile.ZipFile(io.BytesIO(b)); return [len(b), [[n.filename, n.file_size, z.open(n).read(700).decode('utf-8', 'replace')] for n in z.infolist()]]
    return tenter({'gaspar': lambda: z('https://files.georisques.fr/GASPAR/gaspar.zip'), 'gaspar0': lambda: z('http://files.georisques.fr/GASPAR/gaspar.zip'), 'irep': lambda: z('https://files.georisques.fr/irep/2024.zip')})


@essai
def cc():
    t = texte(dep('https://www.conseil-constitutionnel.fr/les-membres-depuis-1959')); i = t.find('Nommé'); s = re.sub(r'\s+', ' ', re.sub('<[^>]+>', '|', t)); s = re.sub(r'(\| ?)+', '|', s); k = s.find('Nommé'); return [len(t), t[max(0, i - 900):i + 500], s[k - 300:k + 1500], s.count('Nommé')]


@essai
def prison():
    B = 'https://www.justice.gouv.fr'; t = texte(dep(B + '/documentation/etudes-et-statistiques/statistiques-trimestrielles-milieu-ferme')); L = re.findall(r'href="([^"]+)"[^>]*>\s*(?:<[^>]+>\s*)*([^<]{8,140})', t); L = [x for x in L if re.search('xls|ods|csv|pdf|2026|mensuel|densit', x[0] + x[1], re.I)][:16]
    return [L, tenter({'mens': lambda: liens(B + '/documentation/etudes-et-statistiques', 'mensuel|densit|occupation'), 'etab': lambda: liens(B + '/recherche?search_api_fulltext=densité+carcérale+établissement', 'densit|établissement|mensuel')})]


@essai
def apl():
    a = j(DR + '530_l-accessibilite-potentielle-localisee-apl/attachments')['attachments']; L = [[x['metas'].get('title'), x['href'][-70:]] for x in a]; g = [x['href'] for x in a if 'generalist' in x['href']]; return [L, feuilles(dep(g[0]), 5, 12) if g else None]


@essai
def mater():
    return [j(DR + 'fichier_maternites_112021/records?limit=2&order_by=annee%20desc')['results'], j(DR + 'fichier_maternites_112021/records?select=annee,count(*)%20as%20n,sum(acctot)%20as%20a&group_by=annee&limit=40')['results'], j(DR + 'graphique-1-evolution-du-nombre-de-lits-et-de-places-au-31-decembre-depuis-fin-2013/records?limit=20&order_by=annee')['results'][-3:], j(DR + 'dd_effectifs_medecins_en_activite_2012-a-2026/records?limit=20&order_by=annees')['results'][-3:]]


@essai
def elec():
    r = urlopen(Request('https://data-pipeline-open.s3.sbg.io.cloud.ovh.net/elections/candidats_results.csv', headers=UA), timeout=60); h = r.readline().decode(); L = [r.readline().decode()[:260] for _ in range(3)]; n, t, V = 0, time.time(), {}
    for l in r:
        n += 1; k = l[:14].split(b';')[0]; V[k] = V.get(k, 0) + 1
        if time.time() - t > 60: break
    return [h, L, n, {k.decode(): v for k, v in V.items()}]


@essai
def pm():
    b = dep('https://static.data.gouv.fr/resources/police-municipale-effectifs-par-commune/20260212-085753/enquete-stats-pm-2024.ods'); x = zipfile.ZipFile(io.BytesIO(b)).read('content.xml').decode(); R = re.findall(r'(?s)<table:table-row.*?</table:table-row>', x); return [len(R), [[propre(re.sub('<[^>]+>', ' ', c))[:60] for c in re.findall(r'(?s)<table:table-cell.*?(?:</table:table-cell>|/>)', r)][:16] for r in R[:9]]]


@essai
def jo():
    z = tarfile.open(fileobj=io.BytesIO(dep('https://echanges.dila.gouv.fr/OPENDATA/JORF/JORF_20261223-220122.tar.gz'))); o = []
    for m in z.getmembers():
        if '/article/' in m.name and m.name.endswith('.xml'):
            s = z.extractfile(m).read().decode('utf-8', 'replace')
            if re.search(r'au cabinet d|portant nomination[^<]{0,90} - M', s): o.append(s[:3800])
    return [len(o), o[:3]]


@essai
def acpr():
    B = 'https://acpr.banque-france.fr'; return tenter({'sm': lambda: [len(x := texte(dep(B + '/sitemap.xml'))), x[:600]], 'sm1': lambda: [u for u in re.findall(r'<loc>([^<]+)', texte(dep(B + '/fr/sitemap.xml'))) if 'sanction' in u][:20], 'pg': lambda: re.findall(r'href="(/fr/[^"]*(?:sanction|jurisprud|recueil)[^"]*)"', texte(dep(B + '/fr/nos-missions/sanctionner-les-manquements')))[:20]})


@essai
def paie():
    a = lu('https://www.assemblee-nationale.fr/dyn/synthese/deputes-groupes-parlementaires/la-situation-materielle-du-depute'); D = {'vp1': 'https://www.vie-publique.fr/fiches/19431-quel-est-le-salaire-du-president-de-la-republique', 'vp2': 'https://www.vie-publique.fr/fiches/20179-combien-gagne-un-ministre', 'vp3': 'https://www.vie-publique.fr/fiches/19492-quelles-sont-les-indemnites-dun-parlementaire', 'vp4': 'https://www.vie-publique.fr/fiches/20180-les-elus-locaux-sont-ils-remuneres', 'cl': 'https://www.collectivites-locales.gouv.fr/collectivites-locales-elus/indemnites-des-elus', 'sen': 'https://www.senat.fr/connaitre-le-senat/role-et-fonctionnement/lindemnite-parlementaire.html', 'sen2': 'https://www.senat.fr/role/senateurs_info/statut.html', 'elysee': 'https://www.elysee.fr/la-presidence/le-budget-de-la-presidence', 'vpr': 'https://www.vie-publique.fr/recherche?search_api_fulltext=indemnit%C3%A9+parlementaire'}
    return [[a[m.start() - 160:m.start() + 60] for m in list(re.finditer(r'\d €|\d euros', a))[:16]], {k: lu(u)[:1300] for k, u in D.items()}]


@essai
def agf():
    t = lu_long('https://www.agfpn.fr/pdfs/rapport-agfpn-2025-vf.pdf'); L = t.splitlines(); return [l[:190] for l in L if re.search(r'^\s*(CFDT|CGT|CGT.FO|CFTC|CFE.CGC|UNSA|SOLIDAIRES|MEDEF|LES ENTREPRENEURS|U2P|FNSEA|UDES|FESAC|TOTAL)\b.*\d', l)][:70]


def lancer(g):
    t = time.time()
    try: S[g.__name__] = g()
    except Exception as e:
        import traceback; S[g.__name__] = f'{type(e).__name__} {e}' + traceback.format_exc()[-900:]
    print(g.__name__, round(time.time() - t), 's', file=sys.stderr); S[g.__name__ + '_s'] = round(time.time() - t)


with ThreadPoolExecutor(7) as x: list(x.map(lancer, P))
open('sonde.json', 'w').write('{}'); print(json.dumps(S, ensure_ascii=False, indent=1, default=str))
#
