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
def jeux(q): return [[d['title'], d['id'], (d.get('organization') or {}).get('name'), d['last_update'][:10], [[r['title'][:80], r['format'], r['url'][:200]] for r in d['resources'][:4]]] for d in json.loads(lire(q))['data']]
essai('cnccfp', lambda: jeux(API + 'datasets/?organization=534fff63a3a7292c64a77d67&page_size=100'))
for q in ('sanctions AMF', 'sanctions CNIL', 'amendes DGCCRF', 'convention judiciaire intérêt public', 'comptes de campagne candidats', 'registre de transparence union européenne', 'aides publiques entreprises', 'subventions associations État'):
    essai('jeux ' + q, lambda: jeux(API + 'datasets/?page_size=8&q=' + quote(q)))
for n, u in {'cnil': 'https://www.cnil.fr/fr/les-sanctions-prononcees-par-la-cnil', 'amf': 'https://www.amf-france.org/fr/sanctions-transactions/decisions-de-la-commission-des-sanctions', 'dgccrf': 'https://www.economie.gouv.fr/dgccrf/sanctions', 'cjip afa': 'https://www.agence-francaise-anticorruption.gouv.fr/fr/convention-judiciaire-dinteret-public',
             'cjip justice': 'https://www.justice.gouv.fr/documentation/bulletin-officiel/conventions-judiciaires-dinteret-public', 'cjip pnf': 'https://www.tribunal-de-paris.justice.fr/75/conventions-judiciaires-dinteret-public'}.items(): essai(n, lambda: page(u))
Path('sonde.json').write_text(json.dumps(S, ensure_ascii=False, indent=0), encoding='utf-8')
