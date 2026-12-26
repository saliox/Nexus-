"""Qui possède quels médias. Carte tenue par Le Monde diplomatique et Acrimed.
Le fichier réutilisable date de décembre 2024. `redaction/medias.json` porte ce qui a changé depuis, avec la source de chaque vente ; un lien absent de la carte de 2025 garde la mention « en 2024 »."""
import csv, io, json
from pathlib import Path

from commun import Recolte, propre, slug, telecharger, texte

B = 'https://raw.githubusercontent.com/mdiplo/Medias_francais/master/'
SOURCE = {'titre': 'Médias français, qui possède quoi', 'editeur': 'Le Monde diplomatique et Acrimed', 'licence': 'ODC-By 1.0', 'url': 'https://github.com/mdiplo/Medias_francais', 'frequence': 'selon les éditeurs, carte de décembre 2025 complétée par les ventes connues de 2026'}


def tsv(nom, lire):
    return list(csv.DictReader(io.StringIO(lire(nom)), delimiter='\t'))


def corriger(P, M, O, L, X):
    """Applique les changements relevés à la main aux tableaux de 2024. Un nom inconnu arrête la collecte : une faute de frappe ne doit pas passer."""
    dehors = {n for noms in X['retires'].values() for n in noms}
    connus = {propre(x[c]) for T, c in ((P, 'Nom'), (M, 'Nom'), (O, 'nom')) for x in T}
    neufs = set(X['personnes']) | set(X['organisations']) | {m[0] for m in X['medias']}
    cites = dehors | set(X['rangs']) | set(X['vus']) | set(X['disparus']) | set(X['acteurs_non_vus']) | {n for l in X['liens'] for n in l[:2]} | {n for l in X['finis'] for n in l}
    if inconnus := cites - connus - neufs: raise ValueError(f'medias.json : noms absents de la source : {sorted(inconnus)}')
    finis, change = {tuple(l) for l in X['finis']}, {(a, b) for a, b, *_ in X['liens']}; out = []
    for a, b, part in L:
        if a in dehors or b in dehors or (a, b) in finis or (a, b) in change: continue
        vieux = a in X['acteurs_non_vus'] or b in X['acteurs_non_vus'] or b in connus_medias(M) and b not in X['vus']
        out.append([a, b, f'{part} (en 2024)' if vieux and part else 'en 2024' if vieux else part, None])
    return dehors, out + [[a, b, part, X['sources'][s]['url']] for a, b, part, s in X['liens']]


def connus_medias(M): return {propre(m['Nom']) for m in M}


def collecter(lire=None, X=None):
    lire = lire or (lambda n: texte(telecharger(B + n + '.tsv')))
    X = X or json.loads((Path(__file__).resolve().parents[1] / 'redaction' / 'medias.json').read_text(encoding='utf-8'))
    r = Recolte(); C = X['sources'][X['carte']]; lien = [['Source : Médias français, qui possède quoi', C['url']]]
    P, M, O = tsv('personnes', lire), tsv('medias', lire), tsv('organisations', lire)
    ids, L, perdues = {}, [], 0
    for f in ('personne-media', 'personne-organisation', 'organisation-organisation', 'organisation-media'):
        for l in tsv(f, lire):
            v, q = propre(l.get('valeur')).replace('.00%', ' %').replace('.', ',').replace('%', ' %').replace('  ', ' '), propre(l.get('qualificatif'))
            L.append([propre(l['origine']), propre(l['cible']), ' '.join(x for x in [{'égal à': '', 'contrôle': 'contrôle', 'supérieur à': 'plus de', 'inférieur à': 'moins de', 'participe': 'une part du capital'}.get(q, q), v] if x)])
    dehors, L = corriger(P, M, O, L, X)
    for nom, rang in [(propre(p['Nom']), propre(p.get('rangChallenges2024'))) for p in P] + [(n, '') for n in X['personnes']]:
        if nom in dehors: continue
        rang, an = (X['rangs'][nom], 2025) if nom in X['rangs'] else (rang, 2024); ids[nom] = 'prop-' + slug(nom)
        r.fiche(ids[nom], 'proprietaire', nom, s='Propriétaire de médias' + (f', {rang}{"re" if str(rang) == "1" else "e"} fortune de France en {an} selon Challenges' if rang else ''), milliardaire=1 if nom in X['milliardaires_etrangers'] else None, liens=lien)
    for nom, genre, echelle, fini in [(propre(m['Nom']), propre(m.get('Type')), propre(m.get('Echelle')), propre(m.get('Disparu'))) for m in M] + [(*m, '') for m in X['medias']]:
        ids[nom] = 'media-' + slug(nom); fin = X['disparus'].get(nom)
        r.fiche(ids[nom], 'media', nom, s=', '.join(x for x in [genre or 'Média', echelle] if x) + (' (disparu)' if fini or fin else ''), liens=lien + ([[f'Fin de la diffusion : {X["sources"][fin]["editeur"]}', X['sources'][fin]['url']]] if fin else []))
    for nom, note in [(propre(o['nom']), propre(o.get('commentaire'))) for o in O] + list(X['organisations'].items()):
        if nom in dehors: continue
        ids.setdefault(nom, 'groupe-' + slug(nom))
        r.fiche(ids[nom], r.fiches.get(ids[nom], {}).get('t', 'organisation'), nom, s='Groupe ou société propriétaire de médias', note=note or None, liens=lien)
    lies = set()
    for a, b, part, url in L:
        if a not in ids or b not in ids: perdues += 1; continue
        lies |= {ids[a], ids[b]}; r.relation(ids[a], 'propriete', ids[b], None, None, part or None, url)
    for id in [i for i, f in r.fiches.items() if i not in lies and f['t'] != 'media']: del r.fiches[id]  # une société sans lien connu n'apprend rien
    if perdues:
        r.notes.append('Un lien de propriété sans acteur identifié a été écarté.' if perdues == 1 else f'{perdues} liens de propriété sans acteur identifié ont été écartés.')
    if len(r.relations) < 150 and len(P) > 20:
        raise ValueError('Volume anormal')
    r.notes.append(f'{len(X["liens"])} liens corrigés ou ajoutés d’après la carte de décembre 2025 et les ventes connues.')
    return r
