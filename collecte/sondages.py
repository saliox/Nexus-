"""Commission des sondages : notices depuis 2016, commanditaire, questions, candidats testés, sans-opinion."""
import concurrent.futures, html, re, shutil, subprocess, tempfile
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from commun import MOIS, Recolte, norm, propre, slug, telecharger, texte

BASE = 'https://www.commission-des-sondages.fr'
SOURCE = {'titre': 'Notices des sondages électoraux', 'editeur': 'Commission des sondages', 'licence': 'Documents publics, citation de la source', 'url': BASE + '/notices/', 'frequence': 'quotidienne, sauf veille et jour de scrutin'}
VERSION, PAR_PASSAGE = 3, 400
# Veille et jour de chaque tour, du samedi 0 h au dimanche 20 h (loi du 19 juillet 1977)
SILENCES = [('2027-04-10T00:00', '2027-04-11T20:00'), ('2027-04-24T00:00', '2027-04-25T20:00')]
INSTITUTS = [('Toluna Harris Interactive', r'toluna harris interactive|toluna harris|harris interactive|harris|\bhi\b|\bphi\b'), ('Ipsos BVA', r'ipsos bva'), ('Ipsos', r'ipsos'), ('BVA', r'\bbva\b'), ('Ifop', r'\bifop\b'), ('Elabe', r'\belabe\b'), ('Verian', r'\bverian\b'),
             ('Kantar', r'kantar(?: public| sofres)?|tns sofres|sofres|\bksp?\b'), ('OpinionWay', r'opinion ?way|\bow\b'), ('Odoxa', r'\bodoxa\b'), ('Cluster17', r'cluster ?17'), ('CSA', r'\bcsa\b'), ('YouGov', r'you ?gov'), ('Viavoice', r'viavoice'), ('PollingVox', r'polling ?vox'),
             ('Le Terrain', r'le terrain'), ('Flashs', r'\bflashs\b'), ('MIS Group', r'mis group'), ('Qomon', r'qomon'), ('IDDEM', r'\biddem\b'), ('Qualistat', r'qualistat'), ('Louis Harris', r'louis harris')]
THEMES = [('Présidentielle', r'^(pres|p|p\.|phi)\b'), ('Municipales', r'^mun'), ('Législatives', r'^leg'), ('Européennes', r'^eur'), ('Régionales', r'^reg'), ('Départementales', r'^dep'), ('Sénatoriales', r'^sen'), ('Référendum', r'^ref')]
NOMS = """Nathalie Arthaud|Philippe Poutou|Jean-Luc Mélenchon|Fabien Roussel|François Ruffin|Clémentine Autain|Marine Tondelier|Yannick Jadot|Sandrine Rousseau|Anne Hidalgo|Raphaël Glucksmann|Olivier Faure|Bernard Cazeneuve|François Hollande|Boris Vallaud|Carole Delga|Jérôme Guedj|Karim Bouamrane|Christiane Taubira|Arnaud Montebourg
Benoît Hamon|Manuel Valls|Emmanuel Macron|Édouard Philippe|Gabriel Attal|Gérald Darmanin|Sébastien Lecornu|Élisabeth Borne|François Bayrou|Dominique de Villepin|Bruno Le Maire|Yaël Braun-Pivet|Jean Lassalle|Valérie Pécresse|Xavier Bertrand|Laurent Wauquiez|Bruno Retailleau|David Lisnard|Jean-François Copé|Michel Barnier|Rachida Dati|François Fillon|Alain Juppé|Nicolas Sarkozy
Éric Ciotti|Nicolas Dupont-Aignan|Marine Le Pen|Jordan Bardella|Marion Maréchal|Sarah Knafo|Éric Zemmour|François Asselineau|Florian Philippot|Jacques Cheminade|Natacha Polony|Michel Onfray|Cyril Hanouna|Teddy Riner|Juan Branco|Hélène Thouy|Rama Yade|Ségolène Royal|Mathilde Panot|Manuel Bompard|Rima Hassan|Bernard Arnault|Patrick Sébastien|Pierre de Villiers|Anasse Kazib|Selma Labib|Delphine Batho|Philippe de Villiers""".replace('\n', '|').split('|')
CLES = {norm(n): n for n in NOMS}
MOTIF_NOMS = re.compile(r'\b(' + '|'.join(sorted((re.escape(k) for k in CLES), key=len, reverse=True)) + r')\b')
SANS_AVIS = re.compile(r"ne se prononcent? pas|ne se pronon[cç]ant pas|\bnsp\b|sans opinion|n['’]ont pas exprim|n['’]ayant pas exprim|ne sai[st] pas|sans r[ée]ponse|n['’]expriment? pas d['’]intention", re.I)
VOTE = re.compile(r"voteriez|chances? que vous votiez|irait votre (?:pr[ée]f[ée]rence|vote)|auriez-vous le plus de chances|intention de vote|quel(?:le)? candidat", re.I)

