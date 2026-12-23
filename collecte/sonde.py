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
from urllib.request import Request, urlopen
from commun import UA
def debut(u, n=60000):
    with urlopen(Request(u, headers=UA), timeout=40) as r: return [r.headers.get('Content-Length'), r.read(n)]
essai('hatvp xml', lambda: (lambda x: [x[0], x[1].decode('utf-8', 'replace')[:9000]])(debut('https://www.hatvp.fr/livraison/merge/declarations.xml')))
D = 'https://www.data.gouv.fr/api/1/datasets/'
def jeux2(q): return [[d['title'], d['id'], (d.get('organization') or {}).get('name'), d['last_update'][:10], [[r['title'][:70], r['format'], r.get('filesize'), r['url'][:170]] for r in d['resources'][:9]]] for d in json.loads(lire(D + '?page_size=6&q=' + quote(q)))['data']]
for q in ('répertoire national des élus', 'réserve parlementaire', 'élections législatives résultats candidats', 'inéligibilité compte de campagne conseil constitutionnel', 'subventions aux associations PLF jaune', 'légion d honneur'): essai('dg ' + q, lambda: jeux2(q))
AN = 'https://data.assemblee-nationale.fr/static/openData/repository/17/'
def zip1(u, k=1, m=2600):
    b = telecharger(u, delai=40); z = zipfile.ZipFile(io.BytesIO(b)); n = [x for x in z.namelist() if x.endswith('.json')]; return [len(b), len(n), [z.read(x).decode()[:m] for x in n[:k]]]
essai('an qg', lambda: zip1(AN + 'questions/questions_gouvernement/Questions_gouvernement.json.zip'))
essai('an qe', lambda: zip1(AN + 'questions/questions_ecrites/Questions_ecrites.json.zip', 1, 1200))
def ag():
    b = telecharger(AN + 'vp/reunions/Agenda.json.zip', delai=40); z = zipfile.ZipFile(io.BytesIO(b))
    for x in z.namelist():
        if x.endswith('.json'):
            t = z.read(x).decode()
            if 'participantInterne' in t and 'absent' in t: return [len(b), t[:200], t[t.find('participants') - 20:][:1500], t[-900:]]
essai('an agenda', ag)
essai('hatvp avis', lambda: (lambda h: [len(h), lk(h, 'delib|avis|page|nomin')[:40]])(lire('https://www.hatvp.fr/consulter-les-deliberations-et-avis/')))
essai('an sanctions', lambda: lk(lire('https://www.assemblee-nationale.fr/dyn/17/organes/bureau'), 'sanction|disciplin'))
Path('sonde.json').write_text(json.dumps(S, ensure_ascii=False, indent=0), encoding='utf-8')
