"""Sonde : regarde une source avant d'écrire ou de modifier un collecteur. Ne publie rien."""
import csv, gzip, io, json, re, sys, time, urllib.parse, zipfile
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from urllib.request import Request, urlopen
sys.path.insert(0, 'collecte')
from commun import UA, liste, norm, propre, telecharger, texte
S, P = {}, []
Q = urllib.parse.quote


def essai(g): P.append(g); return g


def j(u, donnees=None, entetes={}):
    with urlopen(Request(u, headers={**UA, **entetes}, data=donnees), timeout=90) as r: b = r.read(); return json.loads(gzip.decompress(b) if b[:2] == b'\x1f\x8b' else b)


def tenter(d):
    out = {}
    for k, f in d.items():
        try: out[k] = f()
        except Exception as e: out[k] = repr(e)[:300]
    return out


PDFS = ['https://www.tribunal-de-paris.justice.fr/sites/default/files/2026-12/Communiqu%C3%A9%20Que%20Choisir%20c.%20Stellantis.pdf', 'https://www.tribunal-de-paris.justice.fr/sites/default/files/2026-11/CP%202026.11.30%2010%C3%A8me%20chambre.pdf', 'https://www.tribunal-de-paris.justice.fr/sites/default/files/2026-04/CP2026.04.01%2017%C3%A8me%20chambre_0_0.pdf', 'https://www.tribunal-de-paris.justice.fr/sites/default/files/2026-04/CP%202026.03.12%20-%2034%C3%A8me%20chambre.pdf', 'https://www.tribunal-de-paris.justice.fr/sites/default/files/2026-04/CP2026.03.09.17%C3%A8me%20chambre.pdf', 'https://www.tribunal-de-paris.justice.fr/sites/default/files/2026-04/CP%202026.01.29%20-%2032%C3%A8me%20chambre_0.pdf', 'https://www.tribunal-de-paris.justice.fr/sites/default/files/2026-04/CP%202025.12.19%20-%20R%C3%A9f%C3%A9r%C3%A9s%20Affaires%20Kick%20et%20Shein.pdf', 'https://www.tribunal-de-paris.justice.fr/sites/default/files/2026-07/260709_CP%20CJIP%20SHAD.pdf', 'https://www.tribunal-de-paris.justice.fr/sites/default/files/2024-01/240124CPANNONAY.pdf', 'https://www.tribunal-de-paris.justice.fr/sites/default/files/2023-06/230630_CP Lecornu.pdf', 'https://www.tribunal-de-paris.justice.fr/sites/default/files/2023-05/230526_CP DOLPHINapublier.pdf', 'https://www.tribunal-de-paris.justice.fr/sites/default/files/2022-10/221003_CP%20mise%20en%20examen%20Alexis%20Kohler.pdf', 'https://www.tribunal-de-paris.justice.fr/sites/default/files/2022-04/CP%20Wendel%2020%20avril%202022%20.pdf', 'https://www.tribunal-de-paris.justice.fr/sites/default/files/2022-01/CP%2021%20janvier%202022%20d%C3%A9lib%C3%A9r%C3%A9%20Sondages%20de%20l%27Elys%C3%A9e.pdf', 'https://www.tribunal-de-paris.justice.fr/sites/default/files/2021-07/2021_07_01%20-%20CP%20du%20PNF%20Fleur%20Pellerin.pdf', 'https://www.tribunal-de-paris.justice.fr/sites/default/files/2021-07/2021_06_28%20-%20CP%20S%C3%A9gol%C3%A8ne%20ROYAL%20ambassadrice%20des%20p%C3%B4les.pdf', 'https://www.tribunal-de-paris.justice.fr/sites/default/files/2021-07/CP%2024%20juin%202021%20NATIXIS.pdf', 'https://www.tribunal-de-paris.justice.fr/sites/default/files/2021-07/RECTIF%20Communiqu%C3%A9%20de%20presse%20-%20CJIP%20Bollor%C3%A9%20PDF%20BIS.pdf', 'https://www.tribunal-de-paris.justice.fr/sites/default/files/2021-07/communiqu%C3%A9%20de%20presse%20IAAF.pdf', 'https://www.tribunal-de-paris.justice.fr/sites/default/files/2021-07/CP%20PNF%2015%20janvier%202020.pdf', 'https://www.tribunal-de-paris.justice.fr/sites/default/files/2021-07/2019_08_22%20-%20Class%20enqu%C3%AAte%20pr%C3%A9lim%20A.%20Kohler.pdf', 'https://www.cours-appel.justice.fr/sites/default/files/2026-11/communiqu%C3%A9%20de%20presse%20-%20affaire%20du%20financement%20libyen%20CA%20Paris.pdf', 'https://www.cours-appel.justice.fr/sites/default/files/2026-05/20260521%20CP%20Rio%20Paris.pdf', 'https://www.cours-appel.justice.fr/sites/default/files/2026-05/20260521%20Rio%20Paris%20Fautes%20retenues.pdf', 'https://www.cours-appel.justice.fr/sites/default/files/2026-03/CP_chambre%204_10_%20Etat_Shein.pdf', 'https://www.cours-appel.justice.fr/sites/default/files/2024-06/communiqu%C3%A9%20de%20presse%20arr%C3%AAts%205-12_devoir_de_vigilance.pdf', 'https://www.cours-appel.justice.fr/sites/default/files/2024-04/Communiqu%C3%A9%20de%20presse%20r%C3%A9quisitoire%20affaire%20Chlordecone.pdf', 'https://www.cours-appel.justice.fr/sites/default/files/2023-11/communiqu%C3%A9%20de%20presse%20arr%C3%AAt_5-7%20ORPEA%20du%209_11_23_0.pdf', 'https://www.cours-appel.justice.fr/sites/default/files/2023-11/communiqu%C3%A9%20de%20presse%20arr%C3%AAt_CA_Paris_5-4_Uber_Pop.pdf', 'https://www.cours-appel.justice.fr/sites/default/files/2024-01/2024-01-17_CP_chaufferie_de_la_defense.pdf']
HTMLS = ['https://journalauto.com/constructeurs/dieselgate-ex-fca-renvoye-en-correctionnelle-en-france/', 'https://journalauto.com/constructeurs/dieselgate-volkswagen-conteste-la-procedure-penale-francaise/', 'https://www.hatvp.fr/presse/', 'https://www.publicsenat.fr/actualites/politique/scandale-orpea-l-etat-a-les-moyens-d-engager-un-veritable-bras-de-fer-218001']