# fin de la liste des candidats dans une notice : ce qui suit parle d'autre chose
FIN_LISTE = re.compile(r"\babstention\b|\bblancs? (?:ou|et|,) ?nuls?\b|\bblanc,|\bhypoth[èe]se\b|\bn['’]expriment? aucune|\bn['’]ont pas exprim", re.I)
# personnes qui ne répondent pas à une question de vote : en nombre (« Nsp N=252 ») ou en pourcentage
MUETS_N = re.compile(r"\b(?:nsp|ne se prononcent? pas|ne sait pas)\s*\(?n\s*=\s*(\d[\d ]{0,5})", re.I)
MUETS_P = re.compile(r"(?<!\+ )\b(?:nsp|ne se prononcent? pas|ne sait pas|n['’]expriment? aucune intention de vote)\s*[:=]?\s*(\d{1,2}(?:[.,]\d)?)(?![\d ]*\d)\s*%?", re.I)
SECOND = re.compile(r"\b(?:second|2nd|2e|2ème|deuxi[èe]me) tour\b|\bT2\b", re.I)
AUTRE_VOTE = re.compile(r"\bprimaire\b|remporter|gagner|\bselon vous\b|\bsouhait", re.I)  # primaire ou pronostic : pas une intention de vote à l'élection
SANS_CASE = re.compile(r"demande du commanditaire[^.]{0,60}n['’]avons pas propos|n['’]a pas été proposé[^.]{0,40}demande du commanditaire", re.I)
ENTETE = re.compile(r"[ÉEé]chantillon|M[ée]thod|Mode|Notice|Nombre|Dates?|Organisme|Terrain|Enqu|Base|Le rapport", re.I)
ARRET = re.compile(r"\s+(?:aupr[èe]s|r[ée]alis|publi|diffus|dans le cadre|sur l|du \d|[-–—|(])|[.;:•▪●©«»]")


def commanditaires(t):
    """Tous les commanditaires écrits dans la notice : rubrique dédiée, sinon « étude réalisée par X pour A, B et C »."""
    if m := re.search(r"commanditaires?\s*(?:\(s\))?(?:\s+du\s+sondage)?\s*:?[ \t]*\n\s*(?:[▪•-]\s*)?([^\n]{2,160})(?:\n([^\n]{2,40}))?", t, re.I): a, b = m[1], m[2]
    elif m := re.search(r"(?:[Ee]nqu[êe]te|[ÉEé]tude|[Ss]ondage|[Bb]arom[èe]tre)[^.\n]{0,80}?\bpour (?:le compte d[eu] )?(?=[A-ZÀÉl])([^\n]{2,140})(?:\n([^\n]{2,40}))?", t): a, b = m[1], m[2]
    else: return None
    if b and not ENTETE.match(b) and not ARRET.search(a) and (re.search(r"(?:,|/|\bet|\b(?:Le|La|Les|Sud|Paris|France|Valeurs|Public))$", a.strip()) or b[0].islower()): a += ' ' + b
    a = propre(ARRET.split(a, maxsplit=1)[0]).strip(' ,-–')
    return a if 1 < len(a) < 120 and not re.match(r"(?:nombre|date|organisme|nom)\b", a, re.I) else None


def silence(quand=None):
    t = (quand or datetime.now(ZoneInfo('Europe/Paris'))).strftime('%Y-%m-%dT%H:%M')
    return any(a <= t < b for a, b in SILENCES)


