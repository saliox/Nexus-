"""Sonde : regarde la structure réelle des sources avant d'écrire un collecteur. Lancée à la main, ne publie rien."""
import json, re
from commun import telecharger, texte
S = {}


def essai(nom):
    def d(f):
        try: S[nom] = f()
        except Exception as x: S[nom] = f'ÉCHEC {type(x).__name__} {x}'
    return d


@essai('reserve senat')
def _():
    out = []
    for a in (2014, 2016, 2017):
        b = telecharger(f'https://data.senat.fr/data/reserve/reserve{a}.csv'); t = texte(b).splitlines(); out.append([a, len(b), b[:4].hex(), len(t), t[:8], t[-3:]])
    return out


@essai('avis hatvp')
def _():
    p = texte(telecharger('https://www.hatvp.fr/consulter-les-deliberations-et-avis/')); q = re.sub(r'(?s)<(script|style|svg)[^>]*>.*?</\1>', '', p); i = max(q.find('élibération'), 0)
    a = re.findall(r'(?s)<script[^>]*>((?:(?!</script>).){0,3000}ajax(?:(?!</script>).){0,3000})</script>', p)[:3]
    return [len(q), [re.sub(r'\s+', ' ', q[m.start() - 700:m.start() + 900]) for m in list(re.finditer(r'(?i)avis-?\d{4}|deliberation|Reconversion|mobilité', q))[8:12]], a, sorted({x for x in re.findall(r'href="(https://www\.hatvp\.fr/[^"]+)"', p) if re.search(r'avis|delib|wordpress/wp-content/uploads', x)})[:40]]


@essai('hatvp api')
def _():
    out = []
    for u in ('https://www.hatvp.fr/wp-json/wp/v2/types', 'https://www.hatvp.fr/wp-json/wp/v2/search?search=mobilit%C3%A9&per_page=5', 'https://www.hatvp.fr/livraison/opendata/avis.csv', 'https://www.hatvp.fr/open-data/'):
        try: t = texte(telecharger(u, essais=1)); out.append([u, len(t), t[:900] if 'open-data' not in u else re.findall(r'href="([^"]+\.(?:csv|json|xml|zip|xlsx?))"', t)])
        except Exception as x: out.append([u, str(x)])
    return out


print(json.dumps(S, ensure_ascii=False, indent=1))
