"""Les prix de tous les jours : combien coûte aujourd'hui ce qui coûtait 100 € avant. Indices mensuels de l'Insee transmis à Eurostat."""
from datetime import date

from commun import Recolte, frais
from eurostat import lignes, tableau

SOURCE = {'titre': 'Indice des prix à la consommation harmonisé', 'editeur': 'Eurostat, d’après l’Insee', 'licence': 'Réutilisation autorisée avec mention de la source', 'url': 'https://ec.europa.eu/eurostat/fr/web/hicp/database', 'frequence': 'mensuelle'}
VERSION, JOURS, DEBUT = 1, 6, '2015-01'
P = [('Alimentation', [('CP01113', 'Pain et boulangerie'), ('CP01115', 'Pâtes et couscous'), ('CP01122', 'Viande fraîche'), ('CP01125', 'Charcuterie et préparations de viande'), ('CP01131', 'Poisson frais'), ('CP01148', 'Œufs'), ('CP01145', 'Fromage'), ('CP01142', 'Lait'), ('CP01146', 'Yaourts'), ('CP01152', 'Beurre'), ('CP01151', 'Huiles végétales'), ('CP0116', 'Fruits'), ('CP0117', 'Légumes et pommes de terre'), ('CP01181', 'Sucre'), ('CP01185', 'Chocolat'), ('CP01220', 'Café'), ('CP01250', 'Eau en bouteille'), ('CP01260', 'Sodas'), ('CP01192', 'Alimentation pour bébé'), ('CP01191', 'Plats préparés')]),
     ('Logement et énergie', [('CP04110', 'Loyer'), ('CP04510', 'Électricité'), ('CP04521', 'Gaz de ville'), ('CP04530', 'Fioul'), ('CP04542', 'Bois et granulés'), ('CP04411', 'Eau du robinet'), ('CP04420', 'Ordures ménagères'), ('CP12130', 'Assurance habitation')]),
     ('Se déplacer', [('CP07221', 'Gazole'), ('CP07222', 'Essence'), ('CP07111', 'Voiture neuve'), ('CP07112', 'Voiture d’occasion'), ('CP07230', 'Entretien et réparation'), ('CP12141', 'Assurance auto'), ('CP07311', 'Train'), ('CP07321', 'Bus et car'), ('CP07332', 'Avion, vols internationaux'), ('CP07242', 'Péage')]),
     ('Santé et famille', [('CP06111', 'Médicaments'), ('CP06131', 'Lunettes'), ('CP12120', 'Complémentaire santé'), ('CP13301', 'Garde d’enfants'), ('CP13302', 'Maison de retraite'), ('CP09450', 'Vétérinaire')]),
     ('Vie quotidienne', [('CP02301', 'Cigarettes'), ('CP02130', 'Bière'), ('CP02121', 'Vin'), ('CP0312', 'Vêtements'), ('CP0321', 'Chaussures'), ('CP08320', 'Téléphone mobile'), ('CP08330', 'Internet'), ('CP08392', 'Vidéo en ligne'), ('CP07411', 'Timbre et courrier'), ('CP09721', 'Journaux'), ('CP09719', 'Livres'), ('CP11111', 'Restaurant'), ('CP11201', 'Hôtel'), ('CP13131', 'Coiffeur'), ('CP09610', 'Cinéma et spectacles')])]


def collecter(cache=None):
    r = Recolte()
    if not frais(cache, VERSION, JOURS):
        codes = ['TOTAL', 'CP01'] + [c for _, L in P for c, _ in L]; S = {}
        for i in range(0, len(codes), 20):
            for c, v in lignes(tableau('prc_hicp_minr', f'unit=I25&sinceTimePeriod={DEBUT}&' + '&'.join(f'coicop18={c}' for c in codes[i:i + 20]))): S.setdefault(c['coicop18'], {})[c['time']] = v
        fin = max(S['TOTAL']); mois = sorted(S['TOTAL'])
        if len(S) < 45 or len(mois) < 120: raise ValueError(f'{len(S)} produits, {len(mois)} mois')
        # une valeur par an, la même saison que le dernier mois publié, et le détail des trois dernières années
        garde = [m for m in mois if m[5:] == fin[5:] or m >= f'{int(fin[:4]) - 3}{fin[4:]}']
        cache = {'version': VERSION, 'le': date.today().isoformat(), 'mois': garde, 'fin': fin, 'S': {c: [x.get(m) for m in garde] for c, x in S.items() if x.get(fin) is not None}, 'P': [[t, [[c, n] for c, n in L if S.get(c, {}).get(fin) is not None]] for t, L in P]}
    r.annexes['cache'] = cache; r.notes.append(f"{sum(len(L) for _, L in cache['P'])} produits et services, jusqu’à {cache['fin']}"); return r
