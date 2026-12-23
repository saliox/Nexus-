"""Relevé d'échantillons (outil de développement, lancé à la main)."""
import json, re
from html import unescape
from pathlib import Path
from urllib.parse import quote, urljoin
from commun import telecharger, texte

S = {}
import signal
def trop(*_): raise TimeoutError('45 secondes')
signal.signal(signal.SIGALRM, trop)
def essai(nom, f):
    signal.alarm(45)
    try: S[nom] = f()
    except BaseException as e: S[nom] = f'ÉCHEC {type(e).__name__} {e}'[:300]
    signal.alarm(0); Path('sonde.json').write_text(json.dumps(S, ensure_ascii=False, indent=0), encoding='utf-8')
def lire(u): return texte(telecharger(u, essais=2, delai=60))
net = lambda t: re.sub(r'\s+', ' ', unescape(re.sub('<[^>]+>', ' ', t))).strip()
def page(u, n=2500, m=90):
    h = lire(u); corps = re.sub(r'(?s)<(script|style|nav|header|footer).*?</\1>', ' ', h)
    return {'octets': len(h), 'tables': [re.sub(r'\s+', ' ', t)[:1800] for t in re.findall(r'(?s)<table.*?</table>', h)[:2]], 'texte': net(corps)[:n], 'liens': [[net(t)[:120], urljoin(u, l)] for l, t in re.findall(r'(?s)<a[^>]+href="([^"#]+)"[^>]*>(.*?)</a>', corps) if net(t)][:m]}
API = 'https://www.data.gouv.fr/api/1/'
def jeux(q): return [[d['title'], d['id'], (d.get('organization') or {}).get('name'), d['last_update'][:10], [[r['title'][:80], r['format'], r['url'][:200]] for r in d['resources'][:4]]] for d in json.loads(lire(q))['data']]
def gh(r): return [[x['tag_name'], x['published_at'][:10], [[a['name'], a['size']] for a in x['assets']][:30]] for x in json.loads(lire(f'https://api.github.com/repos/{r}/releases?per_page=2'))]
import gzip, io, subprocess, tempfile, zipfile
def pdf(u, mot, n=6000):
    with tempfile.NamedTemporaryFile(suffix='.pdf') as f:
        f.write(telecharger(u)); f.flush(); x = subprocess.run(['pdftotext', '-layout', f.name, '-'], capture_output=True, text=True).stdout
    i = x.find(mot); return [len(x), x[max(i, 0):max(i, 0) + n]]
lk = lambda h, m='': sorted({(net(b)[:120], a) for a, b in re.findall(r'(?s)<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>', h) if re.search(m, a + b, re.I)})[:60]
B = 'https://www.autoritedelaconcurrence.fr'
def dispo(u, m=2600):
    with tempfile.NamedTemporaryFile(suffix='.pdf') as f:
        f.write(telecharger(B + u)); f.flush(); x = subprocess.run(['pdftotext', f.name, '-'], capture_output=True, text=True).stdout
    i = max(x.rfind('PAR CES MOTIFS'), x.rfind('Par ces motifs')); return [len(x), re.sub(r'\s+', ' ', x[i:i + m])]
for k, u in {'apple ca': '/sites/default/files/appealsd/2022-10/Arr%C3%AAt%20RG%2020-08582.pdf', 'apple cass': '/sites/default/files/appealsd/2026-05/pourvoi_n%C2%B022-22.623_13_05_2026.pdf', 'google ca': '/sites/default/files/appealsd/2023-02/cour-d%27appel_n%C2%B02115387_19_01_2023.pdf', 'dmla ca': '/sites/default/files/appealsd/2023-02/Arr%C3%AAt%20RG%20n%C2%B0%2020-14632.pdf', 'dmla cass': '/sites/default/files/appealsd/2025-07/pourvoi_n%C2%B023-13.391_25_06_2025-1.pdf', 'tr cass': '/sites/default/files/appealsd/2025-11/19D25.pdf', 'messagerie ca': '/sites/default/files/docs/ca_15d19.pdf', 'messagerie cass': '/sites/default/files/appealsd/2021-09/cass_15d19.pdf', 'cheques ca': '/sites/default/files/appealsd/2021-12/ca3_10d28_dec21.pdf', 'cheques cass': '/sites/default/files/appealsd/2024-01/pourvoi_n%C2%B021-26.015_28_06_2023.pdf'}.items(): essai(k, lambda: dispo(u))
for k, u in {'c apple': '/fr/communiques-de-presse/apple-tech-data-et-ingram-micro-sanctionnes', 'c google': '/fr/communiques-de-presse/remuneration-des-droits-voisins-lautorite-sanctionne-google-hauteur-de-500', 'c dmla': '/fr/communiques-de-presse/traitement-de-la-dmla-lautorite-sanctionne-3-laboratoires-pour-des-pratiques', 'c tr': '/fr/communiques-de-presse/lautorite-de-la-concurrence-inflige-des-sanctions-dun-total-de-pres-de-415', 'c sols': '/fr/communiques-de-presse/lautorite-sanctionne-hauteur-de-302-millions-deuros-les-trois-principaux', 'c messagerie': '/fr/communiques-de-presse/lautorite-de-la-concurrence-rend-aujourdhui-une-decision-par-laquelle-elle', 'c cheques': '/fr/communiques-de-presse/lautorite-de-la-concurrence-sanctionne-11-banques-hauteur-de-3849-millions'}.items(): essai(k, lambda: (lambda x: x[max(x.find('Publié le'), 0):][:2900])(net(re.sub(r'(?s)<(script|style|nav|header|footer).*?</\1>', ' ', lire(B + u)))))
Path('sonde.json').write_text(json.dumps(S, ensure_ascii=False, indent=0), encoding='utf-8')
