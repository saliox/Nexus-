"""Relevé d'échantillons (outil de développement, lancé à la main)."""
import json, re, urllib.parse
from pathlib import Path
from commun import telecharger, texte
R = {}
def essai(nom, f):
    try: R[nom] = f()
    except Exception as e: R[nom] = f'ECHEC {type(e).__name__} {e}'[:300]
J = lambda u: json.loads(texte(telecharger(u)))
def jeu(q, n=8):
    D = J('https://www.data.gouv.fr/api/1/datasets/?page_size=%d&q=%s' % (n, urllib.parse.quote(q)))['data']
    return [[d['id'], d['title'][:110], (d.get('organization') or {}).get('name'), d['last_modified'][:10], [[r['title'][:70], r['format'], r['url'], r.get('filesize')] for r in d['resources'][:9]]] for d in D]
essai('campagne', lambda: jeu('comptes de campagne élection présidentielle CNCCFP'))
essai('dons', lambda: jeu('CNCCFP comptes de campagne 2024 législatives européennes', 6))
def res(id): d = J('https://www.data.gouv.fr/api/1/datasets/' + id + '/'); return [d['title'], [[r['title'][:80], r['format'], r['url'], r.get('filesize')] for r in d['resources'][:14]]]
essai('p2022', lambda: res('6253d5639cd8ac26faea5efe')); essai('p2017', lambda: jeu('élection présidentielle 23 avril et 7 mai 2017 résultats définitifs premier tour', 5)); essai('p2022t2', lambda: jeu('élection présidentielle 10 et 24 avril 2022 résultats définitifs second tour', 5))
def lic():
    o = []
    for u in ('https://hemicycle-france.fr/data', 'https://hemicycle-france.fr/data/', 'https://hemicycle-france.fr/mentions-legales', 'https://hemicycle-france.fr/robots.txt'):
        try:
            t = re.sub(r'\s+', ' ', re.sub('<[^>]+>', ' ', re.sub(r'<(script|style).*?</\1>', '', texte(telecharger(u)), flags=re.S)))
            o.append([u, [t[max(0, m.start() - 250):m.start() + 350] for m in list(re.finditer(r'[Ll]icence|réutilis|CC[ -]BY', t))[:5]] or t[:600]])
        except Exception as e: o.append([u, str(e)])
    return o
essai('licence', lic)
essai('hemtout', lambda: texte(telecharger('https://hemicycle-france.fr/data/export/candidatures-presidentielle-2027.csv')))
essai('rob', lambda: texte(telecharger('https://www.franceinfo.fr/robots.txt'))[600:5000])
def pages():
    o = []
    for n in (3, 10, 15, 20, 25, 30, 35):
        try: t = texte(telecharger(f'https://www.franceinfo.fr/vrai-ou-fake/{n}.html')); o.append([n, len(re.findall(r'href="(/vrai-ou-fake/[^"]+_\d+\.html)', t)), re.findall(r'href="(/vrai-ou-fake/[^"]+_\d+\.html)', t)[-1:]])
        except Exception as e: o.append([n, str(e)])
    return o
essai('pages', pages)
def cl():
    o, t = [], texte(telecharger('https://www.franceinfo.fr/vrai-ou-fake/2.html')) + texte(telecharger('https://www.franceinfo.fr/vrai-ou-fake/10.html'))
    for l in list(dict.fromkeys(re.findall(r'href="(/(?:vrai-ou-fake|replay-radio/le-vrai-du-faux)/[^"]+_\d+\.html)', t)))[:24]:
        p = texte(telecharger('https://www.franceinfo.fr' + l)); c = [x for x in re.findall(r'<script[^>]*ld\+json[^>]*>(.*?)</script>', p, re.S) if 'ClaimReview' in x]
        for x in c[:1]:
            y = json.loads(x); y = next((z for z in (y if isinstance(y, list) else y.get('@graph', [y])) if z.get('@type') == 'ClaimReview'), {}); o.append([l[-60:], y.get('claimReviewed'), y.get('itemReviewed', {}).get('author'), y.get('reviewRating', {}).get('alternateName'), y.get('datePublished')])
        if not c: o.append([l[-60:], None])
    return o
essai('claims', cl)
Path('sonde.json').write_text(json.dumps(R, ensure_ascii=False, indent=1)[:90000], encoding='utf-8')
