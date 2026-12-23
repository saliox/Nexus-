"""Qui possède quels médias. Carte tenue par Le Monde diplomatique et Acrimed."""
import csv, io
from commun import Recolte, propre, slug, telecharger, texte

B = 'https://raw.githubusercontent.com/mdiplo/Medias_francais/master/'
SOURCE = {'titre': 'Médias français, qui possède quoi', 'editeur': 'Le Monde diplomatique et Acrimed', 'licence': 'ODC-By 1.0', 'url': 'https://github.com/mdiplo/Medias_francais', 'frequence': 'selon les éditeurs, dernière édition connue : décembre 2024'}


def tsv(nom, lire):
    return list(csv.DictReader(io.StringIO(lire(nom)), delimiter='\t'))


def collecter(lire=None):
    lire = lire or (lambda n: texte(telecharger(B + n + '.tsv')))
    r = Recolte()
    P, M, O = tsv('personnes', lire), tsv('medias', lire), tsv('organisations', lire)
    ids = {}
    for p in P:
        nom = propre(p['Nom'])
        rang, fortune = propre(p.get('rangChallenges2024')), propre(p.get('milliardaireForbes2024'))
        s = 'Propriétaire de médias' + (f', {rang}e fortune de France en 2024 selon Challenges' if rang and rang != '1' else ', 1re fortune de France en 2024 selon Challenges' if rang else '')
        ids[nom] = 'prop-' + slug(nom)
        r.fiche(ids[nom], 'proprietaire', nom, s=s, milliardaire=1 if fortune else None, liens=[['Source : Médias français, qui possède quoi', SOURCE['url']]])
    for m in M:
        nom = propre(m['Nom'])
        ids[nom] = 'media-' + slug(nom)
        r.fiche(ids[nom], 'media', nom, s=', '.join(x for x in [propre(m.get('Type')).replace('  ', ', ') or 'Média', propre(m.get('Echelle'))] if x) + (' (disparu)' if propre(m.get('Disparu')) else ''), liens=[['Source : Médias français, qui possède quoi', SOURCE['url']]])
    for o in O:
        nom = propre(o['nom'])
        ids.setdefault(nom, 'groupe-' + slug(nom))
        r.fiche(ids[nom], r.fiches.get(ids[nom], {}).get('t', 'organisation'), nom, s='Groupe ou société propriétaire de médias', note=propre(o.get('commentaire')) or None, liens=[['Source : Médias français, qui possède quoi', SOURCE['url']]])
    perdues = 0
    for f in ('personne-media', 'personne-organisation', 'organisation-organisation', 'organisation-media'):
        for l in tsv(f, lire):
            a, b = ids.get(propre(l['origine'])), ids.get(propre(l['cible']))
            if not a or not b:
                perdues += 1
                continue
            v, q = propre(l.get('valeur')).replace('.00%', ' %').replace('.', ',').replace('%', ' %').replace('  ', ' '), propre(l.get('qualificatif'))
            r.relation(a, 'propriete', b, None, None, ' '.join(x for x in [{'égal à': '', 'contrôle': 'contrôle', 'supérieur à': 'plus de', 'inférieur à': 'moins de'}.get(q, q), v] if x) or None)
    if perdues:
        r.notes.append(f'{perdues} liens de propriété sans acteur identifié ont été écartés.')
    if len(r.relations) < 150 and lire is None:
        raise ValueError('Volume anormal')
    return r
