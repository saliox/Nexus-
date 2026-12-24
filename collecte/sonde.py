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


PAGES = '''lafarge-cp|https://www.tribunal-de-paris.justice.fr/sites/default/files/2026-04/CP2026.04.13%2016e%20chb.pdf
lafarge-cdj|https://www.leclubdesjuristes.com/societe/pourquoi-lafarge-a-ete-condamne-pour-financement-du-terrorisme-15429/
lafarge-ji|https://www.justiceinfo.net/fr/157837-verdict-implacable-cimentier-lafarge.html
lafarge-bat|https://www.batiweb.com/actualites/justice/lafarge-reconnu-coupable-de-financement-du-terrorisme-en-syrie-48588
ft-cdj|https://www.leclubdesjuristes.com/societe/affaire-france-telecom-le-harcelement-moral-institutionnel-une-realite-penalement-sanctionnee-9122/
ft-bercy|https://www.economie.gouv.fr/node/3232917
ft-cass|https://www.courdecassation.fr/toutes-les-actualites/2025/01/21/harcelement-moral-institutionnel
rio-ca|https://www.cours-appel.justice.fr/sites/default/files/2026-05/20260521%20Rio%20Paris%20Notions%20cl%C3%A9s.pdf
rio-airbus|https://www.airbus.com/en/newsroom/press-releases/2026-05-af447-flight-airbus-to-lodge-appeal-with-the-court-of-cassation-following-paris-court-of-appeal
rio-em|https://www.economiematin.fr/vol-rio-paris-airbus-air
diesel-cdj|https://www.leclubdesjuristes.com/en-bref/dieselgate-renault-renvoye-devant-le-tribunal-correctionnel-de-paris-17159/
diesel-fca|https://journalauto.com/constructeurs/dieselgate-ex-fca-renvoye-en-correctionnelle-en-france/
diesel-vw|https://journalauto.com/constructeurs/dieselgate-volkswagen-conteste-la-procedure-penale-francaise/
lactalis-lfa|https://www.lafranceagricole.fr/lactalis/article/837448/lactalis-mis-en-examen-apres-le-scandale-du-lait-contamine
lactalis-e1|https://www.europe1.fr/node/54322
lactalis-qdm|https://www.lequotidiendumedecin.fr/archives/affaire-lactalis-lenquete-transmise-un-juge-dinstruction
lactalis-eurofins|https://www.reussir.fr/lesmarches/salmonelles-craon-lactalis-assigne-eurofins
chlor-cdj|https://www.leclubdesjuristes.com/en-bref/affaire-du-chlordecone-la-cour-dappel-de-paris-confirme-le-non-lieu-16523/
chlor-seban|https://www.seban-associes.avocat.fr/nouvelle-decision-dans-laffaire-du-chlordecone-confirmation-du-non-lieu-par-la-cour-dappel-de-paris/
chlor-rep|https://reporterre.net/Scandale-du-chlordecone-Nous-faisons-face-a-un-Etat-tricheur-empoisonneur-et-criminel
chlor-rci|https://rci.fm/node/5584003
chlor-ps|https://www.publicsenat.fr/actualites/societe/non-lieu-dans-l-enquete-sur-le-chlordecone-cela-va-faire-monter-la-defiance-envers
bollore-cdj|https://www.leclubdesjuristes.com/justice/affaire-bollore-au-togo-le-proces-pour-corruption-dagent-public-etranger-arrive-a-bon-port-18572/
bollore-occrp|https://www.occrp.org/en/news/french-prosecutors-seek-four-year-suspended-sentence-for-vincent-bollore-in-bribery-trial
bollore-dh|https://www.dhnet.be/dernieres-depeches/2026/12/07/rattrape-par-ses-affaires-africaines-vincent-bollore-juge-pour-corruption-W5UREZNQMJFO5KD3ZGQMVVGTCM/
bollore-dh2|https://www.dhnet.be/dernieres-depeches/2026/12/14/juge-pour-corruption-bollore-defend-le-recrutement-dun-frere-du-president-togolais-4LR25K3YOJGK7MB5VYIJOVNPZQ/
rn-dh|https://www.dhnet.be/dernieres-depeches/2026/12/04/enquete-sur-les-campagnes-du-rn-deux-anciens-proches-de-marine-le-pen-mis-en-examen-F2HPOZXGQ5FFTAVDV5FK2TZUVY/
rn-sud|https://www.sudradio.fr/societe/enquete-sur-les-campagnes-electorales-du-rn-loustau-poursuivi-chatillon-aussi-presente-a-la-justice
rn-ps|https://www.publicsenat.fr/actualites/politique/perquisitions-au-rn-que-dit-la-loi-sur-les-prets-de-personnes-privees-aux-partis-politiques
rn-pj|https://lepetitjournal.com/fil-afp/le-rn-perquisitionne-dans-une-enquete-sur-le-financement-de-ses-campagnes-electorales-418194
rn-fuites|https://www.sudradio.fr/societe/le-rn-au-coeur-dune-nouvelle-enquete-autour-de-fuites-impliquant-un-prefet
cayeux-gz|https://www.lagazettefrance.fr/article/l-ex-ministre-caroline-cayeux-condamnee-pour-fraude-fiscale
cayeux-eco|https://econostrum.info/?p=135756
cayeux-ps|https://www.publicsenat.fr/article/politique/patrimoine-de-caroline-cayeux-la-haute-autorite-saisit-le-procureur-de-la
cayeux-mv|https://www.moneyvox.fr/actu/92071/patrimoine-ex-ministre-cayeux-visee-par-une-enquete
cayeux-pol|https://www.politis.fr/articles/2026/05/lex-ministre-caroline-cayeux-epinglee-pour-fraude-fiscale/
benguigui|https://www.publicsenat.fr/actualites/politique/declaration-de-patrimoine-yamina-benguigui-definitivement-condamnee-80064
lagarde-e1|https://www.europe1.fr/node/73896
marsaud|https://www.publicsenat.fr/article/politique/l-ex-depute-alain-marsaud-condamne-pour-l-emploi-fictif-de-sa-fille-136447
balkany-cdj|https://www.leclubdesjuristes.com/en-bref/patrick-balkany-condamne-a-de-la-prison-ferme-pour-detournement-de-fonds-publics-16071/
balkany-blick|https://www.blick.ch/fr/monde/france/france-prison-ferme-pour-balkany-sans-mandat-de-depot-id21984731.html
amiante-qdm|https://www.lequotidiendumedecin.fr/sante-societe/democratie-sanitaire/amiante-non-lieu-definitif-dans-le-dossier-eternit
amiante-gz|https://www.lagazettefrance.fr/article/amiante-sur-le-campus-parisien-de-jussieu-la-cour-de-cassation-valide-definitivement-le-non-lieu
amiante-an|https://www.assemblee-nationale.fr/dyn/17/questions/QANR5L17QE926.pdf
amiante-cp|https://journals.openedition.org/champpenal/12794
buitoni-lt|https://www.letemps.ch/economie/nestle-france-annonce-sa-mise-en-examen-dans-l-enquete-sur-le-scandale-des-pizzas-buitoni
buitoni-abc|https://www.abcbourse.com/marches/scandale-des-pizzas-contaminees-nestle-france-mis-en-examen_636265
buitoni-fsn|https://www.foodsafetynews.com/2024/07/nestle-france-faces-charges-in-buitoni-case/
benalla-ps|https://www.publicsenat.fr/actualites/institutions/alexandre-benalla-condamne-en-appel-3-ans-de-prison-dont-1-an-ferme
benalla-mdd|https://www.lemondedudroit.fr/judiciaire/326-droit-penal/93634-affaire-benalla-confirmation-des-condamnations-penales-pour-les-violences-du-1er-mai-2018.html
benalla-ps2|https://www.publicsenat.fr/actualites/politique/affaire-benalla-l-ancien-charge-de-mission-de-l-elysee-condamne-a-trois-ans-de
benalla-e1|https://www.europe1.fr/node/14736'''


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


def lancer(g):
    t = time.time()
    try: S[g.__name__] = g()
    except Exception as e: S[g.__name__] = f'{type(e).__name__} {e}'
    print(g.__name__, round(time.time() - t), 's', file=sys.stderr)


with ThreadPoolExecutor(7) as x: list(x.map(lancer, P))
open('sonde.json', 'w').write('{}'); print(json.dumps(S, ensure_ascii=False, indent=1))
