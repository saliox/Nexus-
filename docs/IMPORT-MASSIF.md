# Import massif Nexus France

Objectifs de couverture (non atteints) : 500 dossiers, 500 affaires, 500 groupes, 500 représentants d'intérêts, 500 responsables publics, 5000 relations documentées. Aucun quota de personnes suspectées.

Priorité : jeux de données ouverts HATVP, Assemblée nationale, Sénat, CNCCFP, décisions CNIL, Autorité de la concurrence, AMF, ACPR, DGCCRF, RappelConso. Utiliser les API et téléchargements officiels, vérifier les licences, conserver identifiants, dates et URL exactes. Importer les organisations et mandats indépendamment des affaires. Ne pas assimiler lobbying légal à une infraction.

Pipeline : téléchargement -> validation du schéma -> normalisation -> déduplication -> contrôle des sources -> publication. En cas d'échec conserver la dernière version valide. Pour les affaires, distinguer les rôles (autorité, plaignant, personne mise en cause, sanctionné), les étapes de procédure, recours et corrections. Ne pas publier de coordonnées privées. Les articles de presse sont indexés par lien, date, titre et résumé original, sans reproduction intégrale.

Tests : identifiants uniques, liens valides, dates, références existantes, absence de relations orphelines, contrôle des champs privés, tests de recherche. Afficher les compteurs réels et la couverture par source, jamais les objectifs comme données acquises.