@essai
def textes2():
    import subprocess, html
    def un(h):
        f = f'/tmp/c{abs(hash(h))}.pdf'
        try:
            b = telecharger(h, essais=1, delai=60)
            if b[:4] == b'%PDF': open(f, 'wb').write(b); return h, re.sub(r'\s+', ' ', subprocess.run(['pdftotext', f, '-'], capture_output=True, text=True).stdout)[:9000]
            if b[:2] == b'\x1f\x8b': b = gzip.decompress(b)
            t = re.sub(r'(?s)<(script|style|nav|footer|aside)\b.*?</\1>', ' ', texte(b)); return h, ' | '.join(x for x in (propre(html.unescape(re.sub('<[^>]+>', ' ', x))) for x in re.findall(r'(?s)<(?:p|h1|h2|li)\b[^>]*>(.*?)</(?:p|h1|h2|li)>', t)) if len(x) > 55)[:7000]
        except Exception as e: return h, repr(e)[:100]
    with ThreadPoolExecutor(5) as X: return dict(X.map(un, PDFS + HTMLS))


def lancer(g):
    t = time.time()
    try: S[g.__name__] = g()
    except Exception as e: S[g.__name__] = f'{type(e).__name__} {e}'
    print(g.__name__, round(time.time() - t), 's', file=sys.stderr)


with ThreadPoolExecutor(7) as x: list(x.map(lancer, P))
open('sonde.json', 'w').write('{}'); print(json.dumps(S, ensure_ascii=False, indent=1))
