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
net = lambda t: re.sub(r'\s+', ' ', unescape(re.sub('<[^>]+>', ' ', t))).strip()
def page(u, n=2500, m=90):
    h = lire(u); corps = re.sub(r'(?s)<(script|style|nav|header|footer).*?</\1>', ' ', h)
    return {'octets': len(h), 'tables': [re.sub(r'\s+', ' ', t)[:1800] for t in re.findall(r'(?s)<table.*?</table>', h)[:2]], 'texte': net(corps)[:n], 'liens': [[net(t)[:120], urljoin(u, l)] for l, t in re.findall(r'(?s)<a[^>]+href="([^"#]+)"[^>]*>(.*?)</a>', corps) if net(t)][:m]}
API = 'https://www.data.gouv.fr/api/1/'
def jeux(q): return [[d['title'], d['id'], (d.get('organization') or {}).get('name'), d['last_update'][:10], [[r['title'][:80], r['format'], r['url'][:200]] for r in d['resources'][:4]]] for d in json.loads(lire(q))['data']]
def gh(r): return [[x['tag_name'], x['published_at'][:10], [[a['name'], a['size']] for a in x['assets']][:30]] for x in json.loads(lire(f'https://api.github.com/repos/{r}/releases?per_page=2'))]
essai('htv', lambda: gh('HowTheyVote/data'))
for n, u in {'senat scrutins': 'https://www.senat.fr/scrutin-public/scr2025.html', 'senat donnees': 'https://data.senat.fr/les-donnees/', 'arcom decisions': 'https://www.arcom.fr/se-documenter/espace-juridique/decisions', 'arcom pluralisme': 'https://www.arcom.fr/se-documenter/etudes-et-donnees', 'an 493': 'https://www.assemblee-nationale.fr/dyn/engagements-de-responsabilite-du-gouvernement-et-motions-de-censure',
             'an 493 b': 'https://www2.assemblee-nationale.fr/decouvrir-l-assemblee/engagements-de-responsabilite-du-gouvernement-et-motions-de-censure-depuis-1958', 'an deonto': 'https://www.assemblee-nationale.fr/dyn/deontologie', 'an voyages': 'https://www2.assemblee-nationale.fr/decouvrir-l-assemblee/deontologie-a-l-assemblee-nationale/declarations-de-dons-et-voyages',
             'an reunions': 'https://data.assemblee-nationale.fr/reunions/reunions', 'senat deonto': 'https://www.senat.fr/role/comite_deontologie.html'}.items(): essai(n, lambda: page(u))
for q in ('temps de parole', 'arcom', 'scrutins publics sénat', 'agenda assemblée nationale', 'déontologue assemblée nationale'): essai('jeux ' + q, lambda: jeux(API + 'datasets/?page_size=8&q=' + quote(q)))
Path('sonde.json').write_text(json.dumps(S, ensure_ascii=False, indent=0), encoding='utf-8')
