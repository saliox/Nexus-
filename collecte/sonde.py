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
def tsv(u, a, b):
    with tempfile.NamedTemporaryFile(suffix='.pdf') as f:
        f.write(telecharger(u)); f.flush(); x = subprocess.run(['pdftotext', '-tsv', f.name, '-'], capture_output=True, text=True).stdout.split('\n')
    return [len(x), x[a:b]]
essai('senat tsv', lambda: tsv('https://www.senat.fr/fileadmin/cru-1797329324/Connaitre_le_Senat/Fiches_techniques/Deontologie/Liste_cadeaux_avantages_invitations.pdf', 0, 90))
def dec(u):
    h = lire(u); return [len(h), sorted(set(re.findall(r'href="([^"]+\.(?:pdf|csv|xlsx?)[^"]*|[^"]*(?:telechargement|visualisation|declaration|don|voyage)[^"]*)"', h)))[:40], net(re.sub(r'(?s)<(script|style|nav|header|footer).*?</\1>', ' ', h))[:1500]]
essai('an declarations', lambda: dec('https://www.assemblee-nationale.fr/dyn/deontologie/declarations'))
essai('an dons', lambda: dec('https://www.assemblee-nationale.fr/dyn/deontologie/declaration-deontologue'))
essai('hatvp liste', lambda: (lambda h: [len(h), re.findall(r'https?:[^"\' <>]+(?:json|csv|api|ajax)[^"\' <>]*', h)[:15], net(re.sub(r'(?s)<(script|style|nav|header|footer).*?</\1>', ' ', h))[:2500], [l for l in re.findall(r'href="([^"]+)"', h) if 'influence' in l][:40]])(lire('https://www.hatvp.fr/repertoire-de-linfluence-etrangere/liste-des-entites-influence-enregistrees/')))
for k in (0, 1, 5, 20, 45): essai(f'arcom {k}', lambda: (lambda h: [len(re.findall('card-title', h)), re.findall(r'(?s)<h2 class="card-title">.*?<a[^>]*>(.*?)</a>', h)[:2], re.findall(r'page=(\d+)', h)[-3:]])(lire('https://www.arcom.fr/se-documenter/espace-juridique/decisions' + (f'?page={k}' if k else ''))))
essai('arcom filtres', lambda: re.findall(r'(?s)name="field_type_de_decision_target_id\[(\d+)\]".{0,400}?<label[^>]*>(.*?)</label>', lire('https://www.arcom.fr/se-documenter/espace-juridique/decisions'))[:90])
def ent(u, m=60):
    h = lire(u); out = []
    for x in re.finditer(r'(?s)<(h[1-6]|button|summary|li class="col")[^>]*>(.*?)</', h): out.append([x[1][:9], net(x[2])[:70]])
    ded = [o for i, o in enumerate(out) if i == 0 or o[0] != out[i - 1][0] or not o[0].startswith('li')]; return ded[:m]
essai('senat struct', lambda: ent('https://www.senat.fr/scrutin-public/2025/scr2025-340.html')); essai('senat avant', lambda: (lambda h: h[max(h.find('senateur/') - 1500, 0):h.find('senateur/')])(lire('https://www.senat.fr/scrutin-public/2025/scr2025-340.html')))
def seance():
    z = zipfile.ZipFile(io.BytesIO(telecharger('https://data.assemblee-nationale.fr/static/openData/repository/17/loi/scrutins/Scrutins.json.zip'))); n = [x for x in z.namelist() if x.endswith('.json')][-1]; s = json.loads(z.read(n)).get('scrutin', {}); return {k: (v if isinstance(v, (str, type(None))) else str(v)[:120]) for k, v in s.items()}
essai('an scrutin', seance)
for u in ('https://www.assemblee-nationale.fr/connaissance/engagements-49-3.asp', 'https://www2.assemblee-nationale.fr/connaissance/engagements-49-3.asp', 'https://www.assemblee-nationale.fr/dyn/histoire-et-patrimoine/engagements-de-responsabilite-du-gouvernement-et-motions-de-censure-depuis-1958', 'https://www2.assemblee-nationale.fr/decouvrir-l-assemblee/engagements-de-responsabilite-du-gouvernement-et-motions-de-censure', 'https://www.assemblee-nationale.fr/dyn/decouvrir-l-assemblee/engagements-de-responsabilite-du-gouvernement-et-motions-de-censure'): essai(u[-70:], lambda: page(u, 700, 5))
for leg in ('16', '15'): essai('agenda ' + leg, lambda: len(telecharger(f'https://data.assemblee-nationale.fr/static/openData/repository/{leg}/vp/reunions/Agenda{"" if leg == "16" else "_XV"}.json.zip')))
Path('sonde.json').write_text(json.dumps(S, ensure_ascii=False, indent=0), encoding='utf-8')
