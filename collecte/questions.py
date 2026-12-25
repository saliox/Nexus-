"""Questions des députés au gouvernement, écrites et orales (16e et 17e législatures) : nombre, thèmes, réponses, et textes identiques déposés par plusieurs députés."""
import io, json, re, zipfile
from collections import Counter, defaultdict
from hashlib import blake2b
from html import unescape

from commun import Recolte, norm, propre, telecharger

B = 'https://data.assemblee-nationale.fr/static/openData/repository/{}/questions/questions_{}/Questions_{}.json.zip'
SOURCE = {'titre': 'Questions écrites et questions au gouvernement', 'editeur': 'Assemblée nationale', 'licence': 'Licence Ouverte', 'url': 'https://data.assemblee-nationale.fr/travaux-parlementaires/questions', 'frequence': 'quotidienne'}
brut = lambda h: propre(unescape(re.sub(r'<[^>]+>', ' ', h or '')))


def un(x):
    while isinstance(x, list): x = x[0] if x else None
    return x or {}


def lire(octets):
    """{député: [[uid, genre, date, thème, titre, ministère, répondu, empreinte du texte, groupe à cette date, date de la réponse, motif de clôture]]}"""
    z, D = zipfile.ZipFile(io.BytesIO(octets)), defaultdict(list)
    for n in z.namelist():
        if not n.endswith('.json'): continue
        q = json.loads(z.read(n)).get('question') or {}; uid = q.get('uid') or ''; g = 'QG' if 'QG' in uid else 'QE' if 'QE' in uid else ''
        a = ((q.get('auteur') or {}).get('identite') or {}).get('acteurRef')
        if not g or not a: continue
        ix = q.get('indexationAN') or {}; an = un((ix.get('analyses') or {}).get('analyse')) if isinstance(ix.get('analyses'), dict) else ''
        tq, tr = un((q.get('textesQuestion') or {}).get('texteQuestion')), un((q.get('textesReponse') or {}).get('texteReponse'))
        d = ((tq.get('infoJO') or {}).get('dateJO') or (tr.get('infoJO') or {}).get('dateJO') or ((un((q.get('minAttribs') or {}).get('minAttrib')).get('infoJO')) or {}).get('dateJO') or '')[:10]
        t = norm(brut(tq.get('texte') if isinstance(tq.get('texte'), str) else '')); e = ''
        if g == 'QE' and len(t) > 300:  # la formule d'appel change avec l'auteur : le corps commence après « sur »
            c = t.split(' sur ', 1)[-1]; e = blake2b(c[:1200].encode(), digest_size=6).hexdigest()
        D[a].append([uid, g, d, propre(str(ix.get('rubrique') or '')), propre(str(an or ''))[:150], propre(((q.get('minInt') or {}).get('abrege')) or '')[:80], 1 if tr.get('texte') else 0, e, propre(((q.get('auteur') or {}).get('groupe') or {}).get('developpe') or ''),
                     ((tr.get('infoJO') or {}).get('dateJO') or '')[:10] if tr.get('texte') else '', '' if tr.get('texte') else propre(str((q.get('cloture') or {}).get('libelleCloture') or ''))[:60]])
    return D


def collecter(cache=None):
    r, cache = Recolte(), {k: v for k, v in (cache or {}).items() if k.endswith('-v3')}
    for leg in ('17', '16'):
        for g, f in (('gouvernement', 'gouvernement'), ('ecrites', 'ecrites')):
            k = f'{leg}{g}-v3'
            if leg == '16' and k in cache: continue
            try: cache[k] = lire(telecharger(B.format(leg, g, f), essais=4))
            except Exception as e:
                if k not in cache: r.notes.append(f'{k} non lu : {type(e).__name__} {str(e)[:120]}')
    if sum(len(L) for D in cache.values() for L in D.values()) < 1500: raise ValueError('Volume anormal')
    r.annexes['cache'] = cache; r.notes.append('Questions lues : ' + ', '.join(f"{k} {sum(map(len, D.values()))}" for k, D in sorted(cache.items())))
    return r
