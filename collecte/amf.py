"""Décisions de la commission des sanctions de l'AMF depuis 2020. Seules les sociétés sont nommées : les dirigeants et particuliers cités dans les titres sont retirés."""
import re, time
from datetime import date
from html import unescape
from urllib.error import HTTPError

from commun import Recolte, iso, propre, slug, telecharger, texte

BASE = 'https://www.amf-france.org/fr/sanctions-transactions/decisions-de-la-commission-des-sanctions/'
SOURCE = {'titre': 'Décisions de la commission des sanctions', 'editeur': 'Autorité des marchés financiers', 'licence': 'Document public', 'url': 'https://www.amf-france.org/fr/sanctions-transactions/sanctions-et-transactions-accueil', 'frequence': 'hebdomadaire'}
DEBUT, PAR_PASSAGE = 2020, 60
CIVIL = r'\b(?:MM?\.|Mmes?\b|Mlle\b|Monsieur\b|Madame\b|Messieurs\b|Mesdames\b)'


def titre(html):
    T = [propre(unescape(re.sub('<[^>]+>', ' ', t))) for t in re.findall(r'(?s)<(?:h1|title)[^>]*>(.*?)</(?:h1|title)>', html)] + [propre(unescape(t)) for t in re.findall(r'<meta[^>]+content="([^"]*[Dd]écision de la [Cc]ommission[^"]*)"', html)]
    return max((t for t in T if re.search(r'à l.égard', t)), key=len, default=None)


def societes(t):
    """Noms des sociétés du titre. Tout ce qui suit une civilité est écarté."""
    m = re.search(r"à l.égard (.+)$", t); out = []
    for s in re.findall(r"(?:de la société|des sociétés|de l.association)\s+(.+?)(?=(?:,|\s+et)?\s*(?:de |d.)?" + CIVIL + r"|(?:,|\s+et)?\s+(?:de la société|des sociétés)|\s*\||\s*[…]|\.\.\.|$)", m[1] if m else ''):
        for p in re.split(r',\s*(?:et\s+)?|\s+et\s+(?=[A-ZÉ])', s) if 'des sociétés' in m[1] else [s]:
            p = re.sub(r'\s+et(?:\s+de)?$', '', p.strip(' ,.')).strip()
            if len(p) > 1 and p not in out: out.append(p)
    return out


def lire(html):
    t = titre(html)
    if not t: return None
    d = re.search(r'du (\d{1,2}(?:er)? [a-zéû]+ \d{4})', t)
    corps = re.sub(r'\s+', ' ', unescape(re.sub('<[^>]+>', ' ', html)))
    return [iso(d[1]) if d else None, societes(t), 1 if re.search(r'form[ée]+(?:nt)? (?:un|des) recours|recours (?:principal |incident )?(?:a été )?formé|ont formé un recours', corps) else 0, 1 if re.search(CIVIL, t) else 0]


def collecter(cache=None):
    r, cache, auj, n = Recolte(), dict(cache or {}), date.today(), 0
    for an in range(auj.year, DEBUT - 1, -1):
        for k in range(1, 40):
            ref = f'san-{an}-{k:02}'
            vieux = ref in cache and (auj - date.fromisoformat(cache[ref][0])).days < (20 if an >= auj.year - 1 else 120)
            if vieux: continue
            if n >= PAR_PASSAGE: break
            n += 1; time.sleep(.4)
            try: x = lire(texte(telecharger(BASE + ref, essais=2, delai=60)))
            except HTTPError as e:
                if e.code == 404: break  # fin de la série annuelle
                raise
            if x: cache[ref] = [auj.isoformat(), *x]
    if not cache: raise ValueError('Aucune décision lue')
    for ref, (_, d, S, recours, pers) in sorted(cache.items()):
        if not S: continue
        did = 'amf-' + ref
        r.fiche(did, 'decision', f"{ref.upper()} : {', '.join(S)}"[:160], s='Sanction de l’Autorité des marchés financiers', genre='amf', date=d, total=0, recours=recours, liens=[['Décision officielle', BASE + ref]])
        for nom in S:
            r.fiche('nom-' + slug(nom), 'organisation', nom, s='Nommée dans une décision de l’Autorité des marchés financiers')
            r.relation('nom-' + slug(nom), 'sanction', did, d, None, '', BASE + ref)
    r.annexes['cache'] = cache
    r.notes.append(f'{len(cache)} décisions lues, {sum(1 for v in cache.values() if not v[2])} ne visent que des particuliers et ne sont pas reprises. Le montant est à lire dans la décision.')
    return r
