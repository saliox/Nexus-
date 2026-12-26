"""Contrôle mensuel : liens morts et déplacés, dossiers à revérifier, sources silencieuses. Écrit un problème réel par ligne, au format JSON."""
import json, sys, time
from datetime import date
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from commun import UA

R = Path(__file__).resolve().parents[1]
EN_COURS = ('cours', 'appel', 'contest', 'annonc', 'enquête', 'examen', 'inconnue', 'renvoi', 'information judiciaire', 'jugement attendu')


def etat(url):
    """ok, mort (404, 410), déplacé vers l'accueil, ou inconnu : un refus d'accès n'est pas un lien mort."""
    for n in range(3):
        try:
            with urlopen(Request(url, headers=UA), timeout=40) as r:
                r.read(1); fin = r.geturl()
                return 'déplacé' if url.rstrip('/').count('/') > 2 and fin.rstrip('/').count('/') <= 2 else 'ok'
        except HTTPError as e:
            if e.code in (404, 410): return 'mort'
            if e.code in (401, 403, 429): return 'inconnu'
        except OSError: pass
        time.sleep(5 * (n + 1))
    return 'inconnu'


def documents():
    for p in sorted((R / 'redaction').rglob('*.json')):
        d = json.loads(p.read_text(encoding='utf-8'))
        if isinstance(d, dict): yield p.relative_to(R / 'redaction').as_posix(), d


def adresses(x):
    if isinstance(x, dict):
        if isinstance(x.get('url'), str) and x['url'].startswith('https://'): yield x['url']
        for v in x.values(): yield from adresses(v)
    elif isinstance(x, list):
        for v in x: yield from adresses(v)


def a_reverifier(docs, jour):
    """30 jours pour une procédure en cours, 6 mois sinon."""
    for nom, d in docs:
        if not d.get('verifie_le'): continue
        age = (jour - date.fromisoformat(d['verifie_le'])).days; delai = 30 if any(m in d.get('procedure', '').lower() for m in EN_COURS) else 183
        if age > delai: yield {'titre': f"À revérifier : {d.get('titre', nom)}", 'texte': f"`redaction/{nom}` a été vérifié le {d['verifie_le']}, il y a {age} jours. Délai prévu : {delai} jours.\n\nChercher une décision postérieure et la réponse des intéressés."}


def echues(docs, jour):
    """Une audience ou un jugement annoncé dans un dossier, dont la date est passée sans nouvelle vérification."""
    for nom, d in docs:
        for c in d.get('chronologie', []) if isinstance(d.get('chronologie'), list) else []:
            if len(c['d']) == 10 and d.get('verifie_le', '9') < c['d'] < jour.isoformat(): yield {'titre': f"Date passée : {d.get('titre', nom)}", 'texte': f"`redaction/{nom}` annonçait pour le {c['d']} : {c['t']}\n\nChercher ce qui s’est passé, puis mettre à jour la procédure, la chronologie et les réponses."}; break


def silencieuses(sources, jour):
    for s in sources:
        le = s.get('releve')
        if le and (jour - date.fromisoformat(le[:10])).days > 15: yield {'titre': f"Source silencieuse : {s.get('titre', '?')}", 'texte': f"Dernière collecte réussie le {le[:10]}. La dernière version valide reste en ligne."}


if __name__ == '__main__':
    docs, P = list(documents()), []
    ou = {}
    for nom, d in docs:
        for u in adresses(d): ou.setdefault(u, set()).add(nom)
    for u, noms in sorted(ou.items()):
        if (e := etat(u)) in ('mort', 'déplacé'): P.append({'titre': f'Lien {e} : {u[:180]}', 'texte': f"Cité dans : {', '.join(sorted(noms))}.\n\nRetrouver le document ou une archive, puis corriger la source."})
    E = json.loads((R / 'donnees' / 'etat.json').read_text(encoding='utf-8'))
    S = E.get('sources', []); P += [*a_reverifier(docs, date.today()), *echues(docs, date.today()), *silencieuses(S.values() if isinstance(S, dict) else S, date.today())]
    print(f'{len(ou)} adresses, {len(docs)} documents, {len(P)} problème(s)', file=sys.stderr)
    for p in P: print(json.dumps(p, ensure_ascii=False))
