"""Votes de la France à l'Assemblée générale de l'ONU, et part de votes identiques avec d'autres pays. Fichier officiel de la bibliothèque de l'ONU, lu au fil de l'eau (370 Mo)."""
import csv, html, io, re
from collections import Counter, defaultdict
from datetime import date
from urllib.request import Request, urlopen

from commun import UA, Recolte, frais, propre, telecharger, texte

PAGE = 'https://digitallibrary.un.org/record/4060887'
CONNU = PAGE + '/files/2026_10_15_votes_ga.csv?version=1'  # secours si la page ne se lit pas
SOURCE = {'titre': 'Votes de l’Assemblée générale', 'editeur': 'Bibliothèque de l’ONU', 'licence': 'Réutilisation autorisée avec mention de la source', 'url': PAGE, 'frequence': 'plusieurs fois par an'}
VERSION, JOURS, DEPUIS = 1, 25, '2012'
PAYS = {'USA': 'États-Unis', 'GBR': 'Royaume-Uni', 'DEU': 'Allemagne', 'ITA': 'Italie', 'ESP': 'Espagne', 'BEL': 'Belgique', 'POL': 'Pologne', 'HUN': 'Hongrie', 'CHE': 'Suisse', 'UKR': 'Ukraine', 'RUS': 'Russie', 'CHN': 'Chine', 'IND': 'Inde', 'BRA': 'Brésil', 'JPN': 'Japon', 'ISR': 'Israël', 'DZA': 'Algérie', 'MAR': 'Maroc', 'TUN': 'Tunisie', 'SEN': 'Sénégal', 'ZAF': 'Afrique du Sud', 'TUR': 'Turquie', 'SAU': 'Arabie saoudite', 'QAT': 'Qatar', 'CAN': 'Canada'}
THEMES = [('Proche-Orient', r'ISRAEL|PALESTIN|MIDDLE EAST|GOLAN|LEBANON|UNRWA|JERUSALEM|ARAB'), ('Ukraine et Russie', r'UKRAIN|RUSSIA|CRIMEA|GEORGIA'), ('Armes nucléaires', r'NUCLEAR'), ('Armes et désarmement', r'DISARM|ARMS|WEAPON|MILITARY|OUTER SPACE|LANDMINE|MISSILE|INTERNATIONAL SECURITY'), ('Racisme et apartheid', r'APARTHEID|RACI|NAMIBIA|SOUTH AFRICA|NAZI'),
          ('Colonies et autodétermination', r'COLON|SELF-GOVERN|SELF-DETERM|WESTERN SAHARA|TIMOR|FALKLAND|MAYOTTE|COMOR|MERCENAR'), ('Sanctions économiques', r'EMBARGO|CUBA|SANCTION|COERC|BLOCKADE'), ('Droits humains', r'HUMAN RIGHTS|WOMEN|CHILD|REFUGEE|TORTURE|DEATH PENALTY|CAPITAL PUNISH|MIGRA|RELIGIO|INDIGENOUS|DISAPPEAR'), ('Climat, économie et développement', r'DEVELOP|TRADE|CLIMAT|ENVIRON|FOOD|AGRICUL|COMMODIT|DEBT|HEALTH|HIV|ECONOM|SEA|FISH|WATER|TOURIS|TAX|SCIENCE|TRAFFIC|FINANC'), ('Fonctionnement de l’ONU', r'^UN|UN--|UN\.|BUDGET|PERSONNEL|PEACEKEEP|SECRETARIAT|MEMBERSHIP|INTERNATIONAL COURT')]


def theme(sujets, titre):
    s = (sujets or titre or '').upper(); return next((i for i, (_, m) in enumerate(THEMES) if re.search(m, s)), len(THEMES))


def court(t):
    t = re.sub(r'\s*:\s*(?:resolution|decision|draft resolution|as amended|[^:]*adopted by the General Assembly).*$', '', propre(t), flags=re.I); return t[:230]


def lire(f):
    """À partir du flux du fichier : votes de la France et comparaison avec les pays suivis."""
    T, V = {}, defaultdict(dict); n = 0
    for l in csv.DictReader(f):
        n += 1; c = l['ms_code']
        if c != 'FRA' and c not in PAYS: continue
        i, v = l['undl_id'], (l['ms_vote'] or '').strip()
        if v in ('Y', 'N', 'A'): V[i][c] = v
        if c == 'FRA':
            e = lambda k: int(float(l[k] or 0)); T[i] = [l['date'], l['resolution'] or l.get('draft') or '', court(l['title']), theme(l['subjects'], l['title']), v, e('total_yes'), e('total_no'), e('total_abstentions'), i]
    return n, T, V


def resumer(T, V):
    ans, dec, themes, avec = defaultdict(Counter), Counter(), defaultdict(Counter), defaultdict(lambda: defaultdict(lambda: [0, 0]))
    fin = max(t[0] for t in T.values())[:4]; debut = str(int(fin) - 9)
    for i, t in T.items():
        a, v = t[0][:4], t[4]
        if v not in ('Y', 'N', 'A'): continue
        ans[a][v] += 1
        if a >= debut: themes[t[3]][v] += 1
        for c, w in V[i].items():
            if c == 'FRA': continue
            for k in ([f'{a[:3]}0'] + (['dix'] if a >= debut else [])): x = avec[c][k]; x[0] += w == v; x[1] += 1
    return {'ans': {a: [c['Y'], c['N'], c['A']] for a, c in sorted(ans.items())}, 'themes': [[THEMES[i][0] if i < len(THEMES) else 'Autres sujets', c['Y'], c['N'], c['A']] for i, c in sorted(themes.items())],
            'avec': [[PAYS[c], round(x['dix'][0] / x['dix'][1] * 100, 1), x['dix'][1], {k: round(p / q * 100, 1) for k, (p, q) in sorted(x.items()) if k != 'dix' and q > 29}] for c, x in avec.items() if x['dix'][1] > 100], 'debut': debut, 'fin': fin}


def collecter(cache=None):
    r = Recolte()
    if not frais(cache, VERSION, JOURS):
        try: u = next(iter(sorted((html.unescape(x) for x in re.findall(r'href="([^"]*files/[^"]*votes_ga[^"]*\.csv[^"]*)"', texte(telecharger(PAGE, essais=1, delai=60)))), reverse=True)), CONNU)
        except OSError: u = CONNU
        u = u if u.startswith('https://') else 'https://digitallibrary.un.org' + u
        if not u.startswith('https://digitallibrary.un.org/'): raise ValueError(f'Adresse inattendue : {u[:120]}')
        with urlopen(Request(u, headers=UA), timeout=200) as f: n, T, V = lire(io.TextIOWrapper(f, 'utf-8', 'replace', newline=''))
        if n < 800000 or len(T) < 5000: raise ValueError(f'{n} lignes, {len(T)} votes de la France')
        X = resumer(T, V); X['avec'].sort(key=lambda x: -x[1])
        cache = {'version': VERSION, 'le': date.today().isoformat(), 'fichier': u, 'n': len(T), **X, 'L': sorted((t for t in T.values() if t[0] >= DEPUIS), key=lambda t: (t[0], t[1]), reverse=True)}
    r.annexes['cache'] = cache; r.notes.append(f"{cache['n']} votes de la France depuis 1946, dont {len(cache['L'])} depuis {DEPUIS} ; {len(cache['avec'])} pays comparés"); return r
