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



NON = 'lemonde.fr|lefigaro.fr|mediapart.fr|liberation.fr|archive|wikipedia|youtube|google|leparisien.fr|doi.org|twitter|x.com|facebook'
@essai
def refs():
    P = {'azf': ("Explosion de l'usine AZF de Toulouse", 'cassation|condamn|définiti|procès|2019'), 'bretigny': ('Accident ferroviaire de Brétigny-sur-Orge', 'condamn|coupable|appel|amende|jugement'), 'xynthia': ('Tempête Xynthia', 'condamn|procès|appel|Marratier|La Faute|prison|cassation'), 'rainbow': ('Affaire du Rainbow Warrior', 'Rainbow|Mitterrand|Greenpeace|DGSE'), 'elf': ('Affaire Elf', 'Elf|Dumas|Prigent|Sirven'), 'taiwan': ('Affaire des frégates de Taïwan', 'fr[ée]gate|Taïwan|Taiwan|Thales'), 'helvet': ('Affaire Helvet Immo', 'Helvet|BNP'), 'helvet2': ('BNP Paribas Personal Finance', 'Helvet|condamn'), 'castel': ('Groupe Castel', 'Centrafri|milice|crimes|PNAT|antiterror'), 'mam': ('Michèle Alliot-Marie', 'prise ill|condamn|appel|relax'), 'solere': ('Thierry Solère', 'jug|proc|renvo|tribunal|examen'), 'squarcini': ('Bernard Squarcini', 'LVMH|condamn|appel|Ruffin'), 'kerbrat': ('Andy Kerbrat', 'Kerbrat'), 'lecornu': ('Sébastien Lecornu', 'Narcy|enquête|favorit|PNF|classé'), 'ubisoft': ('Ubisoft', 'harc|condamn|proc[èe]s'), 'apollonia': ('Affaire Apollonia', 'Apollonia'), 'wild': ('Guy Wildenstein', 'fraude|cassation|condamn|fisc'), 'rugy': ('François de Rugy', 'homard|dîner|Mediapart|diffam|rembours'), 'pierre': ('Abbé Pierre', 'témoignage|réparation|accus|indemnis|commission'), 'raoult': ('Didier Raoult', 'interdi|Conseil|rétract|enquête|essai|justice'), 'sterin': ('Projet Périclès', 'Périclès|Stérin'), 'ppb': ('People & Baby', 'People|crèche'), 'orpea': ('Emeis', 'Orpea|Emeis|Fossoyeurs'), 'doctolib': ('Doctolib', 'concurrence|amende|abus'), 'ft': ('France Travail', 'CNIL|Cnil|fuite|pirat'), 'lactalis': ('Lactalis', 'fisc|fraude|PNF|impôt'), 'vinci': ('Vinci (entreprise)', 'Qatar|travail forcé'), 'androcur': ('Acétate de cyprotérone', 'Androcur|méningiome|condamn|justice'), 'bisesero': ('Opération Turquoise', 'Bisesero|non-lieu|plainte|justice'), 'montblanc': ('Tunnel du Mont-Blanc', 'condamn|procès|incendie'), 'auchan': ('Auchan', 'Rana|Ouïghour|plainte|condamn|fraude'), 'casino': ('Groupe Casino', 'Amazon|déforest'), 'nucl': ('Essais nucléaires français', 'indemnis|Civen|commission|Polynésie|reconnaiss'), 'boeing': ('Vol EgyptAir 804', 'non-lieu|enquête'), 'pastel': ("Affaire de l'hormone de croissance", 'hormone'), 'letchimy': ('Serge Letchimy', 'condamn|retraite|appel'), 'lelay': ('Affaire Pérol', 'Pérol'), 'fff': ('Noël Le Graët', 'classé|démission|rapport'), 'ina': ("Affaire des écoutes de l'Élysée", 'écoutes|condamn'), 'cresson': ('Édith Cresson', 'condamn|Cour'), 'karachi2': ('Affaire des sous-marins malaisiens', 'sous-marin|Malaisie|non-lieu|examen'), 'brasil': ('Affaire Alstom', 'Alstom')}
    def f(v):
        page, motif = v
        try: t = j('https://fr.wikipedia.org/w/api.php?action=parse&prop=wikitext&redirects=1&format=json&page=' + Q(page))['parse']['wikitext']['*']
        except Exception as e: return repr(e)[:60]
        R = []
        for r in re.findall(r'\{\{\s*(?:lien web|article|lien brisé|ouvrage|cite web|lien vidéo|communiqué)[^{}]*(?:\{\{[^{}]*\}\}[^{}]*)*\}\}', t, re.I):
            u = re.search(r'(?:url|lire en ligne|url texte)\s*=\s*(https?://[^\s|}]+)', r); ti = re.search(r'titre\s*=\s*([^|}]+)', r); d = re.search(r'(?:date|année|en ligne le)\s*=\s*([^|}]+)', r)
            if u and ti and re.search(motif, ti.group(1), re.I) and not re.search(NON, u.group(1)): R.append([ti.group(1).strip()[:120], u.group(1).replace('http://', 'https://'), (d.group(1).strip() if d else '')[:20]])
        an = lambda x: max([int(y) for y in re.findall(r'(?:19|20)\d\d', x[2] + ' ' + x[1])] or [0])
        R = sorted({x[1]: x for x in R}.values(), key=an, reverse=True); o = {'liste': [x[0][:80] + ' @ ' + x[1][:120] for x in R[:12]], 'lus': {}}
        for x in R[:9]:
            a = art(x[1], 2900)
            if len(a) > 700: o['lus'][x[1]] = a
            if len(o['lus']) >= 4: break
        return o
    with ThreadPoolExecutor(8) as x: return dict(zip(P, x.map(f, P.values())))


