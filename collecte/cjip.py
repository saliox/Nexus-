"""Conventions judiciaires d'intérêt public signées avec le parquet national financier. Une convention éteint les poursuites : ce n'est pas une condamnation."""
import re, subprocess, tempfile, time
from html import unescape
from urllib.parse import quote, unquote, urljoin

from commun import Recolte, iso, norm, propre, slug, telecharger, texte

PAGE = 'https://www.tribunal-de-paris.justice.fr/75/convention-judiciaire-dinteret-public-cjip'
SOURCE = {'titre': 'Conventions judiciaires d’intérêt public', 'editeur': 'Parquet national financier, tribunal judiciaire de Paris', 'licence': 'Document public', 'url': PAGE, 'frequence': 'hebdomadaire'}
VERSION = 5
TEMOINS = {'HSBC': 267531000, 'PAPREC': 17538990, 'AREVA ORANO': 4800000, 'COLAS RAIL ASIA': 29745974, "MC DONALD'S": 508_000_000}  # montants relus à la main : si la lecture automatique se trompe, aucun montant n'est publié
VRAIS = {'AIRBUS 2': 'AIRBUS', 'CACIB': 'Crédit agricole CIB', "MC DONALD'S": 'McDonald’s', 'BOLLORE': 'Bolloré', 'CREDIT SUISSE AG': 'Crédit suisse', 'SOCIETE GENERALE': 'Société générale'}
NOMBRE = r'(\d{1,3}(?:[\s.\u202f\xa0]\d{3})+|\d{4,})(?:,\d{1,2})?\s*(?:€|(?:d.)?euros?|EUR)'


def pdf(url):
    with tempfile.NamedTemporaryFile(suffix='.pdf') as f:
        f.write(telecharger(url, essais=2, delai=120)); f.flush()
        return subprocess.run(['pdftotext', '-layout', f.name, '-'], capture_output=True, text=True, timeout=120).stdout


def conventions(html):
    """Couples convention et communiqué, dans l'ordre de la page."""
    L = []
    for u, t in re.findall(r'(?s)<a[^>]+href="([^"]+\.pdf)"[^>]*>(.*?)</a>', html):
        t, u = propre(unescape(re.sub('<[^>]+>', ' ', t))), quote(unquote(urljoin(PAGE, unescape(u))), safe=':/%')
        if m := re.match(r'CJIP\s+(.{2,})', t): L.append([m[1], u, None])
        elif L and L[-1][2] is None and norm(t).startswith('communique'): L[-1][2] = u
    return L


MOTS = {'million': 1e6, 'milliard': 1e9}


def montants(t):
    """Premier montant cité après chaque mention de l'amende d'intérêt public : les suivants sont des parts ou un total avec les impôts."""
    t, out = re.sub(r'\s+', ' ', t), []
    for m in re.finditer(r"amende d.int[ée]r[êe]t public", t, re.I):
        n = re.search(NOMBRE, re.split(r'(?<=[a-z€)])\. ', t[m.start():m.start() + 260])[0])
        if n and (v := int(re.sub(r'\D', '', n[1]))) >= 1_000: out.append(v)
        elif not n and (n := re.search(r'(\d{1,3}(?:,\d{1,3})?)\s*(million|milliard)s?\b', t[m.start():m.start() + 200])): out.append(round(float(n[1].replace(',', '.')) * MOTS[n[2]]))
    return out


def siren(t):
    S = {re.sub(r'\D', '', m) for m in re.findall(r'(?:RCS|SIREN|registre du commerce|immatricul)[^.]{0,120}?(\d{3}[\s\xa0]?\d{3}[\s\xa0]?\d{3})(?!\d)', re.sub(r'\s+', ' ', t[:9000]), re.I)}
    return S.pop() if len(S) == 1 else None


def lire(nom, u, cp):
    a = pdf(u); b = pdf(cp) if cp else ''
    M = montants(b) or montants(a)
    d = next((x for x in (iso(m) for m in re.findall(r'\d{1,2}(?:er)? [a-zéû]+ 20\d\d', re.sub(r'\s+', ' ', b[:1500]))) if x), None)
    if not d and (m := re.search(r'/(\d\d)(0[1-9]|1[0-2])([0-3]\d)[_%][^/]*$', cp or '')): d = f'20{m[1]}-{m[2]}-{m[3]}'  # communiqué numérisé sans texte : la date est dans le nom du fichier
    return [nom, u, cp, d, siren(a) or siren(b), M[0] if M else None, VERSION]


def collecter(cache=None):
    r, cache = Recolte(), dict(cache or {})
    L = conventions(texte(telecharger(PAGE)))
    if len(L) < 20: raise ValueError(f'Volume anormal : {len(L)} conventions')
    for nom, u, cp in L:
        if u not in cache or len(cache[u]) < 7 or cache[u][6] != VERSION:
            try: cache[u] = lire(nom, u, cp); time.sleep(.5)
            except Exception as e: print('convention illisible :', nom, type(e).__name__); cache.pop(u, None)
    justes = [abs((cache[u][5] or 0) / TEMOINS[nom] - 1) < .01 for nom, u, _ in L if nom in TEMOINS and u in cache and not (nom == 'HSBC' and (cache[u][3] or '') < '2020')]; fiable = len(justes) >= 3 and all(justes)
    print('conventions, montants témoins :', justes)
    vus = set()
    for nom, u, cp in L:
        x = cache.get(u) or [nom, u, cp, None, None, None]; x = x if fiable else [*x[:5], None]; id = 'cjip-' + slug(nom); an = re.search(r'/(20\d\d)-\d\d/', u)
        if id in vus: id += '-' + (x[3] or an[1])[:4]
        vus.add(id); nom = VRAIS.get(nom, nom); eid = f'siren-{x[4]}' if x[4] else 'nom-' + slug(nom)
        r.fiche(eid, 'organisation', nom, s='Signataire d’une convention judiciaire d’intérêt public')
        r.fiche(id, 'decision', f'Convention judiciaire : {nom}', s='Convention judiciaire d’intérêt public, parquet national financier', genre='cjip', date=x[3], total=x[5] or 0, liens=[['Convention signée', u]] + ([['Communiqué du parquet', cp]] if cp else []))
        r.relation(eid, 'convention', id, x[3], None, str(x[5] or ''), u)
    r.annexes['cache'] = {u: v for u, v in cache.items() if u in {x[1] for x in L}}
    r.notes.append(f'{len(L)} conventions. Le montant est lu dans le communiqué officiel ({sum(1 for v in r.annexes["cache"].values() if v[5]) if fiable else 0} cas), après contrôle sur quatre montants relus à la main.')
    return r
