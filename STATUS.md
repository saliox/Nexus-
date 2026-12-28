# État au 28 décembre 2026

## En ligne

- Accueil : éventail du registre (WebGL 2, une case par fiche), vue en branches au choix, repli écrit, recherche en direct, dictée, menu.
- Cinq vues : réseau, affaires, dates, carte des élus, synthèse. La fiche s'ouvre par-dessus le réseau.
- Collecte quotidienne : Assemblée nationale (2002 à aujourd'hui), Sénat et gouvernements (1959), Parlement européen (1979), HATVP lobbying et déclarations d'intérêts, Autorité de la concurrence (2009), parrainages 2017 et 2022, propriétaires de médias (édition de décembre 2024), sondages électoraux depuis 2016, votes nominatifs à l'Assemblée depuis 2012, comptes des partis (CNCCFP), candidatures 2027 (Hémicycle), résultats 2022, affirmations vérifiées (franceinfo).
- Pages : votes des lois par groupe et par député, présidentielle 2027 et comparateur, violences policières et usage de la force, affirmations vérifiées, dossiers, sondages, médias, chiffres, chemins.
- Tests : 120 sur la collecte, une attaque simulée du site (`tests/securite.mjs`), environ 100 par moteur sur le site, accessibilité automatique (axe), stabilité du chargement.

- Fonctions de direction d'entreprise (418) et marchés publics par entreprise (3 637 entreprises), sans total en euros.
- Contrôle mensuel (`controle.yml`) : liens morts, dossiers à revérifier, sources silencieuses, un ticket par problème.

- Votes loi par loi pour chaque élu, groupe et parti : Assemblée (2012), Sénat (2012, complété chaque nuit), Parlement européen (2019). Position de chaque groupe sur chaque loi, votes de nuit, veilles d'interruption, scrutins peu suivis.
- Article 49.3 depuis 1958, rattaché aux gouvernements, aux Premiers ministres et aux partis.
- Voyages et cadeaux déclarés par les parlementaires, répertoire de l'influence étrangère (HATVP).
- Médias : propriétaires, décisions de l'Arcom, temps de parole par antenne.
- Enquêtes et fuites de documents : `redaction/fuites.json`, six fiches.
- Autorités : concurrence avec les recours, AMF, CNIL, conventions judiciaires. Comptes de campagne par élu.
- Sondages : tous les commanditaires nommés dans la notice, chaque hypothèse et chaque duel, personnes sans réponse, noms ajoutés ou retirés entre deux vagues, mises au point officielles. Lecture automatique, version 3 : les notices d'avant 2026 sont relues par paquets de 400 par jour.
- Pauvreté par commune avant le changement de méthode de l'Insee : `pauvrete.py`, série close (2014, 2017, 2021).
- 315 dossiers rédigés, dont tous les ministres jugés par la Cour de justice de la République (`collection: cjr`). Les affaires sont en haut de la fiche de chaque personne, parti ou entreprise, avec l'étape exacte et la réponse.
- Condamnations par parti (`casier.py`, page `#/condamnations`) : totaux tirés de Casier Politique, relus chaque semaine. Le fichier de la source est nominatif : Nexus n'en garde aucun nom. Règle : jamais de liste de noms dans `collecte/sonde.py`, qui est public.
- Contenu des déclarations d'intérêts (892 élus et ministres reconnus), actions déclarées dans 36 grandes sociétés.
- Élus locaux : 34 845 maires, 4 049 conseillers départementaux, 1 749 conseillers régionaux, 1 224 responsables d'intercommunalité.
- Réserve parlementaire de 2013 à 2017, bénéficiaire par bénéficiaire. Questions des députés depuis 2022 (43 455) et textes identiques. Présence en commission depuis 2022.

- Programmes et votes : douze sujets, quatre programmes de 2024, vote de chaque groupe et de chaque député (`redaction/programmes.json`).
- Amendements de l'Assemblée (17e et 16e législatures) et du Sénat (depuis juin 2022) : origine déclarée par le député, textes identiques. Table des organisations : `redaction/origines.json`.
- Surveillance et libertés : treize lois expliquées (`redaction/libertes.json`).
- Référendums : dix votes nationaux depuis 1958, carte de 1992, 2000 et 2005, votes d'avant 1958, consultations d'un territoire, initiatives partagées (`redaction/referendums.json`).
- Conseil constitutionnel (fonds CONSTIT), aides à la presse, subventions de l'État aux associations, cabinets de conseil.
- Résultats des législatives 2022 et 2024, sénatoriales 2026. Propositions de loi, rapports et déports des députés. Pétitions. Aides de l'ADEME. Lobbying à Bruxelles et réunions de la Commission.

- Comptes et égalité (`finances.py`, `egapro.py`), Transparence Santé (`sante.py`), rappels de produits (`rappels.py`), CADA (`cada.py`), commissions d'enquête (`enquetes.py`), présidentielles depuis 1965 (`presidentielles.py`), municipales 2026 (`municipales.py`), reliés par `relier_public.py`.

- Argent public (`argent_ue.py`, `operateurs.py`, `ccomptes.py`, `communes.py`) et émissions (`climat.py`), reliés par `relier_argent.py`, qui calcule aussi l'accord entre groupes (`votes/accords.json`). Pages dans `app/budget.js` et `app/accords.js`.
- Chiffres nationaux : dette, chômage et croissance (`insee.py`), corruption jugée (`probite.py`), départements et régions (`collectivites.py`), logements sociaux (`logement_social.py`), reliés par `relier_france.py`. Pages dans `app/france.js`. Aide dans `app/guide.js` : guide et lexique.
- Ma commune (`app/commune.js`) : eau (`eau.py`), délinquance (`delinquance.py`), votes et circonscription (`vote_commune.py`), assemblés par `relier_communes.py`. Comparaison européenne et dépense publique (`voisins.py`), lobbying par sujet (`relier_lobbying.py`) : pages dans `app/pays.js`.
- Vie locale (`vie_locale.py`, Insee et ventes immobilières), écoles (`ecoles.py`), Cour européenne (`cedh.py`), patrimoine des ministres (`patrimoine.py`), décrets attendus (`application_lois.py`), niches fiscales (`niches.py`), assemblés par `relier_vie.py`, qui calcule aussi le portrait des élus, les réponses des ministères et les nouveautés. Pages dans `app/gouv.js` et `app/vivre.js`.
- Vie pratique, santé, prisons, nominations (25 décembre, soir) : `medecins.py`, `impots_locaux.py`, `proximite.py`, `votes_passes.py`, `prisons.py`, `sages.py`, `acpr.py`, `nominations.py`, assemblés par `relier_proche.py`. Pages dans `app/proche.js`, `app/societe.js` et `app/nommer.js`. Textes suivis à la main : `redaction/remunerations.json` et `redaction/syndicats.json`, à relire chaque année.
- Vie quotidienne et monde (26 décembre) : `carburants.py`, `hygiene.py`, `route.py`, `vacants.py`, `sols.py`, `fibre.py`, `ehpad.py`, `prix.py`, `immigration.py`, `trains.py`, `onu.py`, `prisons_lieux.py`, `cjip_env.py`, assemblés par `relier_autour.py`. Pages dans `app/autour.js`, `app/vie.js`, `app/monde.js` et `app/societe.js`. Textes : `aides-entreprises.json`, `conventions-environnement.json`, `onu.json`.
- Actualité judiciaire : les pages de rubrique de franceinfo (`/politique/affaire/`, `/politique/front-national/`, `/societe/justice/`…) se lisent depuis la sonde et donnent les suites les plus récentes. À relire à chaque séance.
- Communiqués officiels de justice : `tribunal-de-paris.justice.fr/75/communiques-de-presse` (tribunal), `-0` (parquet financier), `-et-discours` (parquet), `cours-appel.justice.fr/paris/communiques-de-presse`. À relire à chaque séance : première source des nouveaux dossiers.

## En cours

- Affaires visant des responsables politiques : 159 dossiers citant une personne, publiés avec l'accord du propriétaire. Le 23 décembre 2026, il a aussi donné un accord général pour les suivantes, « du moment que c'est sourcé et vérifié ». Chaque nouvelle affaire lui est signalée. L'accord au cas par cas reste nécessaire pour un policier ou un gendarme.
- Programmes et votes : ajouter les programmes de 2027 quand ils seront publiés, avec les mêmes sujets pour tous.
- Mise à jour planifiée : elle marche. Le 26 décembre, elle est partie seule à 5 h 49 UTC et a réussi en 28 minutes. Entre le 25 décembre à 14 h 19 et le 26 à 5 h 49 UTC, cinq passages sont partis, pour 48 créneaux par jour. GitHub en saute donc la plupart, et les retards vont jusqu'à 3 h 15 au moins (créneau de 23 h 53 au plus tard, parti à 3 h 08). Quatre passages n'avaient rien à faire et se sont arrêtés aussitôt. Le relais indépendant reste utile en secours : sa minuterie est à régler (Wait timer de l'environnement « relais », 120 minutes).
- AMF : site rouvert le 28 décembre 2026. La collecte est revenue à la normale le même jour (96 décisions lues, pages inchangées). Les 97 sources répondent.

## Prochaines actions

1. Revérifier le dossier MoDem début janvier (délai de pourvoi) et le dossier FN-RN après le 4 mars 2027. Vérifier le caractère définitif de la condamnation de Jérôme Cahuzac, les pourvois d'Olivier Dussopt et de Gaël Perdriau, la décision du juge pour Alexis Kohler, l'état de l'enquête sur Fabien Roussel, l'issue des appels d'Alain Griset, l'appel de Sophia Chikirou, la décision sur un procès des comptes de campagne 2017 de LFI, les enquêtes sur McKinsey, le jugement de Rachida Dati (21 janvier 2027), la suite de l'information judiciaire sur Édouard Philippe.
2. Présidentielle : passer à la liste officielle le 19 mars 2027 (à confirmer : le vote a été avancé d'une semaine le 23 décembre 2026), programmes, soutiens.
3. Présidentielle : remplacer les dates « à confirmer » de `redaction/presidentielle.json` par celles du décret de convocation, attendu avant le 31 janvier 2027.
4. Surveillance et libertés : résumer les décisions 2015-713 et 2023-850, et finir la lecture de la 2025-885.
5. Dossiers du 24 décembre à revérifier d'ici fin janvier : appels éventuels (Hassan, Placé, Guerriau, Chalus, Bridey, Casino, SIEAM, Yves Rocher, TotalEnergies), jugement de Vincent Bolloré, enquêtes Lang, Bagayoko, Szpiner, Dati 2025, panthéonisations, 13-Novembre. Sondages de l'Élysée (jugement du 21 janvier 2022) : chercher l'arrêt d'appel avant d'écrire.
6. Dossiers de la quatrième version du 24 décembre à revérifier : pourvoi de Didier Robert, appels de Sébastien Delogu et de Jean-Christophe Lagarde, procès de François Asselineau et de l'incendie de Wintzenheim (25 janvier au 10 février 2027), enquêtes sur Christian Estrosi et Éric Ciotti, Damien Abad, Kick, Altice.
7. Dossiers du 25 décembre à revérifier : enquêtes (fuites vers le RN, groupe Identité et démocratie, Chenu, Beaurain, Vassal, Morano, Fedorova, Moudenc), jugement d'Hubert Falco sur la métropole, arrêt de la rue d'Aubagne, appels de Marie-France Lorho, Karl Olive, Nathalie Elimas, Yves Foulon, Esther Benbassa, pourvois éventuels de Laetitia Avia, Marc-Étienne Lansade, Jean-Pierre Bechter et Jean-Christophe Cambadélis. Vincent Bolloré : jugement le 25 mars 2027. Gaël Perdriau : décision le 30 décembre 2026.
8. Dossiers du 25 décembre au soir à revérifier : arrêt d'appel Laporte et Altrad (audience de septembre 2026), suite de la mise en examen de Muriel Pénicaud, pourvois Levothyrox, second pourvoi de Jean-Marc Morandini, appel du parquet dans l'affaire Deliveroo, appels de Paprec, instruction Telegram, appel dans le dossier Branco, enquête de Noisy-le-Sec, recours de Teddy Riner. Usage de la force : appel éventuel dans l'affaire de Sevran.
9. Dossiers du 26 décembre à revérifier : arrêt Degallaix (28 janvier 2027), indemnités Primel (9 février 2027), appels éventuels de Locacil et de Sappe, enquêtes TikTok, Pegasus, Imerys, L'Oréal, Decathlon et Thales.
10. Audit du 26 décembre : 71 dossiers reposent sur une seule source et 29 dossiers citant une personne n'ont pas sa réponse, car les documents lus ne la donnent pas. À compléter au fil de l'eau. Le fichier réutilisable des propriétaires de médias date de décembre 2024 : `redaction/medias.json` le corrige à la main, à relire à chaque nouvelle édition de la carte (Acrimed et Le Monde diplomatique, en décembre).
11. Sources à retenter : Géorisques (catastrophes naturelles, pollutions industrielles) et aides d'État, en maintenance le 25 décembre. L'OFB refuse le téléchargement des ventes de pesticides (403).
11. Avis de la HATVP sur les passages du public au privé : la recherche du site refuse la lecture automatique (403).
12. DGCCRF : le site refuse la lecture automatique (403). Demander un accès ou un jeu de données ouvert.

## Dépend du propriétaire

- Sécurité du dépôt (Settings) : double authentification faite le 25 décembre. Restent la règle interdisant d'effacer ou de réécrire la branche `main`, signalement privé des failles, détection des secrets.
- Renommer le dépôt en « Nexus » (Settings, General, Repository name) : l'environnement de Claude n'en a pas le droit.
- Mentions légales : contact indiqué, « saliox ». Une adresse électronique serait utile.
- Relecture juridique avant de publier des affaires visant des personnes physiques.
- Relire les dossiers et la page sur l'usage de la force : aucun n'est encore relu par une personne.
- Pages : passer la source de publication à « GitHub Actions » évitera de stocker les données générées dans l'historique.
- Clé gratuite de l'API Google Fact Check : ajouterait AFP Factuel, 20 Minutes et d'autres médias aux vérifications.

## Non testé

Aucun appareil réel, dictée réelle comprise. Les tests sont automatiques ou simulés.
