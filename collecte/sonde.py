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



def dg(q, n=6):
    """Jeux de data.gouv.fr : titre, producteur, dernière mise à jour, fichiers."""
    x = j('https://www.data.gouv.fr/api/1/datasets/?page_size=%d&q=%s' % (n, Q(q)))
    return [[d['title'], (d.get('organization') or {}).get('name'), d['last_update'][:10], d['id'], [[r['title'][:70], r['format'], (r.get('filesize') or 0) // 1000, r['url'][:170]] for r in (d['resources'] if isinstance(d['resources'], list) else [])[:7]]] for d in x['data']]


def bdm(ids, d='1950'):
    b = telecharger('https://bdm.insee.fr/series/sdmx/data/SERIES_BDM/%s?startPeriod=%s' % (ids, d), delai=60).decode(); return re.sub(r'\s+', ' ', b)[:2600]




import html, subprocess
EC = 'https://data.economie.gouv.fr/api/explore/v2.1/catalog/datasets/'


def lu(h):
    f = '/tmp/%d.pdf' % abs(hash(h))
    try:
        b = telecharger(h, essais=1, delai=60)
        if b[:4] == b'%PDF': open(f, 'wb').write(b); return re.sub(r'\s+', ' ', subprocess.run(['pdftotext', f, '-'], capture_output=True, text=True).stdout)[:12000]
        if b[:2] == b'\x1f\x8b': b = gzip.decompress(b)
        t = re.sub(r'(?s)<(script|style|nav|footer|aside)\b.*?</\1>', ' ', texte(b)); return ' | '.join(x for x in (propre(html.unescape(re.sub('<[^>]+>', ' ', x))) for x in re.findall(r'(?s)<(?:p|h1|h2|li)\b[^>]*>(.*?)</(?:p|h1|h2|li)>', t)) if len(x) > 55)[:6500]
    except Exception as e: return repr(e)[:120]


def liens(h, motif):
    """Résultats de la recherche d'un site : adresse et titre."""
    try: t = texte(telecharger(h, essais=1, delai=40))
    except Exception as e: return repr(e)[:100]
    L = [[u, propre(html.unescape(re.sub('<[^>]+>', ' ', x)))[:140]] for u, x in re.findall(r'(?s)<a\b[^>]*href="([^"]+)"[^>]*>(.*?)</a>', t)]
    return [x for x in L if re.search(motif, x[0] + ' ' + x[1], re.I) and len(x[1]) > 25][:7]
from urllib.robotparser import RobotFileParser
ROB = {}
def permis(u):
    h = '/'.join(u.split('/')[:3])
    if h not in ROB:
        p = RobotFileParser()
        try: p.parse(texte(telecharger(h + '/robots.txt', essais=1, delai=30)).splitlines())
        except Exception: p.parse(['User-agent: *', 'Allow: /'])
        ROB[h] = p
    return ROB[h].can_fetch('*', u)


def art(h, n=6500):
    time.sleep(.6)
    try:
        if not permis(h): return 'robots'
        b = telecharger(h, essais=1, delai=60)
        if b'%PDF' in b[:20]: return lu(h)
        if b[:2] == b'\x1f\x8b': b = gzip.decompress(b)
        t = re.sub(r'(?s)<(script|style|nav|footer|aside|svg)\b.*?</\1>', ' ', texte(b)); i = t.find('<h1'); t = t[max(i, 0):]; x = ' | '.join(x for x in (propre(html.unescape(re.sub('<[^>]+>', ' ', x))) for x in re.findall(r'(?s)<(?:p|h1|h2|li|time)\b[^>]*>(.*?)</(?:p|h1|h2|li|time)>', t)) if len(x) > 9)
        d = re.search(r'"datePublished"\s*:\s*"([^"]+)', texte(b)); return (d.group(1) if d else '?') + ' ' + x[:n]
    except Exception as e: return repr(e)[:120]


def wiki(page, motif, n=5, large=700):
    """Paragraphes d'un article qui parlent de l'affaire, avec les adresses citées : sert seulement à trouver les sources à lire."""
    x = j('https://fr.wikipedia.org/w/api.php?action=parse&prop=wikitext&redirects=1&format=json&page=' + Q(page)); t = x['parse']['wikitext']['*']; out = []
    for p in t.split('\n'):
        if re.search(motif, p, re.I) and len(p) > 80:
            u = re.findall(r'(?:url|lire en ligne)\s*=\s*(https?://[^\s|}\]]+)', p) + re.findall(r'\[(https?://[^\s\]]+)', p); s = re.sub(r'<ref[^>]*/>|<ref.*?</ref>', '', p); s = re.sub(r'\{\{[^{}]*\}\}', '', s); out.append([propre(re.sub(r"\[\[(?:[^|\]]*\|)?([^\]]*)\]\]|'''?", r'\1', s))[:large], u[:7]])
    return out[-n:]



@essai
def src():
    U = {'squarcini': ['https://www.yahoo.com/news/france-former-spy-chief-convicted-184412884.html', 'https://www.dawn.com/news/1896545/frances-ex-spy-chief-found-guilty-of-using-govt-money-to-help-luxury-group', 'https://www.scmp.com/news/world/europe/article/3301558/frances-ex-spy-chief-gets-four-years-jail-influence-peddling-trial', 'https://www.francetvinfo.fr/faits-divers/police/l-ex-patron-du-renseignement-interieur-bernard-squarcini-condamne-a-quatre-ans-de-prison-dont-deux-ferme_7116363.html', 'https://www.agence-francaise-anticorruption.gouv.fr/files/files/CJIP%20LVMH.pdf'], 'orpea': ['https://www.publicsenat.fr/actualites/politique/orpea-deux-ex-dirigeants-auditionnes-par-le-senat-totalement-dans-le-deni', 'https://www.letelegramme.fr/france/orpea-une-information-judiciaire-visant-des-actes-de-maltraitance-institutionnelle-6501104.php', 'https://www.lequotidiendumedecin.fr/hopital/orpea-porte-plainte-contre-son-ancien-directeur-general-aux-manettes-lors-du-scandale-des-ehpad'], 'raoult': ['https://www.lequotidiendumedecin.fr/liberal-soins-de-ville/exercice/lordre-des-medecins-alourdit-la-sanction-contre-raoult-interdiction-dexercer-pendant-deux-ans', 'https://www.lequotidiendumedecin.fr/actus-medicales/sante-publique/lihu-du-pr-didier-raoult-epingle-par-lansm-pour-de-graves-manquements-aux-regles-ethiques-de-la', 'https://www.lequotidiendumedecin.fr/liberal-soins-de-ville/justice/ihu-de-didier-raoult-le-gouvernement-annonce-saisir-la-justice', 'https://www.europe1.fr/node/57220', 'https://lessentieldeleco.fr/6442-didier-raoult-icone-antisysteme/'], 'tabarot': ['https://www.europe1.fr/police-justice/le-ministre-des-transports-philippe-tabarot-vise-par-une-enquete-pour-detournement-de-fonds-publics-239455', 'https://www.brut.media/fr/articles/france/politique/le-ministre-des-transports-philippe-tabarot-vise-par-une-enquete-pour-detournement-de-fonds-publics'], 'leggeri': ['https://www.justiceinfo.net/fr?p=159123', 'https://www.letemps.ch/articles/l-ex-patron-de-frontex-desormais-depute-europeen-rn-est-officiellement-sous-investigation-pour-complicite-de-crimes-contre-l-humanite', 'https://www.brut.media/fr/articles/france/justice-faits-divers/un-juge-va-enqueter-sur-l-eurodepute-rn-fabrice-leggeri-pour-complicite-de-crimes-contre-l-humanite'], 'lagardere': ['https://www.brut.media/fr/articles/france/justice-faits-divers/le-president-du-psg-nasser-al-khelaifi-a-nouveau-mis-en-examen-en-france-dans-laffaire-lagardere', 'https://www.bfmtv.com/police-justice/soupconne-d-abus-de-biens-sociaux-arnaud-lagardere-mis-en-examen-et-place-sous-controle-judiciaire_AD-202404291017.html', 'https://www.ladepeche.fr/2024/05/01/voyages-aux-etats-unis-financement-dune-maison-pour-sa-belle-mere-virees-shopping-de-sa-femme-le-luxueux-train-de-vie-darnaud-lagardere-11923441.php', 'https://www.ozap.com/actu/le-pnf-ouvre-une-information-judiciaire-concernant-lagardere/606894', 'https://lessentieldeleco.fr/9693-quelle-est-la-fortune-darnaud-lagardere/'], 'solere': ['https://www.publicsenat.fr/actualites/non-classe/le-depute-lrem-thierry-solere-mis-en-examen-pour-plusieurs-chefs-dont-fraude'], 'vinci': ['https://www.batiweb.com/actualites/justice/chantiers-vinci-au-qatar-un-ex-dirigeant-mis-en-examen-47389', 'https://www.business-humanrights.org/fr/derni%C3%A8res-actualit%C3%A9s/proc%C3%A8s-vinci-travail-forc%C3%A9-au-qatar/', 'https://www.asso-sherpa.org/vinci-au-qatar'], 'wildenstein': ['https://www.europe1.fr/node/9111', 'https://www.actu-juridique.fr/fiscalite/fiscal-finances/une-fraude-fiscale-sur-trois-generations/', 'https://artnewspaper.fr/2024/03/05/les-wildenstein-condamnes-en-appel-pour-fraude-fiscale'], 'letchimy': ['https://www.lagazettefrance.fr/article/le-chef-de-l-executif-martiniquais-serge-letchimy-condamne-a-18-mois-de-prison-avec-sursis-pour-concussion', 'https://outremers360.com/bassin-atlantique-appli/martinique-defendre-mon-honneur-et-mon-integrite-serge-letchimy-fait-appel-de-sa-condamnation-pour-concussion', 'https://rci.fm/martinique/infos/Justice/Retraite-de-Serge-Letchimy-Je-suis-serein-reagit-Didier-Laguerre-apres-lappel-du'], 'berge': ['https://www.europe1.fr/node/964860', 'https://www.lagazettefrance.fr/article/soupcons-de-faux-temoignage-sur-les-creches-non-lieu-en-faveur-d-aurore-berge', 'https://lcp.fr/actualites/creches-le-bureau-de-l-assemblee-saisit-la-justice-a-propos-d-une-accusation-de-faux'], 'boutonnat': ['https://www.europe1.fr/node/965724', 'https://www.europe1.fr/node/14762'], 'flosse': ['https://la1ere.franceinfo.fr/polynesie/affaire-du-studio-pascale-haiti-flosse-condamnee-a-un-an-d-ineligibilite-en-appel-1673415.html', 'https://la1ere.franceinfo.fr/polynesie/tahiti/polynesie-francaise/affaire-du-studio-peines-partiellement-annulees-par-la-cour-de-cassation-pour-gaston-flosse-et-pascale-haiti-1595118.html'], 'lemaire': ['https://www.publicsenat.fr/actualites/politique/financement-de-campagne-une-enquete-ouverte-contre-le-micro-parti-de-bruno-le-maire'], 'lecornu': ['https://rci.fm/deuxiles/infos/Politique/De-nouvelles-revelations-embarrassantes-pour-Sebastien-Lecornu', 'https://www.lnc.nc/article/france/justice/ce-qui-est-reproche-a-sebastien-lecornu', 'https://www.24matins.fr/certains-membres-du-gouvernement-lecornu-ii-deja-sous-le-feu-des-revelations-1396892'], 'apollonia': ['https://www.midilibre.fr/2026/01/15/affaire-apollonia-le-couple-dalesiens-a-la-tete-de-la-plus-grande-escroquerie-immobiliere-en-france-condamne-a-7-ans-de-prison-13163449.php'], 'sterin': ['https://www.franceinfo.fr/enquetes-franceinfo/pierre-edouard-sterin-enquete-sur-le-mecene-de-la-droite-dure_7261986.html', 'https://www.liberation.fr/politique/elections/pierre-edouard-sterin-seche-une-nouvelle-convocation-devant-une-commission-denquete-qui-saisit-le-parquet-20250520_KH4ISA5NARBKFA7XUTLLZJWVXA/'], 'pierre': ['https://emmaus-france.org/presses/abbe-pierre-troisieme-et-dernier-recueil-de-temoignages/', 'https://emmaus-france.org/presses/emmaus-rend-public-de-nouveaux-faits-graves-commis-par-labbe-pierre/', 'https://www.francetvinfo.fr/enquetes-franceinfo/enquete-quand-l-abbe-pierre-menacait-ceux-qui-denoncaient-ses-agissements_6770512.html', 'https://www.la-croix.com/religion/affaire-abbe-pierre-neuf-nouvelles-accusations-de-violences-sexuelles-20250113'], 'cnil': ['https://www.cnil.fr/fr/violation-de-donnees-free-sanction', 'https://www.cnil.fr/fr/sanction-free-2026', 'https://www.cnil.fr/fr/france-travail-sanction', 'https://www.cnil.fr/fr/les-sanctions-prononcees-par-la-cnil'], 'doctolib': ['https://www.autoritedelaconcurrence.fr/fr/decision/relative-des-pratiques-mises-en-oeuvre-dans-le-secteur-de-la-prise-de-rendez-vous-medicaux-en', 'https://www.autoritedelaconcurrence.fr/fr/communiques-de-presse/lautorite-sanctionne-doctolib']}
    def f(k): return {u: art(u, 3600) for u in U[k]}
    with ThreadPoolExecutor(8) as x: return dict(zip(U, x.map(f, U)))


@essai
def wikis():
    P = {'xynthia': ('Tempête Xynthia', 'condamn|tribunal|cour d'), 'rainbow': ('Affaire du Rainbow Warrior', 'indemni|condamn|Mitterrand|Hernu|démission'), 'bisesero': ('Rôle de la France dans le génocide des Tutsi au Rwanda', 'Bisesero|Duclert|non-lieu'), 'hormone': ('Affaire de l’hormone de croissance en France', 'condamn|mis en examen|mise en examen|relax|non-lieu|information judiciaire|classée? sans suite|cassation|PNF|parquet|plainte|amende'), 'nucl': ('Essais nucléaires français', 'Polynésie.*(commission|indemnis|Civen|rapport)'), 'castel': ('Groupe Castel', 'condamn|mis en examen|mise en examen|relax|non-lieu|information judiciaire|classée? sans suite|cassation|PNF|parquet|plainte|amende|Centrafri'), 'rafale': ('Dassault Rafale', 'Inde.*(corruption|enqu|juge|PNF)'), 'mam': ('Michèle Alliot-Marie', 'condamn|mis en examen|mise en examen|relax|non-lieu|information judiciaire|classée? sans suite|cassation|PNF|parquet|plainte|amende'), 'kering': ('Kering', 'fisc|PNF|parquet|enqu'), 'lactalis': ('Lactalis', 'fisc|PNF|parquet national|optimisation'), 'auchan': ('Auchan', 'condamn|mis en examen|mise en examen|relax|non-lieu|information judiciaire|classée? sans suite|cassation|PNF|parquet|plainte|amende'), 'bnp': ('BNP Paribas', 'Soudan|Rwanda|Helvet'), 'casino': ('Groupe Casino', 'Amazon|déforest|vigilance'), 'babilou': ('People & Baby', 'condamn|mis en examen|mise en examen|relax|non-lieu|information judiciaire|classée? sans suite|cassation|PNF|parquet|plainte|amende|bébé|Lyon'), 'pericles': ('Projet Périclès', 'commission|parquet|Mairies|million'), 'free': ('Free (entreprise)', 'CNIL|fuite|violation'), 'ft': ('France Travail', 'CNIL|fuite|violation'), 'taib': ('Azzédine Taïbi', 'condamn|mis en examen|mise en examen|relax|non-lieu|information judiciaire|classée? sans suite|cassation|PNF|parquet|plainte|amende'), 'elf2': ('Affaire Elf', 'Le Floch|Dumas|relax|ans de prison'), 'mariani': ('Association Dialogue franco-russe', 'condamn|mis en examen|mise en examen|relax|non-lieu|information judiciaire|classée? sans suite|cassation|PNF|parquet|plainte|amende'), 'bourlanges': ('Marc-Philippe Daubresse', 'condamn|mis en examen|mise en examen|relax|non-lieu|information judiciaire|classée? sans suite|cassation|PNF|parquet|plainte|amende'), 'solere2': ('Affaire Solère', 'condamn|mis en examen|mise en examen|relax|non-lieu|information judiciaire|classée? sans suite|cassation|PNF|parquet|plainte|amende'), 'rugy2': ('Affaire de Rugy', 'diffam|débout|rapport|Conseil'), 'kohl': ('Affaire des sondages de l’Ifop', 'condamn|mis en examen|mise en examen|relax|non-lieu|information judiciaire|classée? sans suite|cassation|PNF|parquet|plainte|amende'), 'castera': ('Amélie Oudéa-Castéra', 'CJR|Cour de justice'), 'vlac': ('Fondation des femmes', 'condamn|mis en examen|mise en examen|relax|non-lieu|information judiciaire|classée? sans suite|cassation|PNF|parquet|plainte|amende'), 'taiwan2': ('Affaire des frégates de Taïwan', '2010|2011|630|arbitra|non-lieu'), 'bretigny': ('Accident ferroviaire de Brétigny-sur-Orge', '300 000|appel|2022'), 'millas': ('Accident de Millas', 'cour d'), 'azf': ("Explosion de l'usine AZF de Toulouse", '2017|2019|Cour de cassation|morts')}
    with ThreadPoolExecutor(5) as x: return dict(zip(P, x.map(lambda v: tenter({'x': lambda: wiki(*v, 3, 450)})['x'], P.values())))


@essai
def pnf():
    o = {}
    B = 'https://www.tribunal-de-paris.justice.fr'
    for u in (B + '/75/communiques-de-presse-0', B + '/75/communiques-de-presse-0?page=1', B + '/75/communiques-de-presse', 'https://www.cnil.fr/fr/les-sanctions-prononcees-par-la-cnil', 'https://www.cnil.fr/fr/actualites'):
        try:
            t = texte(telecharger(u, essais=1, delai=60)); o[u] = [[h, propre(html.unescape(re.sub('<[^>]+>', ' ', x)))[:150]] for h, x in re.findall(r'(?s)<a\b[^>]*href="([^"]+)"[^>]*>(.*?)</a>', t) if re.search(r'\.pdf|/fr/[a-z0-9-]*(sanction|amende|violation|free|travail)', h, re.I)][:70]
        except Exception as e: o[u] = repr(e)[:90]
    return o


def lancer(g):
    t = time.time()
    try: S[g.__name__] = g()
    except Exception as e:
        import traceback; S[g.__name__] = f'{type(e).__name__} {e}' + traceback.format_exc()[-900:]
    print(g.__name__, round(time.time() - t), 's', file=sys.stderr); S[g.__name__ + '_s'] = round(time.time() - t)


with ThreadPoolExecutor(7) as x: list(x.map(lancer, P))
open('sonde.json', 'w').write('{}'); print(json.dumps(S, ensure_ascii=False, indent=1, default=str))
#
# envoi 129 1798396182
