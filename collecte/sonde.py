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


PAGES = '''guerriau|https://www.tribunal-de-paris.justice.fr/sites/default/files/2026-04/CP2026.01.27%2010eme%20chambre.pdf
syndicat|https://www.tribunal-de-paris.justice.fr/sites/default/files/2026-04/CP2026.04.16%2032eme%20chambre.pdf
asselineau|https://www.sudradio.fr/societe/agression-et-harcelement-sexuels-francois-asselineau-renvoye-en-proces
takieddine|https://www.leclubdesjuristes.com/en-bref/affaire-de-la-fausse-retractation-de-ziad-takieddine-nicolas-sarkozy-carla-bruni-et-mimi-marchand-renvoyes-en-proces-en-2027-18663/
hassan-cdj|https://www.leclubdesjuristes.com/en-bref/rima-hassan-condamnee-a-six-mois-de-prison-avec-sursis-pour-apologie-du-terrorisme-18751/
hassan-em|https://www.economiematin.fr/?p=245289
hassan-pm|https://www.parismatch.be/actualites/monde/2026/11/30/rima-hassan-condamnee-a-six-mois-de-prison-avec-sursis-pour-apologie-du-terrorisme-FY4L4BJI5RFE5J6U6VTQVYV6YI/
hassan-lnt|https://lanouvelletribune.info/2026/11/malgre-sa-condamnation-rima-hassan-echappe-a-lineligibilite-requise-par-le-parquet
bridey-pp|https://www.parlons-politique.fr/actualite-nationale/quand-des-frais-de-mandat-financent-spa-et-vin-la-confiance-publique-vacille-et-lineligibilite-devient-un-signal-fort_20379/
bridey-bw|https://beninwebtv.bj/deux-ans-de-prison-avec-sursis-pour-lex-depute-lrem-jean-jacques-bridey-pour-detournement-de-fonds-publics/
menard|https://www.maire-info.com/imprimer2.php?param=31348
fousseret|https://www.bluewin.ch/fr/infos/monde/amende-avec-sursis-pour-l-ex-maire-de-besan-on-jean-louis-fousseret-li.3522816
fousseret-tj|https://www.cours-appel.justice.fr/sites/default/files/2025-12/TJ_Besancon_51125.pdf
laabid|https://www.publicsenat.fr/actualites/non-classe/condamne-a-une-peine-d-ineligibilite-mustapha-laabid-fait-appel-et-reste-depute
urba-ps|https://www.publicsenat.fr/actualites/politique/l-ancien-president-de-l-assemblee-nationale-henri-emmanuelli-est-mort-57583
urba-ps2|https://www.publicsenat.fr/actualites/politique/henri-emmanuelli-la-gauche-au-coeur-57581
urba-lar|https://www.larousse.fr/archives/journaux_annee/1993/79/la_corruption
urba-lar96|https://www.larousse.fr/archives/journaux_annee/1996/132/reprise_reprises
urba-lar95|https://www.larousse.fr/archives/journaux_annee/1995/83/corruption_l_annee_de_tous_les_scandales
urba-an|https://www2.assemblee-nationale.fr/sycomore/fiche/2824?legislature=58
urba-it|https://www.irishtimes.com/news/emmanuelli-appeals-verdict-1.35515
total-cp|https://www.tribunal-de-paris.justice.fr/sites/default/files/2025-10/Communiqu%C3%A9%20Greenpeace%20Amis%20de%20la%20Terre%20et%20Notre%20Affaire%20%C3%A0%20Tous%20c.%20Totalenergies%2023102025.pdf
total-ps|https://www.publicsenat.fr/actualites/environnement/proces-de-totalenergies-la-multinationale-partiellement-condamnee-pour-greenwashing
total-disp|https://www.totalenergies.fr/fileadmin/Digital/Documents-contractuels/Dispositif.pdf
diouara|https://www.actu-juridique.fr/penal/flash-le-depute-lfi-aly-diouara-condamne-pour-avoir-diffame-son-rival-socialiste/
orpea-koh|https://kohenavocats.fr/?p=2116039
orpea-bs|https://www.boursorama.com/actualite-economique/actualites/deux-anciens-dirigeants-d-orpea-places-en-detention-provisoire-9825f1bab9f23ce0e2cd8f34f368f035
ft-mdd|https://www.lemondedudroit.fr/droit-a-entreprises/social/285-relations-individuelles/96738-harcelement-moral-institutionnel.html
bareges|https://www.actu-juridique.fr/penal/montauban-du-detournement-de-fonds-publics-au-detournement-du-debat-penal/'''


@essai
def lectures():
    import subprocess, html
    def un(l):
        k, u = l.split('|')
        try:
            b = telecharger(u, essais=1, delai=40)
            if b[:4] == b'%PDF':
                open(f'/tmp/{k}.pdf', 'wb').write(b); return k, subprocess.run(['pdftotext', '-layout', f'/tmp/{k}.pdf', '-'], capture_output=True, text=True).stdout[:9000]
            if b[:2] == b'\x1f\x8b': b = gzip.decompress(b)
            t = texte(b); d = re.findall(r'"datePublished":\s*"([^"]+)"', t)[:1]; t = re.sub(r'(?s)<(script|style|nav|footer|aside)\b.*?</\1>', ' ', t); T = [propre(html.unescape(re.sub('<[^>]+>', ' ', x))) for x in re.findall(r'(?s)<(?:p|h1|h2|li)\b[^>]*>(.*?)</(?:p|h1|h2|li)>', t)]
            return k, d + [x for x in T if len(x) > 55][:45]
        except Exception as e: return k, repr(e)[:200]
    with ThreadPoolExecutor(6) as X: return dict(X.map(un, PAGES.splitlines()))


@essai
def eco4():
    out = {}
    def ods(u):
        b = telecharger(u, essais=2, delai=90); return b
    b = ods('https://data.economie.gouv.fr/api/explore/v2.1/catalog/datasets/plf2023_voies_et_moyens_t2_liste_des_depenses_fiscales/attachments/plf2023_voies_et_moyens_t2_liste_des_depenses_fiscales_xlsx')
    from campagnes import lignes_xlsx as lire_xlsx
    try: L = list(lire_xlsx(b)); out['niches'] = [len(L), L[:8], L[200:203]]
    except Exception as e: out['niches'] = repr(e)
    for q in ('europeennes', 'legislatives', 'regionales', 'departementales'):
        r = json.loads(telecharger('https://www.data.gouv.fr/api/1/datasets/?page_size=30&organization=534fff91a3a7292c64a77f53&q=' + q, essais=2, delai=40)); out[q] = [[d['title'][:120], d['id'], len(d['resources'])] for d in r['data']]
    return out


def lancer(g):
    t = time.time()
    try: S[g.__name__] = g()
    except Exception as e: S[g.__name__] = f'{type(e).__name__} {e}'
    print(g.__name__, round(time.time() - t), 's', file=sys.stderr)


with ThreadPoolExecutor(7) as x: list(x.map(lancer, P))
open('sonde.json', 'w').write('{}'); print(json.dumps(S, ensure_ascii=False, indent=1))
