"""Relevé d'échantillons (outil de développement, lancé à la main)."""
import json, re
from html import unescape
from pathlib import Path
from urllib.parse import quote, urljoin
from commun import telecharger, texte

S = {}
def essai(nom, f):
    try: S[nom] = f()
    except Exception as e: S[nom] = f'ÉCHEC {type(e).__name__} {e}'[:300]
def lire(u): return texte(telecharger(u, essais=2, delai=60))
def page(u):
    h = lire(u); liens = [[re.sub(r'\s+', ' ', unescape(re.sub('<[^>]+>', ' ', t))).strip()[:140], urljoin(u, l)] for l, t in re.findall(r'<a[^>]+href="([^"#]+)"[^>]*>(.*?)</a>', h, re.S)]
    corps = re.sub(r'(?s)<(script|style|nav|header|footer).*?</\1>', ' ', h)
    return {'octets': len(h), 'tables': [re.sub(r'\s+', ' ', t)[:2500] for t in re.findall(r'(?s)<table.*?</table>', h)[:2]], 'texte': re.sub(r'\s+', ' ', unescape(re.sub('<[^>]+>', ' ', corps)))[:3500], 'liens': [l for l in liens if l[0]][:150]}
API = 'https://www.data.gouv.fr/api/1/'
import csv, io, zipfile
def tableau(id, k=0):
    d = json.loads(lire(API + f'datasets/{id}/')); r = [x for x in d['resources'] if x['format'] in ('csv', 'xlsx')][k]; b = telecharger(r['url'])
    if r['format'] == 'csv':
        x = texte(b); s = max(';,\t', key=x[:3000].count); L = list(csv.reader(io.StringIO(x), delimiter=s)); return [r['title'], r['url'], len(L), L[:7]]
    z = zipfile.ZipFile(io.BytesIO(b)); ch = [re.sub('<[^>]+>', '', m) for m in re.findall(r'(?s)<si>(.*?)</si>', z.read('xl/sharedStrings.xml').decode())]
    f = z.read(next(n for n in z.namelist() if n.startswith('xl/worksheets/sheet1'))).decode(); R = re.findall(r'(?s)<row.*?</row>', f)
    return [r['title'], r['url'], len(R), [[ch[int(v)] if 't="s"' in a else v for a, v in re.findall(r'(?s)<c ([^>]*)>.*?<v>(.*?)</v>', q)] for q in R[:7]]]
for n, i in {'lg2024': '6888e3794b617d420f807630', 'lg2022': '64fae920331f58ede55b479e', 'lg2017': '5b645c528b4c414d40af517e', 'lg2012': '537d6f18a3a72973a2dc028a', 'sn2023': '66d6bb99dc9fabe64358b755', 'sn2020': '63a1e59857aa3b1a046d9d08', 'sn2017': '5bee813e8b4c41676c51fc8e', 'sn2014': '568141c988ee38427faf0bf7', 'eu2024': '68186b2cf4452b5949728079', 'eu2019': '614c4ecb4c3251b9724b3eec'}.items(): essai(n, lambda: tableau(i))
essai('cnil jeu', lambda: tableau('591af43d88ee3826b379093a'))
def docs(u): h = lire(u); return [[re.sub(r'\s+', ' ', unescape(re.sub('<[^>]+>', ' ', t))).strip()[:160], urljoin(u, l)] for l, t in re.findall(r'<a[^>]+href="([^"#]+)"[^>]*>(.*?)</a>', h, re.S) if re.search(r'pdf|onvention|cjip|sanction|decision', l, re.I)][:120]
for n, u in {'afa': 'https://www.agence-francaise-anticorruption.gouv.fr/acteurs-economiques/conventions-judiciaires-dinteret-public', 'amf1': 'https://www.amf-france.org/fr/sanctions-transactions', 'amf2': 'https://www.amf-france.org/fr/sanctions-transactions/sanctions', 'justice': 'https://www.justice.gouv.fr/justice-france/conventions-judiciaires-dinteret-public', 'pnf': 'https://www.tribunal-de-paris.justice.fr/75/convention-judiciaire-dinteret-public-cjip'}.items(): essai(n, lambda: docs(u))
Path('sonde.json').write_text(json.dumps(S, ensure_ascii=False, indent=0), encoding='utf-8')
