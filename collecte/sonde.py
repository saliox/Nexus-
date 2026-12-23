"""Relevé d'échantillons (outil de développement, lancé à la main)."""
import json, re, urllib.parse, urllib.request
from collections import Counter
from pathlib import Path
from commun import telecharger, texte
R = {}
def essai(nom, f):
    try: R[nom] = f()
    except Exception as e: R[nom] = f'ECHEC {type(e).__name__} {e}'[:300]
essai('hemicycle', lambda: texte(telecharger('https://hemicycle-france.fr/data/export/candidatures-presidentielle-2027.csv'))[:9000])
def fact():
    q = urllib.request.Request('https://storage.googleapis.com/datacommons-feeds/claimreview/latest/data.json', headers={'User-Agent': 'Nexus/1.0'})
    with urllib.request.urlopen(q, timeout=300) as r: b = r.read()
    d = json.loads(b); L = d.get('dataFeedElement', d); out = {'octets': len(b), 'cles': list(d)[:8], 'n': len(L), 'date': d.get('dateModified')}
    C, ex, rec = Counter(), {}, Counter()
    for e in L:
        for i in (e.get('item') or []) if isinstance(e.get('item'), list) else [e.get('item') or e]:
            u = str((i or {}).get('url')); m = re.match(r'https?://([^/]+)', u)
            if m and re.search(r'afp\.com|lemonde\.fr|liberation\.fr|20minutes\.fr|tf1info\.fr|francetvinfo|franceinfo|lexpress|observers\.france24|lesurligneurs|defacto|factuel', m[1]):
                C[m[1]] += 1; rec[(m[1], str(i.get('datePublished'))[:4])] += 1; ex.setdefault(m[1], i)
                if str(i.get('datePublished')) > str(ex[m[1]].get('datePublished')): ex[m[1]] = i
    out['fr'] = C.most_common(20); out['annees'] = sorted((f'{a} {b}', n) for (a, b), n in rec.items()); out['ex'] = ex
    return out
essai('claimreview', fact)
def dg(q): return [[x['title'], x['id'], (x.get('organization') or {}).get('name'), x.get('last_modified', '')[:10], [r['url'] for r in x['resources'][:4]]] for x in json.loads(texte(telecharger('https://www.data.gouv.fr/api/1/datasets/?page_size=7&q=' + urllib.parse.quote(q))))['data']]
for q in ('comptes de campagne élection présidentielle', 'résultats élection présidentielle premier tour', 'données essentielles commande publique consolidées', 'sanctions CNIL', 'usage des armes police nationale IGPN', 'Autorité des marchés financiers sanctions', 'subventions versées aux associations', 'aide publique partis politiques', 'dons partis politiques'): essai('dg ' + q, lambda: dg(q))
essai('cnil', lambda: re.sub(r'\s+', ' ', re.sub(r'<script.*?</script>|<style.*?</style>', '', texte(telecharger('https://www.cnil.fr/fr/les-sanctions-prononcees-par-la-cnil')), flags=re.S))[20000:27000])
for n, p, a, b in (('ARNAULT', 'BERNARD', '1949-01-01', '1949-12-31'), ('BOLLORE', 'VINCENT', '1952-01-01', '1952-12-31')):
    essai('ent ' + n, lambda: json.loads(texte(telecharger(f'https://recherche-entreprises.api.gouv.fr/search?nom_personne={n}&prenoms_personne={p}&type_personne=dirigeant&date_naissance_personne_min={a}&date_naissance_personne_max={b}&per_page=5'))))
for u in ('https://www.data.gouv.fr/api/1/datasets/53699233a3a729239d2051c4/',): pass
Path('sonde.json').write_text(json.dumps(R, ensure_ascii=False, indent=1)[:60000], encoding='utf-8')
