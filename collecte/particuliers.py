"""Repère les personnes physiques inscrites comme « entreprise » (entrepreneurs individuels) parmi les clients cités au répertoire des représentants d'intérêts, pour ne pas les publier.
Un commerçant adhérent d'une fédération n'est pas un acteur de la vie publique. Le registre officiel dit seulement s'il s'agit d'une entreprise individuelle : rien d'autre n'est gardé."""
import re, time

from commun import Recolte, norm
from entreprises import appel

SOURCE = {'titre': 'Nature juridique des entreprises citées', 'editeur': 'Annuaire des entreprises, données Insee', 'licence': 'Licence Ouverte 2.0', 'url': 'https://annuaire-entreprises.data.gouv.fr/', 'frequence': 'à chaque nouvelle entreprise citée'}
PAR_PASSAGE = 1600
SOCIETE = re.compile(r'\b(sa|sas|sasu|sarl|eurl|snc|sci|scop|scic|gie|llp|ltd|gmbh|inc|ag|bv|nv|spa|cie|ets|ste|societe|groupe|group|holding|france|conseil|consulting|services?|international|europe|associes?|fils|freres)\b')


def prenoms(recoltes):
    P = set()
    for s in ('assemblee', 'senat', 'europe'):
        for f in (recoltes.get(s) or {'fiches': {}})['fiches'].values():
            if f.get('t') == 'personne' and f.get('nom'): P |= {x for x in norm(f['nom'][1]).split(' ') if len(x) > 2}
    return P - {'france', 'ange', 'marin', 'florence', 'modeste'}


def candidats(fiches, P):
    """Sociétés citées dont le nom ressemble à « NOM Prénom » : au moins un prénom connu et aucun mot de société."""
    for id, f in fiches.items():
        if f.get('t') != 'organisation' or not id.startswith('siren-'): continue
        k = norm(re.sub(r'\([^)]*\)', '', f['n'])); T = k.split(' ')
        if 2 <= len(T) <= 7 and any(t in P for t in T) and not SOCIETE.search(k) and not any(c.isdigit() for c in k): yield id


def collecter(cache=None, recoltes=None):
    r, cache = Recolte(), dict(cache or {}); L = list(candidats((recoltes.get('lobbying') or {'fiches': {}})['fiches'], prenoms(recoltes))); n = 0
    if len(L) > 6000: raise ValueError(f'Volume anormal : {len(L)} noms à vérifier')
    for id in L:
        if id in cache or n >= PAR_PASSAGE: continue
        n += 1; s = id[6:]
        try: x = next((y for y in appel(q=s, per_page=1).get('results') or [] if y.get('siren') == s), None)
        except Exception: continue
        cache[id] = str((x or {}).get('nature_juridique') or '?'); time.sleep(.17)
    cache = {i: v for i, v in cache.items() if i in set(L)}
    r.annexes['cache'] = cache; r.annexes['retirees'] = [i for i in L if cache.get(i, '?') in ('1000', '?')]  # non trouvée ou pas encore vérifiée : retenue aussi
    r.notes.append(f"{len(L)} noms vérifiés un par un, {len(r.annexes['retirees'])} entreprises individuelles ou non confirmées, non publiées.")
    return r
