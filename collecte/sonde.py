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
import gzip, io, subprocess, tempfile, zipfile
HTV = 'https://github.com/HowTheyVote/data/releases/latest/download/'
def gz(n, k=3): return texte(gzip.decompress(telecharger(HTV + n))).split('\n')[:k]
for n in ('votes.csv.gz', 'members.csv.gz', 'groups.csv.gz', 'national_parties.csv.gz', 'group_memberships.csv.gz'): essai('htv ' + n, lambda: gz(n))
def tete_gz(n):
    from urllib.request import Request, urlopen
    from commun import UA
    with urlopen(Request(HTV + n, headers=UA), timeout=120) as r: return gzip.GzipFile(fileobj=io.BytesIO(r.read(200000))).read(1200).decode()
essai('htv votes membres', lambda: tete_gz('member_votes.csv.gz'))
def brut(u, a, n=2500): h = lire(u); i = max(h.find(a), 0); return [len(h), h[i:i + n]]
essai('senat liste', lambda: brut('https://www.senat.fr/scrutin-public/scr2025.html', 'scr2025-3', 1800))
essai('senat scrutin', lambda: brut('https://www.senat.fr/scrutin-public/2025/scr2025-100.html', 'senateur/', 2500)); essai('senat scrutin texte', lambda: page('https://www.senat.fr/scrutin-public/2025/scr2025-100.html', 2500, 5)['texte'])
essai('arcom p1', lambda: brut('https://www.arcom.fr/se-documenter/espace-juridique/decisions?page=1', 'mettant en demeure', 1500)); essai('arcom p60', lambda: [l for l in page('https://www.arcom.fr/se-documenter/espace-juridique/decisions?page=60')['liens'] if '/decisions/' in l[1]][:12])
essai('arcom decision', lambda: page('https://www.arcom.fr/se-documenter/espace-juridique/decisions/decision-du-2-decembre-2026-portant-sanction-lencontre-de-la-societe-dexploitation-dun-service-dinformation-sesi', 3500, 5)['texte'])
def ressources(i): d = json.loads(lire(API + f'datasets/{i}/')); return [d['title'], d.get('license'), d['description'][:900], [[r['title'][:90], r['format'], r['url'], r.get('filesize')] for r in d['resources']]]
essai('tantdeparole', lambda: ressources('6afdd1148cebd074e37794c6')); essai('scrutins 3 chambres', lambda: ressources('6aa126b722f207d2e45389be'))
def pdf(u, mot, n=6000):
    with tempfile.NamedTemporaryFile(suffix='.pdf') as f:
        f.write(telecharger(u)); f.flush(); x = subprocess.run(['pdftotext', '-layout', f.name, '-'], capture_output=True, text=True).stdout
    i = x.find(mot); return [len(x), x[max(i, 0):max(i, 0) + n]]
essai('an fiche 64', lambda: pdf('https://www.assemblee-nationale.fr/dyn/contenu/telechargement/629167/file/Fiche%2064%20-%20Responsabilit%C3%A9%20du%20Gouvernement.pdf', 'ANNEXE'))
def agenda():
    z = zipfile.ZipFile(io.BytesIO(telecharger('https://data.assemblee-nationale.fr/static/openData/repository/17/vp/reunions/Agenda.json.zip'))); L = z.namelist(); s = [n for n in L if 'IDS' in n or 'SEANCE' in n.upper()]
    return [len(L), L[:3], len(s), json.loads(z.read(s[len(s) // 2] if s else L[0]))]
essai('an agenda', agenda)
for n, u in {'hatvp influence': 'https://www.hatvp.fr/influence-etrangere/', 'hatvp repertoire ie': 'https://www.hatvp.fr/le-repertoire-des-activites-dinfluence-etrangere/', 'hatvp opendata': 'https://www.hatvp.fr/open-data/', 'an deonto': 'https://www.assemblee-nationale.fr/dyn/deontologie', 'an voyages': 'https://www.assemblee-nationale.fr/dyn/deontologie/declarations-dons-avantages-invitations-voyages', 'senat obligations': 'https://www.senat.fr/connaitre-le-senat/role-et-fonctionnement/les-obligations-deontologiques-des-senateurs.html'}.items(): essai(n, lambda: page(u, 1800, 60))
for q in ('influence étrangère', 'représentants intérêts étrangers HATVP', 'invitations déplacements parlementaires', 'dons avantages députés'): essai('jeux ' + q, lambda: jeux(API + 'datasets/?page_size=6&q=' + quote(q)))
Path('sonde.json').write_text(json.dumps(S, ensure_ascii=False, indent=0), encoding='utf-8')
