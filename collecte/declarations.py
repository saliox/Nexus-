"""HATVP : existence et lien des déclarations d'intérêts publiées. Les déclarations de patrimoine sont exclues."""
from commun import Recolte, iso, lire_csv, norm, propre, telecharger

URL = 'https://www.hatvp.fr/livraison/opendata/liste.csv'
SOURCE = {'titre': 'Déclarations d’intérêts des responsables publics', 'editeur': 'Haute Autorité pour la transparence de la vie publique', 'licence': 'Licence Ouverte 2.0',
          'url': 'https://www.hatvp.fr/consulter-les-declarations/', 'frequence': 'quotidienne'}


def collecter(octets=None):
    r = Recolte()
    L = lire_csv(octets or telecharger(URL), ';', ['prenom', 'nom', 'type_mandat', 'type_document', 'date_publication', 'url_dossier'])
    D = {}
    for x in L:
        t = norm(x['type_document'])
        # di, dia, dim, diam... : intérêts. dsp, dspm, dspfm : patrimoine, jamais repris (art. L.O. 135-2 du code électoral).
        if t.startswith('di') and x['url_dossier'].startswith('/pages_nominatives/'):
            d = D.setdefault(x['url_dossier'], {'nom': propre(x['nom']), 'prenom': propre(x['prenom']), 'mandats': set(), 'n': 0, 'date': None})
            d['mandats'].add(propre(x['type_mandat']))
            if p := iso(x['date_publication']):
                d['n'] += 1
                d['date'] = max(d['date'] or '', p)
    r.annexes['declarations'] = {u: {**d, 'mandats': sorted(d['mandats'])} for u, d in D.items()}
    return r
