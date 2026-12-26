"""Conventions judiciaires pour des atteintes à l'environnement : pollution, eau, déchets, espèces. Une convention éteint les poursuites contre une amende : ce n'est pas une condamnation."""
import re, time
from html import unescape
from urllib.parse import quote, unquote, urljoin

from cjip import montants, pdf
from commun import Recolte, frais, propre, telecharger, texte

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