@essai
def plus():
    U = ['https://thesentry.org/reports/cultivating-atrocity/', 'https://www.asso-sherpa.org/vinci-au-qatar-victoire-et-etape-decisive-pour-les-anciens-travailleurs', 'https://www.boursorama.com/actualite-economique/actualites/deux-anciens-dirigeants-d-orpea-places-en-detention-provisoire-9825f1bab9f23ce0e2cd8f34f368f035', 'https://www.politis.fr/articles/2026/03/fabrice-leggeri-lex-directeur-de-frontex-poursuivi/', 'https://www.24matins.fr/certains-membres-du-gouvernement-lecornu-ii-deja-sous-le-feu-des-revelations-1396892', 'https://www.labase-lextenso.fr/gazette-du-palais/2026-n12/le-droit-a-reparation-de-l-etat-en-matiere-de-delit-de-blanchiment-de-fraude-fiscale-de-l-art-du-non-chiffrement-GPL489g1', 'https://www.europe1.fr/node/239079', 'https://www.lnc.nc/article/nouvelle-caledonie/france/justice/soupcons-de-prise-illegale-d-interets-le-ministre-sebastien-lecornu-interroge-par-les-enqueteurs', 'https://www.yahoo.com/lifestyle/paris-court-rebuffs-appeal-lvmh-171121518.html', 'https://www.wealthmanagement.com/high-net-worth/wildenstein-family-once-again-faces-fraud-and-money-laundering-charges']
    with ThreadPoolExecutor(6) as x: return dict(zip(U, x.map(lambda u: art(u, 5200), U)))


def lancer(g):
    t = time.time()
    try: S[g.__name__] = g()
    except Exception as e:
        import traceback; S[g.__name__] = f'{type(e).__name__} {e}' + traceback.format_exc()[-900:]
    print(g.__name__, round(time.time() - t), 's', file=sys.stderr); S[g.__name__ + '_s'] = round(time.time() - t)


with ThreadPoolExecutor(7) as x: list(x.map(lancer, P))
open('sonde.json', 'w').write('{}'); print(json.dumps(S, ensure_ascii=False, indent=1, default=str))
#
# envoi 131 1798396507
