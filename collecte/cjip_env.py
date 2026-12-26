"""Conventions judiciaires pour des atteintes à l'environnement : pollution, eau, déchets, espèces. Une convention éteint les poursuites contre une amende : ce n'est pas une condamnation."""
import json, re, time
from datetime import date
from html import unescape
from pathlib import Path
from urllib.parse import quote, unquote, urljoin

from cjip import montants, pdf
from commun import Recolte, frais, iso, propre, slug, telecharger, texte

PAGE = 'https://www.ecologie.gouv.fr/politiques-publiques/convention-judiciaire-dinteret-public-environnementale'
SOURCE = {'titre': 'Conventions judiciaires d’intérêt public environnementales', 'editeur': 'Ministère chargé de l’Écologie', 'licence': 'Licence Ouverte 2.0', 'url': PAGE, 'frequence': 'hebdomadaire'}
VERSION, JOURS = 1, 5


def conventions(h):
    """[{date, texte, pdf: [[titre, adresse]]}] : chaque encadré de la page, puis les documents qui le suivent."""
    L = []
    for b in re.split(r'class="fr-callout__text">', h)[1:]:
        t = propre(unescape(re.sub('<[^>]+>', ' ', b.split('</div>')[0])))
        P = [[propre(unescape(re.sub('<[^>]+>', ' ', x))), quote(unquote(urljoin(PAGE, unescape(u))), safe=':/%')] for u, x in re.findall(r'(?s)<a[^>]+href="([^"]+\.pdf)"[^>]*>(.*?)</a>', b)]
        if P and re.search(r'onvention', t): L.append({'texte': t, 'pdf': P})
    return L


FERME = re.compile(r'\b(?:GAEC|EARL|SCEA)\b', re.I)
FAITS = Path(__file__).resolve().parent.parent / 'redaction' / 'conventions-environnement.json'


def lire(x):
    """[clé, nom lu dans la phrase officielle, date de validation, tribunal, montant ou None, documents]. Une exploitation agricole porte souvent le nom d'une famille : elle n'est pas reprise."""
    t, P = x['texte'], x['pdf']; cle = re.sub(r'\.pdf$', '', unquote(P[0][1].rsplit('/', 1)[-1])).strip()
    if FERME.search(t + ' ' + cle.replace('_', ' ')): return None
    nom = re.search(r"conclues?(?: le [^,]*?)? (?:entre|par) .+?(?:République|procureur|procureure)[^,]*?(?:,| et) (?:la |le |l['’]|les )?(?:soci[ée]t[ée]s? |compagnie |commune de )?(.+?)\.?$", t)
    d = [iso(m) for m in re.findall(r'\d{1,2}(?:er)? [a-zéû]+ 20\d\d', t)] or [None]; j = re.match(r'(\d\d)/ ?(\d\d)/ ?(20\d\d)', t)
    tj = re.search(r'(?:tribunal judiciaire|TJ) (?:de |d[’\']|du )?([^()]+?) ?\((\d{2,3})[)\]]', t, re.I)
    return [cle, propre(nom[1]) if nom else None, next((k for k in d if k), None) or (j and f'{j[3]}-{j[2]}-{j[1]}'), f'{tj[1].strip().title() if tj[1].isupper() else tj[1].strip()} ({tj[2]})' if tj else None, None, P]


def titre(t):
    return next((v for k, v in (('ommuniqu', 'Communiqué du parquet'), ('rdonnance', 'Décision du juge'), ('mende', 'Avis d’amende'), ('onvention', 'Convention signée')) if k in t), 'Document')


def collecter(cache=None):
    r = Recolte()
    if not frais(cache, VERSION, JOURS):
        L, vieux = conventions(texte(telecharger(PAGE))), {x[0]: x for x in (cache or {}).get('L', [])}
        if len(L) < 40: raise ValueError(f'Volume anormal : {len(L)} conventions')
        R = []
        for x in filter(None, map(lire, L)):
            cp = next((u for t, u in x[5] if 'ommuniqu' in t), None)
            if x[0] in vieux: x[4] = vieux[x[0]][4]
            elif cp:
                try: x[4] = next(iter(montants(pdf(cp))), None); time.sleep(.3)
                except Exception as e: print('communiqué illisible :', x[0], type(e).__name__)
            R.append(x)
        cache = {'version': VERSION, 'le': date.today().isoformat(), 'L': R}
    F = json.loads(FAITS.read_text(encoding='utf-8'))['faits']; n = 0
    for cle, lu, le, tj, m, P in cache['L']:
        f = F.get(cle, {}); nom = f.get('n') or lu
        if not nom: print('convention sans nom :', cle); continue
        n += 1; id, eid = 'cjipe-' + slug(cle), f.get('id') or 'nom-' + slug(nom)
        r.fiche(eid, 'organisation', nom, s='Signataire d’une convention judiciaire sur l’environnement')
        r.fiche(id, 'decision', f'Convention judiciaire : {nom}', s=f'Convention judiciaire sur l’environnement{f", tribunal de {tj}" if tj else ""}', genre='cjipe', date=le, total=f.get('montant') or m or 0, fait=f.get('fait'), liens=[[titre(t), u] for t, u in P])
        r.relation(eid, 'convention', id, le, None, str(f.get('montant') or m or ''), P[0][1])
    r.annexes['cache'] = cache; r.notes.append(f'{n} conventions. Les exploitations agricoles ne sont pas nommées.'); return r
