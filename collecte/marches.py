"""Marchés publics attribués aux entreprises du registre. Fichier national consolidé, lu en continu une fois par semaine."""
import csv, io, json, zlib
from collections import defaultdict
from datetime import date
from urllib.request import Request, urlopen

from commun import UA, Recolte, norm, sans_contact, telecharger, texte

JEU = 'https://www.data.gouv.fr/api/1/datasets/608c055b35eb4e6ee20eb325/'
SOURCE = {'titre': 'Données essentielles de la commande publique', 'editeur': 'Colin Maudry, decp.info, d’après les acheteurs publics', 'licence': 'Licence Ouverte 2.0', 'url': 'https://www.data.gouv.fr/datasets/608c055b35eb4e6ee20eb325', 'frequence': 'hebdomadaire'}
FRAICHEUR, VERSION = 6, 3
PLAFOND = 1_000_000_000  # au-delà, un marché attribué à une seule entreprise est presque toujours une erreur de saisie


class Flux(io.RawIOBase):
    """Décompresse au fil du téléchargement : le fichier entier dépasse la mémoire utile."""
    def __init__(self, r): self.r, self.d, self.reste = r, zlib.decompressobj(31), b''
    def readable(self): return True
    def readinto(self, b):
        while not self.reste:
            x = self.r.read(1 << 20)
            if not x: return 0
            self.reste = self.d.decompress(x)
        n = min(len(b), len(self.reste)); b[:n] = self.reste[:n]; self.reste = self.reste[n:]
        return n


def agreger(lignes, voulus):
    """Marchés distincts par entreprise. Aucun total en euros : la source répète un marché à chaque modification, et beaucoup de montants sont des plafonds ou des valeurs de remplissage."""
    E = {}
    C = ('uid', 'titulaire_id', 'titulaire_typeIdentifiant', 'acheteur_id', 'acheteur_nom', 'objet', 'montant', 'montant_rationalise', 'montant_anomalie', 'techniques', 'dateNotification', 'donneesActuelles')
    L = csv.reader(lignes); tete = next(L)
    if manque := set(C) - set(tete): raise ValueError(f'Colonnes disparues : {sorted(manque)}')
    p, n = [tete.index(c) for c in C], 0
    for l in L:
        n += 1
        if len(l) < len(tete): continue
        uid, tit, typ, ach, nom, objet, brut, sur, anom, tech, quand, actuel = (l[i] for i in p)
        s = tit.replace(' ', '')[:9]
        if s not in voulus or actuel.lower() != 'true' or typ != 'SIRET': continue
        try: m = round(float(sur or brut or 0))
        except ValueError: m = 0
        cle = (ach[:9], norm(objet)[:160], m)  # même acheteur, même objet, même montant : un seul marché, modifié ensuite
        if anom.strip() not in ('', 'false', 'False', '0') or not 0 < m <= PLAFOND: m = None
        quand = quand[:10] if '2010' < quand[:4] and quand[:10] <= date.today().isoformat() else ''
        x = E.setdefault(s, {}).get(cle)
        if x is None: E[s][cle] = [m, sans_contact(objet)[:220], sans_contact(nom)[:120], quand, uid, 1 if 'ccord-cadre' in tech else 0]
        elif quand and (not x[3] or quand < x[3]): x[3], x[4] = quand, uid
    out = {}
    for s, e in E.items():
        ans, ach = defaultdict(int), defaultdict(lambda: ['', 0])
        for (a, _, _), x in e.items():
            k = ach[a]; k[0] = k[0] or x[2]; k[1] += 1
            if x[3]: ans[x[3][:4]] += 1
        out[s] = {'n': len(e), 'cadres': sum(x[5] for x in e.values()), 'sans': sum(x[0] is None for x in e.values()), 'ans': [[a, v] for a, v in sorted(ans.items())],
                  'acheteurs': [[i, v[0], v[1]] for i, v in sorted(ach.items(), key=lambda x: (-x[1][1], x[0]))[:12]], 'derniers': sorted(e.values(), key=lambda x: (x[3], x[4]), reverse=True)[:8]}
    return out, n


def collecter(cache=None, recoltes=None):
    r = Recolte()
    voulus = {i[6:] for x in (recoltes or {}).values() for i in x['fiches'] if i.startswith('siren-') and i[6:].isdigit()}
    if cache and cache.get('version') == VERSION and (date.today() - date.fromisoformat(cache['le'])).days < FRAICHEUR and len(voulus - set(cache['voulus'])) < 200:
        M, le, n = cache['marches'], cache['le'], cache['lignes']
    else:
        f = next(x for x in json.loads(texte(telecharger(JEU)))['resources'] if x['url'].endswith('decp.csv.gz'))
        csv.field_size_limit(10_000_000)
        with urlopen(Request(f['url'], headers=UA), timeout=300) as h: M, n = agreger(io.TextIOWrapper(io.BufferedReader(Flux(h), 1 << 20), encoding='utf-8', errors='replace', newline=''), voulus)
        if n < 300_000 or len(M) < 100: raise ValueError(f'Volume anormal : {n} lignes, {len(M)} entreprises')
        le = date.today().isoformat()
    r.annexes.update(cache={'version': VERSION, 'le': le, 'marches': M, 'voulus': sorted(voulus), 'lignes': n}, marches=M)
    r.notes.append(f'{n:,} lignes lues le {le}, {len(M)} entreprises du registre titulaires d’au moins un marché.'.replace(',', ' '))
    return r