def etiquette(brut, annee, mois):
    """« 10443 Pres Baromètre image RN VERIAN Le Monde 18 décembre » -> champs."""
    t = propre(html.unescape(brut)).replace('\\', '')
    m = re.match(r'(\d{3,5})\s*[-–.]?\s*(.*)', t)
    num, reste = (m[1], m[2]) if m else (None, t)
    jour = None
    if m := re.search(r"\s(\d{1,2})(?:er)?\s+(\w+)\.?(?:\s+20\d\d)?\s*$", reste):
        mm = next((i for n, i in MOIS.items() if norm(n)[:4] == norm(m[2])[:4] or norm(n).startswith(norm(m[2])) and len(m[2]) > 2), None)
        if mm: jour, reste = f'{annee}-{mm:02d}-{int(m[1]):02d}', reste[:m.start()]
    theme = next((n for n, r in THEMES if re.search(r, norm(reste))), 'Autre')
    reste = re.sub(r'^(?:pres|mun|legs?|eur|reg|dep|sen|ref|tbd|p)\b[ .:-]*', '', reste, flags=re.I)
    institut, commande, objet = None, None, reste
    for n, r in INSTITUTS:
        if m := re.search(r, reste, re.I):
            institut, objet, commande = n, reste[:m.start()].strip(' -–,'), re.sub(r'\b(v\d+|vague \d+|-?\d+)$', '', reste[m.end():].strip(' -–,()'), flags=re.I).strip(' -–,')
            break
    return {'num': num, 'date': jour or f'{annee}-{mois:02d}', 'theme': theme, 'institut': institut, 'commande': commande or None, 'objet': objet or None, 'titre': t}


def analyser(t):
    """Extrait les questions et, pour chacune, les personnes citées jusqu'à la suivante."""
    t = re.sub(r'[•▪●◦■□\u2022\uf0b7\uf0a7]', '\n• ', t)
    blocs, courant = [], []
    for l in [x.strip() for x in t.splitlines()]:
        if not l or l.startswith('• '):
            if courant: blocs.append(' '.join(courant)); courant = []
            if l: blocs.append(l)
        else: courant.append(l)
    if courant: blocs.append(' '.join(courant))
    brutes = []
    for i, b in enumerate(blocs):
        for m in re.finditer(r"(?:^|(?<=[.!?:»)] ))((?:Hypoth[èe]se|Sc[ée]nario)[^?]{0,60}?)?([A-ZÀÉÊÎÔÇ«][^?]{22,420}\?)\s*(\([^)]{3,60}\))?", b):
            q = propre(' '.join(x for x in (m[1], m[2], m[3]) if x))
            if len(re.findall(r'[A-Za-zÀ-ÿ]{3,}', q)) >= 5 and not re.search(r'veuillez pr[ée]ciser|marge d.erreur|©', q, re.I): brutes.append([i, q])
    Q, vus, H = [], {}, {}
    for k, (i, q) in enumerate(brutes):
        fin = brutes[k + 1][0] if k + 1 < len(brutes) else min(len(blocs), i + 60)
        brut = ' | '.join(blocs[i:max(fin, i + 1)])[:6000]
        lire = lambda x: list(dict.fromkeys(CLES[n] for n in MOTIF_NOMS.findall(norm(x))))
        noms, vote, tour2 = lire(brut), bool(VOTE.search(q)) and not AUTRE_VOTE.search(q), bool(SECOND.search(q))
        if vote and (c := next((m.start() for m in FIN_LISTE.finditer(brut) if len(lire(brut[:m.start()])) > 1), None)): noms = lire(brut[:c])
        cle = norm(q)
        if vote and 1 < len(noms) < 26:  # une même question revient pour chaque hypothèse : c'est la liste des noms qui les distingue
            plat = brut.replace(' | ', ' '); f, m = frozenset(noms), MUETS_N.search(plat); m2 = None if m else MUETS_P.search(plat); muets = [int(m[1].replace(' ', '')), 'n'] if m else [float(m2[1].replace(',', '.')), '%'] if m2 and float(m2[1].replace(',', '.')) else None
            if tour2 and len(noms) > 2: noms, f = noms[:0], None  # deux duels lus d'un bloc : on ne sait plus qui affronte qui
            if f in H:
                if muets and not H[f][3]: H[f][3] = muets
                continue
            x = [q, noms, 2 if tour2 and f else 1 if len(noms) > 2 else 0, muets]  # 1 : premier tour ; 2 : duel de second tour
            if f: H[f] = x
            elif cle in vus: continue
            Q.append(x); vus.setdefault(cle, x); continue
        if cle in vus:
            if len(noms) > len(vus[cle][1]) and len(noms) < 26: vus[cle][1] = noms
            continue
        vus[cle] = [q, noms if 2 <= len(noms) < 26 else [], 0, None]
        Q.append(vus[cle])
    for f in (1, 2):  # la part sans réponse n'est gardée que si elle est lue pour toutes les hypothèses du même tour
        V = [x for x in Q if x[2] == f]
        if any(not x[3] for x in V):
            for x in V: x[3] = None
    n = re.search(r"(?:[ée]chantillon|interrog|aupr[èe]s)[^.\d]{0,80}(\d[\d\s\u202f\xa0.]{2,6})\s*(?:personnes|individus|fran[cç]ais|inscrits|[ée]lecteurs|interview)", t, re.I) or re.search(r"\b(\d[\d\s\u202f\xa0]{2,6})\s*personnes", t)
    ech = int(re.sub(r'\D', '', n[1])) if n else None
    terrain = re.search(r"\b[Dd]u (\d{1,2}(?:er)?(?: \w+)?(?: 20\d\d)? au \d{1,2}(?:er)? \w+ 20\d\d)", t)
    avis = SANS_AVIS.findall(t)
    return {'questions': [[q[:600], n, v, *([m] if m else [])] for q, n, v, m in Q[:45]], 'n': ech if ech and 200 <= ech <= 60000 else None, 'terrain': terrain[1] if terrain else None, 'sans_avis': len(avis), 'pour': commanditaires(t), 'sans_case': len(SANS_CASE.findall(re.sub(r'\s+', ' ', t))), 'signes': len(t)}


