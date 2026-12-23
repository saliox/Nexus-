"""Comptes de campagne des candidats, publiés par la CNCCFP élection par élection. Seuls les candidats déjà présents dans le registre sont repris."""
import csv, io, json, re, zipfile
from datetime import date
from html import unescape

from commun import Recolte, norm, propre, telecharger, texte

API = 'https://www.data.gouv.fr/api/1/datasets/'
SOURCE = {'titre': 'Comptes de campagne des candidats', 'editeur': 'Commission nationale des comptes de campagne et des financements politiques', 'licence': 'Licence Ouverte',
          'url': 'https://www.data.gouv.fr/organizations/commission-nationale-des-comptes-de-campagne-et-des-financements-politiques', 'frequence': 'mensuelle'}
ELECTIONS = {'6888e3794b617d420f807630': ('2024', 'Législatives'), '64fae920331f58ede55b479e': ('2022', 'Législatives'), '5b645c528b4c414d40af517e': ('2017', 'Législatives'), '537d6f18a3a72973a2dc028a': ('2012', 'Législatives'),
             '66d6bb99dc9fabe64358b755': ('2023', 'Sénatoriales'), '63a1e59857aa3b1a046d9d08': ('2020 et 2021', 'Sénatoriales'), '5bee813e8b4c41676c51fc8e': ('2017', 'Sénatoriales'), '568141c988ee38427faf0bf7': ('2014', 'Sénatoriales'), '614c4ecb4c3251b9724b3eec': ('2019', 'Européennes')}
COLONNES = {'dep': 'depenses totales retenues', 'rec': 'recettes totales retenues', 'dons': 'dons retenus', 'partis': 'apport retenu', 'perso': 'apport personnel retenu', 'rfe': 'rfe', 'dec': 'decision'}
FRAICHEUR = 30


def lignes_xlsx(b):
    """Lecture directe du classeur : la bibliothèque standard suffit pour un tableau simple."""
    z = zipfile.ZipFile(io.BytesIO(b)); noms = z.namelist()
    ch = [unescape(re.sub('<[^>]+>', '', m)) for m in re.findall(r'(?s)<si>(.*?)</si>', z.read('xl/sharedStrings.xml').decode())] if 'xl/sharedStrings.xml' in noms else []
    for q in re.findall(r'(?s)<row[ >].*?</row>', z.read(min(n for n in noms if n.startswith('xl/worksheets/sheet'))).decode()):
        L = []
        for a, c in re.findall(r'(?s)<c ([^>]*?)(?:/>|>(.*?)</c>)', q):
            col = 0
            for x in re.search(r'r="([A-Z]+)', a)[1]: col = col * 26 + ord(x) - 64
            v = re.search(r'(?s)<v>(.*?)</v>', c or ''); t = re.search(r'(?s)<t[^>]*>(.*?)</t>', c or '')
            L += [''] * (col - 1 - len(L)); L.append(ch[int(v[1])] if v and 't="s"' in a else v[1] if v else unescape(t[1]) if t else '')
        yield L


def lignes_csv(b):
    x = texte(b); return csv.reader(io.StringIO(x), delimiter=max(';,\t', key=x[:20000].count))


def nombre(s):
    s = re.sub(r'[^\d,.-]', '', s or '').replace(',', '.')
    try: return round(float(s))
    except ValueError: return None


def lire(lignes):
    """Rend [nom, prénom, département, circonscription, montants…]. L'en-tête peut se trouver après des lignes vides."""
    tete, out = None, []
    for l in lignes:
        if tete is None:
            t = [norm(c) for c in l]
            if 'candidat' in t and 'nom' in t:
                manque = [c for k, c in COLONNES.items() if c not in t and k not in ('dec', 'rfe')]
                if manque: raise ValueError(f'Colonnes disparues : {manque}')
                tete = {**{k: t.index(c) for k, c in COLONNES.items() if c in t}, 'nom': t.index('nom'), 'prenom': t.index('prenom') if 'prenom' in t else None, 'circo': t.index('circonscription'), 'dept': t.index('departement') if 'departement' in t else None}
            continue
        if len(l) <= max(v for v in tete.values() if v is not None) - 1 or not propre(l[tete['nom']]): continue
        v = lambda k: propre(l[tete[k]]) if tete.get(k) is not None and tete[k] < len(l) else ''
        nom, prenom = v('nom'), v('prenom')
        if not prenom and (m := re.match(r"(?:M\.|Mme|Mlle)?\s*((?:[^a-zà-öø-ÿ]+(?:\s|$))+)(.+)$", nom)): nom, prenom = m[1].strip(), m[2].strip()
        x = [nombre(v(k)) for k in ('dep', 'rec', 'dons', 'partis', 'perso', 'rfe')]
        if x[0] is None and x[1] is None: continue  # dispensé de compte ou compte non déposé
        out.append([nom, prenom, v('dept'), v('circo').replace('01ere', '1re circonscription'), *x, v('dec')])
    if tete is None: raise ValueError('En-tête introuvable')
    return out


def collecter(cache=None):
    r, cache = Recolte(), cache or {}
    if cache and (date.today() - date.fromisoformat(cache['le'])).days < FRAICHEUR: E = cache['elections']
    else:
        E = {}
        for id, (an, genre) in ELECTIONS.items():
            L, urls = [], []
            for f in json.loads(texte(telecharger(API + id + '/')))['resources']:
                if f['format'] not in ('csv', 'xlsx') or f['url'] in urls: continue
                urls.append(f['url']); b = telecharger(f['url'])
                L += lire(lignes_xlsx(b) if f['format'] == 'xlsx' else lignes_csv(b))
            vus, doubles = {}, set()
            for x in L:  # deux candidats du même nom dans la même circonscription : aucun des deux comptes n'est attribué
                k = tuple(x[:4]); y = vus.setdefault(k, x)
                if y[4] != x[4] and y[5] != x[5]: doubles.add(k)
            if doubles: r.notes.append(f'{genre} {an} : {len(doubles)} homonymes au même endroit, comptes écartés'); vus = {k: x for k, x in vus.items() if k not in doubles}
            if len(vus) < (12 if genre == 'Européennes' else 60): raise ValueError(f'Volume anormal : {len(vus)} comptes, {genre} {an}')
            E[id] = [an, genre, list(vus.values())]
    r.annexes.update(cache={'le': cache['le'] if cache.get('elections') is E else date.today().isoformat(), 'elections': E}, campagnes=E)
    r.notes.append(f'{sum(len(x[2]) for x in E.values())} comptes lus sur {len(E)} élections. Un candidat n’est rattaché à une fiche que si le nom est unique dans le registre et le département identique.')
    return r
