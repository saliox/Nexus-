"""Décisions de l'Arcom à l'égard des chaînes et des radios : sanctions, mises en demeure, mises en garde, interventions. Mêmes critères pour toutes les antennes."""
import re, time
from datetime import date
from html import unescape

from commun import Recolte, iso, norm, propre, telecharger, texte

PAGE = 'https://www.arcom.fr/se-documenter/espace-juridique/decisions'
SOURCE = {'titre': 'Décisions de l’Autorité de régulation de la communication audiovisuelle et numérique', 'editeur': 'Arcom', 'licence': 'Document public', 'url': PAGE, 'frequence': 'hebdomadaire'}
GENRES = {'sanction pecuniaire': 'sanction', 'mise en demeure': 'demeure', 'mise en garde': 'garde', 'intervention': 'intervention'}
# société titulaire de l'autorisation -> antenne. Table écrite à la main, d'après les conventions publiées par l'Arcom.
SOCIETES = {'societe d exploitation d un service d information': 'CNews', 'sesi': 'CNews', 'metropole television': 'M6', 'rtl france radio': 'RTL', 'television francaise 1': 'TF1', 'societe c8': 'C8', 'europe 1': 'Europe 1', 'lagardere media news': 'Europe 1', 'bfm tv': 'BFM TV', 'la chaine info': 'LCI', 'edi tv': 'W9',
            'sarl radio nova': 'Radio Nova', 'societe d edition de canal plus': 'Canal+', 'societe d edition de canal': 'Canal+', 'fiducial medias': 'Sud Radio', 'sud radio': 'Sud Radio', 'nrj': 'NRJ', 'tmc': 'TMC', 'rmc': 'RMC', 'diversite tv': 'RMC Découverte'}
ANTENNES = ['CNews', 'C8', 'CStar', 'Canal+', 'TF1', 'TMC', 'TFX', 'LCI', 'M6', 'W9', '6ter', 'Gulli', 'Paris Première', 'RMC Story', 'RMC Découverte', 'RMC', 'BFM Business', 'BFM TV', 'BFMTV', 'NRJ 12', 'Chérie 25', 'NRJ', 'Chérie FM', 'Nostalgie', 'Rire et Chansons', 'France 2', 'France 3', 'France 4', 'France 5', 'France Ô', 'France 24',
            'Franceinfo', 'France Info', 'France Inter', 'France Culture', 'France Musique', 'France Bleu', 'Fip', 'Mouv', 'RFI', 'Arte', 'Europe 1', 'Europe 2', 'RFM', 'RTL2', 'RTL 2', 'RTL', 'Fun Radio', 'Sud Radio', 'Radio Classique', 'Radio Nova', 'Nova', 'Skyrock', 'Radio Courtoisie', 'Beur FM', 'Radio Orient', 'Radio J', 'RCF', 'Radio Notre-Dame', 'TV5 Monde',
            'La Chaîne L’Équipe', 'L’Équipe', 'Public Sénat', 'LCP', 'France Télévisions', 'Radio France', 'T18', 'Novo 19', 'RMC Life', 'OKLM', 'Generations', 'Tropiques FM', 'ici']
MEMES = {'BFMTV': 'BFM TV', 'France Info': 'Franceinfo', 'RTL 2': 'RTL2', 'Nova': 'Radio Nova', 'La Chaîne L’Équipe': 'L’Équipe'}


def antenne(t):
    """Antenne visée. Le nom doit apparaître tel quel ; une société est traduite par la table ci-dessus."""
    n = f' {norm(t)} '
    fin = re.split(r' (?:aupres de|encontre de|en demeure|en garde) ', n)[-1]
    for zone in (f' {fin}', n):
        for s, a in SOCIETES.items():
            if f' {s} ' in zone: return a
        for a in sorted(ANTENNES, key=len, reverse=True):
            if a != 'ici' and f' {norm(a)} ' in zone: return MEMES.get(a, a)
    return None


def cartes(html):
    out = []
    for c in re.split(r'<div class="card card-v3', html)[1:]:
        m = re.search(r'(?s)<h2 class="card-title">.*?href="([^"]+)"[^>]*>(.*?)</a>', c)
        if not m: continue
        L = [propre(unescape(re.sub('<[^>]+>', ' ', x))) for x in re.findall(r'(?s)<li[^>]*>(.*?)</li>', c)]
        G = [GENRES[norm(x)] for x in L if norm(x) in GENRES]; D = [iso(re.sub(r'^\s*Assemblée plénière\s*', '', x)) for x in L]
        out.append([unescape(m[1]), propre(unescape(re.sub('<[^>]+>', ' ', m[2]))), next((d for d in D if d), None), G, [x for x in L if norm(x) == 'pluralisme'] != []])
    return out


def genre(titre, G):
    n = norm(titre)
    if 'sanction' in n and 'encontre' in n or 'sanction' in G: return 'sanction'
    if 'mettant en demeure' in n or 'mise en demeure' in n or 'mis en demeure' in n or 'demeure' in G: return 'demeure'
    if 'mise en garde' in n or 'mis en garde' in n or 'garde' in G: return 'garde'
    if 'intervention' in n or 'intervention' in G: return 'intervention'


def collecter(cache=None):
    r, cache = Recolte(), dict(cache or {}); connus = len(cache); k = 0
    while k < 60:
        L = cartes(texte(telecharger(PAGE + (f'?page={k}' if k else ''), essais=2, delai=60)))
        if not L: break
        neufs = [c for c in L if c[0] not in cache]
        for u, t, d, G, plu in L:
            g = genre(t, G); cache[u] = [t, d, g, antenne(t) if g else None, 1 if plu else 0]
        if connus > 1500 and not neufs and k > 1: break  # déjà à jour
        k += 1; time.sleep(.5)
    if len(cache) < 800: raise ValueError(f'Volume anormal : {len(cache)} décisions')
    D = sorted(([v[1], v[2], v[3], v[0], 'https://www.arcom.fr' + u if u.startswith('/') else u, v[4]] for u, v in cache.items() if v[2] and v[3]), key=lambda x: x[0] or '', reverse=True)
    r.annexes.update(cache=cache, arcom=D)
    sans = sum(1 for v in cache.values() if v[2] and not v[3])
    r.notes.append(f'{len(D)} décisions visant une antenne depuis {min(d[0] for d in D if d[0])[:4]}. {sans} autres visent un site, un opérateur ou une antenne non reconnue et ne sont pas rattachées.')
    return r
