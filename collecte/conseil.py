"""Cabinets de conseil les plus présents dans la commande publique. Liste tenue à la main, numéros vérifiés dans l'Annuaire des entreprises le 23 décembre 2026.
Leurs contrats sont ensuite comptés par le collecteur des marchés publics."""
import json, urllib.parse
from commun import Recolte, telecharger, texte

SOURCE = {'titre': 'Cabinets de conseil suivis', 'editeur': 'Nexus, d’après l’Annuaire des entreprises', 'licence': 'Licence Ouverte 2.0', 'url': 'https://annuaire-entreprises.data.gouv.fr/', 'frequence': 'liste tenue à la main'}
S, I = 'Conseil en stratégie et organisation', 'Conseil et services informatiques'
CABINETS = {'722055738': ('Boston Consulting Group (BCG)', S), '332642214': ('Bain & Compagnie', S), '353439144': ('Roland Berger', S), '479766800': ('Capgemini Consulting (Capgemini Invent)', S), '323912998': ('Eurogroup Consulting', S), '401948245': ('Deloitte Conseil', S), '348006446': ('EY Consulting (Ernst & Young Advisory)', S),
            '903526168': ('KPMG Advisory', S), '338112733': ('PwC Advisory', S), '423507730': ('Sia Partners', S), '344962246': ('Oliver Wyman', S), '443021241': ('BearingPoint France', S), '814840575': ('Citizing', S), '422993154': ('Colombus Consulting', S), '672040896': ('Julhiet Sterwen', S), '352885925': ('Algoé', S), '439291618': ('Kéa & Partners', S),
            '448747360': ('ADIT', S), '534268677': ('Espelia', S), '632013843': ('Grant Thornton', S), '530634906': ('Mawenzi Partners', S), '323069484': ('Finance Consult', S), '802977447': ('Yce Partners', S), '510310857': ('Nuova Vista', S), '494745979': ('Advancy', S), '523166304': ('Alixio', S), '377550249': ('Wavestone', S), '732075312': ('Accenture', S),
            '352033914': ('mc2i', I), '440697712': ('Onepoint', I), '481088789': ('Talan Consulting', I), '403578198': ('Publicis Sapient France', I), '402968655': ('Devoteam', I), '385365713': ('Inetum', I), '479766842': ('Capgemini Technology Services', I), '326820065': ('Sopra Steria Group', I), '702042755': ('CGI France', I)}


def mckinsey():
    """La filiale française n'apparaît pas en tête des réponses : on retient la seule entité active qui déclare des salariés."""
    L = [json.loads(texte(telecharger('https://recherche-entreprises.api.gouv.fr/search?' + urllib.parse.urlencode({'q': 'mckinsey company inc france', 'per_page': 25, 'page': n, 'etat_administratif': 'A'}))))['results'] for n in (1, 2, 3)]
    L = [x for P in L for x in P if x['nom_complet'].upper().startswith(('MCKINSEY', 'MC KINSEY')) and x.get('tranche_effectif_salarie') not in (None, 'NN', '00')]
    if len(L) != 1: print('McKinsey :', [(x['siren'], x['nom_complet'], x.get('tranche_effectif_salarie')) for x in L])
    return {L[0]['siren']: ('McKinsey & Company France', S)} if len(L) == 1 else {}


def collecter():
    r, C = Recolte(), dict(CABINETS)
    try: C.update(mckinsey())
    except Exception as e: r.notes.append(f'McKinsey non retrouvé : {type(e).__name__}')
    for s, (n, g) in C.items(): r.fiche(f'siren-{s}', 'organisation', n, s=g, liens=[['Annuaire des entreprises', f'https://annuaire-entreprises.data.gouv.fr/entreprise/{s}']])
    r.annexes['cabinets'] = {s: list(x) for s, x in C.items()}
    r.notes.append(f'{len(C)} cabinets suivis')
    return r
