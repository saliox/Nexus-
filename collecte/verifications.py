"""Affirmations vérifiées par des médias. Seules les fiches ClaimReview publiées par le média sont lues : elles nomment l'auteur de l'affirmation et le verdict."""
import html, json, re, time

from commun import Recolte, iso, propre, telecharger, texte

B = 'https://www.franceinfo.fr'
SOURCE = {'titre': 'Affirmations vérifiées, rubrique « Vrai ou faux »', 'editeur': 'franceinfo', 'licence': 'Lien, verdict et date, citation de la source', 'url': B + '/vrai-ou-fake/', 'frequence': 'quotidienne'}
PAGES, PAR_PASSAGE = 14, 90
LIEN = re.compile(r'(?:href=|<link>)"?(?:https://www\.franceinfo\.fr)?(/(?:vrai-ou-fake|replay-radio/le-vrai-du-faux|[a-z-]+(?:/[a-z-]+)*)/[^"#<\s]+_\d+\.html)')


def lire(page, url):
    """Renvoie les vérifications structurées d'un article : une par affirmation."""
    out = []
    for bloc in re.findall(r'<script[^>]*ld\+json[^>]*>(.*?)</script>', page, re.S):
        if 'ClaimReview' not in bloc: continue
        try: x = json.loads(bloc)
        except ValueError: continue
        for c in x if isinstance(x, list) else x.get('@graph', [x]):
            if not isinstance(c, dict) or c.get('@type') != 'ClaimReview': continue
            i = c.get('itemReviewed') or {}
            a = i.get('author') or {}
            a = a[0] if isinstance(a, list) and a else a
            p = lambda s: propre(html.unescape(str(s or '')))
            v = {'auteur': p(a.get('name') if isinstance(a, dict) else a), 'dit': p(c.get('claimReviewed'))[:400], 'verdict': p((c.get('reviewRating') or {}).get('alternateName')), 'media': 'franceinfo',
                 'date': iso(c.get('datePublished')), 'dit_le': iso(i.get('datePublished')), 'url': url}
            if v['auteur'] and v['dit'] and v['verdict'] and v['date']: out.append(v)
    return out


def collecter(cache=None):
    r, cache, L = Recolte(), dict(cache or {}), []
    sources = [B + '/vrai-ou-fake.rss', B + '/vrai-ou-fake/'] + [f'{B}/vrai-ou-fake/{n}.html' for n in range(2, PAGES + 1)]
    for u in sources:
        try: t = texte(telecharger(u))
        except Exception as e:
            if u == sources[1]: raise
            break
        zone = t if u.endswith('.rss') else t[t.find('<main'):] or t
        L += [m for m in LIEN.findall(zone) if 'vrai-ou-fa' in m or 'vrai-du-faux' in m]
        time.sleep(.4)
    L = [l for l in dict.fromkeys(L) if 'charte-de' not in l and 'journalistes-de' not in l]
    if len(L) < 15: raise ValueError(f'Volume anormal : {len(L)} articles')
    faire = [l for l in L if l not in cache][:PAR_PASSAGE]
    for l in faire:
        try: cache[l] = lire(texte(telecharger(B + l, essais=2, delai=60)), B + l)
        except Exception as e: print('vérification illisible', l[-60:], type(e).__name__)
        time.sleep(.4)
    V = [v for x in cache.values() for v in x]
    r.annexes.update(cache=cache, verifications=V)
    r.notes.append(f'{len(cache)} articles lus, dont {sum(1 for x in cache.values() if x)} avec une affirmation attribuée et un verdict. Les archives plus anciennes ne sont pas listées par le média.')
    return r