def lire_pdf(url):
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / 'n.pdf'
        p.write_bytes(telecharger(url, essais=2, delai=90))
        s = subprocess.run(['pdftotext', '-enc', 'UTF-8', str(p), '-'], capture_output=True, timeout=60)
        return s.stdout.decode('utf-8', 'replace')


def collecter(cache=None):
    if silence():
        raise RuntimeError('Silence électoral : aucun ajout de sondage la veille et le jour du scrutin')
    r, cache, S = Recolte(), dict(cache or {}), {}
    for a in range(2016, datetime.now().year + 1):
        page = texte(telecharger(f'{BASE}/notices/year/{a}' if a != datetime.now().year else f'{BASE}/notices/'))
        mois = 1
        for m in re.finditer(r'notices-mois-titre"[^>]*>([^<]+)<|<a href="/medias/fichiers/add/(\d+)"[^>]*>(.*?)</a>', page, re.S):
            if m[1]:
                mois = next((i for n, i in MOIS.items() if norm(n) == norm(m[1]).split(' ')[0]), mois)
            else:
                S[m[2]] = {**etiquette(m[3], a, mois), 'url': f'{BASE}/medias/fichiers/add/{m[2]}'}
    if len(S) < 1000:
        raise ValueError(f'Volume anormal : {len(S)} notices')
    if shutil.which('pdftotext'):
        faire = [i for i in sorted(S, key=int, reverse=True) if cache.get(i, {}).get('v') != VERSION][:PAR_PASSAGE]
        def un(i):
            try: return i, {**analyser(lire_pdf(S[i]['url'])), 'v': VERSION}
            except Exception as e: return i, {'v': VERSION, 'erreur': type(e).__name__}
        with concurrent.futures.ThreadPoolExecutor(6) as p:
            cache.update(p.map(un, faire))
    lus = sum(1 for i in S if cache.get(i, {}).get('questions'))
    r.annexes.update(cache=cache, sondages={i: {**s, **{k: v for k, v in cache.get(i, {}).items() if k != 'v'}} for i, s in S.items()})
    r.notes.append(f'{len(S)} notices recensées, questions extraites pour {lus}. La lecture automatique avance de {PAR_PASSAGE} notices par jour.')
    return r
