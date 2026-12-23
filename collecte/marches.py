"""Marchés publics attribués aux entreprises du registre. Fichier national consolidé, lu en continu une fois par semaine."""
import csv, io, json, zlib
from collections import defaultdict
from datetime import date
from urllib.request import Request, urlopen

from commun import UA, Recolte, propre, telecharger, texte

JEU = 'https://www.data.gouv.fr/api/1/datasets/608c055b35eb4e6ee20eb325/'
SOURCE = {'titre': 'Données essentielles de la commande publique', 'editeur': 'Colin Maudry, decp.info, d’après les acheteurs publics', 'licence': 'Licence Ouverte 2.0', 'url': 'https://www.data.gouv.fr/datasets/608c055b35eb4e6ee20eb325', 'frequence': 'hebdomadaire'}
FRAICHEUR = 6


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
    """Totaux par entreprise. Les montants signalés comme aberrants par la source sont comptés à part."""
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
        e = E.setdefault(s, {'n': 0, 'total': 0, 'aberrants': 0, 'cadres': 0, 'ans': defaultdict(lambda: [0, 0]), 'ach': defaultdict(lambda: ['', 0, 0]), 'gros': [], 'vus': set()})
        if uid in e['vus']: continue
        e['vus'].add(uid); e['n'] += 1
        try: m = float(sur or brut or 0)
        except ValueError: m = 0
        a = quand[:4] if '2010' < quand[:4] <= str(date.today().year) else ''
        if 'ccord-cadre' in tech: e['cadres'] += 1
        if anom.strip() not in ('', 'false', 'False', '0'): e['aberrants'] += 1; m = 0
        k = e['ach'][ach[:9]]; k[0] = k[0] or propre(nom)[:120]; k[1] += 1; k[2] += m
        if a: e['ans'][a][0] += 1; e['ans'][a][1] += m
        e['total'] += m
        if m > 0:
            e['gros'].append([round(m), propre(objet)[:220], propre(nom)[:120], quand[:10], uid]); 
            if len(e['gros']) > 60: e['gros'] = sorted(e['gros'], reverse=True)[:10]
    out = {}
    for s, e in E.items():
        out[s] = {'n': e['n'], 'total': round(e['total']), 'aberrants': e['aberrants'], 'cadres': e['cadres'], 'ans': [[a, v[0], round(v[1])] for a, v in sorted(e['ans'].items())],
                  'acheteurs': [[i, v[0], v[1], round(v[2])] for i, v in sorted(e['ach'].items(), key=lambda x: (-x[1][2], -x[1][1], x[0]))[:12]], 'gros': sorted(e['gros'], reverse=True)[:8]}
    return out, n


def collecter(cache=None, recoltes=None):
    r = Recolte()
    voulus = {i[6:] for x in (recoltes or {}).values() for i in x['fiches'] if i.startswith('siren-') and i[6:].isdigit()}
    if cache and (date.today() - date.fromisoformat(cache['le'])).days < FRAICHEUR and len(voulus - set(cache['voulus'])) < 200:
        M, le, n = cache['marches'], cache['le'], cache['lignes']
    else:
        f = next(x for x in json.loads(texte(telecharger(JEU)))['resources'] if x['url'].endswith('decp.csv.gz'))
        csv.field_size_limit(10_000_000)
        with urlopen(Request(f['url'], headers=UA), timeout=300) as h: M, n = agreger(io.TextIOWrapper(io.BufferedReader(Flux(h), 1 << 20), encoding='utf-8', errors='replace', newline=''), voulus)
        if n < 300_000 or len(M) < 100: raise ValueError(f'Volume anormal : {n} lignes, {len(M)} entreprises')
        le = date.today().isoformat()
    r.annexes.update(cache={'le': le, 'marches': M, 'voulus': sorted(voulus), 'lignes': n}, marches=M)
    r.notes.append(f'{n:,} lignes lues le {le}, {len(M)} entreprises du registre titulaires d’au moins un marché.'.replace(',', ' '))
    return r
