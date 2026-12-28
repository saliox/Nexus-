# Technique

## Architecture

- Site statique, modules ES, aucune dépendance, aucune compilation. GitHub Pages sert la branche `main`.
- `collecte/` : un fichier par source, bibliothèque standard Python. Chaque collecteur rend `fiches`, `relations`, `notes`, `annexes`. En cas de panne, la dernière version valide est reprise du cache.
- `collecte/construire.py` : réunit, rapproche, écrit `donnees/`. `collecte/verifier.py` : bloque la publication.
- `collecte/relier.py` : rattache les sources du lot 3 (Sénat, 49.3, voyages, Arcom, influence étrangère, vagues de sondages). `collecte/pays.py` : pays d'un lieu écrit librement.
- `redaction/` : ce qui est écrit à la main, avec sources (`dossiers/`, `fuites.json`, `usage-force.json`, `declarations-publiques.json`, `presidentielle.json`).
- `app/app.js` : routes et fiches. `app/eventail.js` : éventail de l'accueil. `app/vivant.js` et `app/rendu.js` : vue en branches, chargée à la demande. `app/vues.js` : dates, carte, synthèse. `app/votes.js`, `app/public.js`, `app/reseau.js` : chargés à la demande.

## Décisions

- Pas de cadriciel : 45 Ko de JavaScript compressé, et rien à mettre à jour.
- WebGL 2 pour l'accueil : 14 000 cases dessinées en un appel, noms ajoutés au zoom sur un canevas 2D, impossible en SVG sur téléphone. Repli écrit, et équivalent texte toujours présent.
- Fiches réparties en 256 fichiers par FNV-1a, même calcul en Python et en JavaScript.
- Deux fiches de personnes ne sont réunies que si la date de naissance et le nom concordent.
- Politique de sécurité : `default-src 'self'`. Pas de style ni de script écrit dans le HTML.

## Identifiants

`an-` Assemblée, `senat-` Sénat, `pe-` Parlement européen, `siren-` entreprises, `gouv-` gouvernements, `min-` ministres sans fiche parlementaire, `cand-` candidats sans autre identifiant, `prop-` et `media-` propriétaires et médias, `sondage-`, `dossier-`.

## Sources

Voir la page Méthode du site : la liste, la licence et l'état sont calculés à chaque mise à jour.

## Publication

Avant chaque envoi qui touche `app/`, `pages/` ou `index.html` : `node tests/coquille.mjs --ecrire`. La version du cache est l'empreinte des fichiers ; les tests refusent un oubli. En ligne, le réseau passe toujours avant le cache, qui sert hors ligne ou après 3,5 secondes sans réponse. `tests/maj.mjs` rejoue un visiteur bloqué sur une ancienne version.

`v1` pour préparer, `main` pour publier. Tests sur Chromium, Firefox et WebKit, puis axe. Le robot committe `donnees/` et demande la mise en ligne.

## Données sur les élus (décembre 2026)

- `interets.py` lit `declarations.xml` (86 Mo) et ne garde que les déclarations d'intérêts (types DI). `elus_locaux.py`, `reserve.py`, `questions.py`, `agenda.py` (présence). `relier_elus.py` les rattache par identifiant, ou par nom et date de naissance.
- Sorties : `interets/`, `reserve/`, `questions/` découpés comme les fiches (`part(id)`), `locaux/` par département ou région, plus un fichier de liste par page.
- `particuliers.py` interroge l'Annuaire des entreprises pour chaque nom qui ressemble à celui d'une personne et retire les entrepreneurs individuels.
- `lisible.py` rend la casse et les accents aux noms en capitales, à partir des mots déjà écrits normalement dans les données.
- `verifier.py` bloque la mise en ligne si une adresse électronique, un téléphone, une date de naissance ou un conjoint apparaît dans ces fichiers.
- Le bloc « Affaires et enquêtes » vient du champ `aff` de chaque fiche, écrit par `construire.dossiers` à partir des dossiers rédigés.

## Textes et argent public (décembre 2026)

- `amendements.py` lit l'archive complète (390 Mo compressés, écrite sur disque) et garde trois choses : le nombre par député, les phrases qui nomment une origine, les textes identiques déposés par au moins trois groupes. La 16e législature, terminée, n'est lue qu'une fois. Adresse d'un amendement : `/dyn/{législature}/amendements/{texte}/{organe}/{numéro sans I- ni II-}`.
- `amendements_senat.py` lit la base Ameli du Sénat (270 Mo compressés, 1,2 Go de SQL) ligne par ligne, sans base de données : même règle que pour l'Assemblée, premier signataire seulement, relecture une fois par semaine. Adresse : `senat.fr/amendements/{commissions/}{session}/{texte}/Amdt_{numéro}.html`.
- `relier_textes.py` reconnaît les organisations : table `redaction/origines.json` d'abord, puis noms exacts et uniques du répertoire, sur ce que la table n'a pas déjà reconnu. Une fédération locale porte souvent le nom de la nationale.
- `votes.recompter` : la « position majoritaire » du fichier de l'Assemblée est fausse dans environ 3 % des cas (17e législature). Elle est recalculée d'après les votes nominatifs, y compris pour les législatures gardées en cache. `verifier.py` bloque toute position contraire au décompte.
- `relier_programmes.py` joint `redaction/programmes.json` (écrit à la main, page citée) et les scrutins. Un numéro de scrutin qui ne correspond plus à la date attendue arrête la construction.
- `constit.py` : fonds complet une fois, puis les ajouts. `presse.py`, `associations.py`, `conseil.py` : jeux annuels ou liste tenue à la main.
- `locaux/noms/{deux lettres}.json` : index de recherche des élus locaux, chargé seulement si la recherche principale donne peu de résultats.
- `sonde.py` sert à regarder une source avant d'écrire son collecteur. Elle ne publie rien.

## Élections, travail législatif, Bruxelles (24 décembre 2026)

- `elections.py` : fichiers du ministère de l'Intérieur sur data.gouv.fr, lus une fois (cache). `initiatives.py` : dossiers législatifs de l'Assemblée, une archive par législature ; une législature close n'est lue qu'une fois. `petitions.py`, `ademe.py` : fichiers CSV entiers, chaque jour. Déports : dans l'archive de `assemblee.py`.
- `bruxelles.py` : registre européen (121 Mo de XML) et trois fichiers de réunions, lus au fil de l'eau avec `iterparse`. Le registre contient des caractères interdits en XML, remplacés par une espace avant lecture.
- `relier_registres.py` rattache tout aux fiches. Clés d'une fiche : `sco` (résultat), `ini` (compteurs, détail dans `initiatives/xx.json`), `dep`, `ade`, `bru`, `com`. Fichiers : `legislatives.json`, `petitions.json`, `deports.json`, `ademe.json`, `bruxelles.json`. Affichage : `app/registres.js`.
- `redaction/referendums.json` (textes, sources) et `redaction/referendums-departements.json` (ministère, 1992, 2000, 2005) sont joints par `relier_referendums.py` aux proclamations lues dans CONSTIT (`constit.referendum`, natures REF et RIP, cache `Z`). Un référendum proclamé mais pas encore rédigé s'affiche avec ses seuls chiffres.
- `redaction/libertes.json` (écrit à la main) est joint aux votes et aux décisions par `relier_programmes.libertes`. Une date de scrutin inattendue arrête la construction.
- `medias.py` lit le fichier de décembre 2024, puis applique `redaction/medias.json` : actionnaires partis, liens corrigés ou ajoutés avec leur source, rangs de fortune de 2025, chaînes arrêtées. Un média absent de la carte de 2025 garde la mention « (en 2024) ». Un nom qui n'existe pas dans la source arrête la collecte.
- `proprietaires.json` contient maintenant la liste des médias de chaque propriétaire : la page Médias n'ouvre plus des centaines de fiches.
- `theme.js` précharge les fichiers de l'accueil. Mesure sur téléphone simulé lent : affichage principal passé d'environ 2,5 s à 1,6 s. Un test refuse une page de plus de 520 Ko compressés.
- `donnees.yml` : le job `veille` arrête l'exécution si le relevé du jour existe déjà. Onze créneaux par jour, car GitHub ne garantit pas une exécution planifiée.
- Nouvelles sources du 24 décembre : chaque collecteur garde son propre cache ; `commun.frais` évite de relire une source avant l'échéance. `relier_public.py` réunit entreprises, rappels, laboratoires, CADA, commissions d'enquête, présidentielles et municipales. La table `ENSEIGNES` est faite à la main et contrôlée avec l'API Recherche d'entreprises : ne pas y mettre une filiale au nom du groupe.
- Argent public et émissions : `argent_ue.py` (système de transparence financière de la Commission, un classeur par an), `climat.py` (Ademe), `operateurs.py` (annexe du projet de budget), `communes.py` (comptes individuels), `ccomptes.py` (liste des publications, dix par page ; le site répond parfois trop tard, une page manquée est reprise la fois suivante). `relier_argent.py` les relie par numéro SIREN ou code de commune, écarte les erreurs d'unité et calcule `votes/accords.json`.
- Chiffres nationaux : `insee.py` lit quatre séries de la base macroéconomique (SDMX) ; `probite.py` les deux jeux de l'Agence française anticorruption (un nombre inférieur à cinq est masqué par la source et reste `null`) ; `collectivites.py` neuf agrégats de l'OFGL ; `logement_social.py` l'inventaire SRU. `relier_france.py` prépare `economie.json`, `probite.json`, `casier.json`, `collectivites.json`. `casier.py` lit un fichier nominatif (Casier Politique) et n'en garde que des totaux : ne jamais y ajouter de nom, ni dans le cache, ni dans les notes.
- Vie locale : `eau.py` (contrôle sanitaire, deux dernières années, un zip par an ; seuls les prélèvements non conformes sont relus dans le fichier des résultats), `delinquance.py` (SSMSI, communes et départements ; `ndiff` reste absent), `vote_commune.py` (lu une fois ; circonscription déduite des noms de candidats, uniques dans un département). `relier_communes.plus` écrit `communes/plus/<département>.json` et `communes-plus.json` après `resumer`, car il a besoin des élus en fonction.
- `voisins.py` lit 33 séries d'Eurostat (JSON-stat) ; une dimension restée ouverte arrête la lecture, sauf l'âge. `relier_lobbying.py` : la table `SUJETS` est faite à la main ; les mots sont publiés dans `lobbying/<sujet>.json`.
- `vie_locale.py` lit trois jeux de l'API Melodi de l'Insee (équipements, niveaux de vie, populations) et le fichier des ventes immobilières ; un prix médian n'est affiché qu'à partir de dix ventes. `ecoles.py` : un établissement dont la commune est inconnue est écarté ; Paris, Lyon et Marseille sont réunies par `relier_vie.ville`. `cedh.py` ne garde ni le nom de l'affaire ni celui du requérant. `patrimoine.py` ne lit que les déclarations de type `gouvernement` marquées « Livrée » et ne garde que des totaux : celles des parlementaires sont interdites de diffusion (article L.O. 135-2 du code électoral). `application_lois.py` échoue si un état inconnu apparaît.
- `nominations.py` : la base complète du Journal officiel (1,75 Go, débit du serveur 0,85 Mo/s) a été lue une seule fois. Les fichiers publiés `donnees/nominations/` servent de mémoire : `relire` reconstruit tout, puis seuls les fichiers du jour après `lu` sont ajoutés. Ne jamais supprimer ces fichiers. Sont écartés : carrières (juges, enseignants, militaires), naturalisations, sièges donnés au titre d'un syndicat. Aucun rapprochement avec les fiches : le nom seul ne suffit pas.
- `votes_passes.py` lit au fil de l'eau un fichier de 2,4 Go, une fois par version. `tableur.py` lit les .xlsx et .ods sans bibliothèque. `proximite.py` repère les colonnes par leur titre et place une police municipale par département et nom de commune. `prisons.py` compare le total aux nationalités et échoue si l'écart dépasse 2 %. `acpr.py` ne reprend jamais un particulier.
- Mise à jour : `veille.py` décide si une exécution planifiée doit collecter (relevé du jour absent, source en panne depuis six heures, site rouvert après maintenance). La journée de collecte commence à 4 h UTC. `construire.py` ne relit pas une source déjà lue dans la journée avec le même code (`sceau` : empreinte du collecteur, de ses dépendances et de `commun.py`) ; `--complet` ou l'option « complet » du lancement manuel relisent tout. `commun.Maintenance` : un code 503 dont la page parle de maintenance n'est pas retenté, et sa date de fin est lue si elle est écrite. Une récolte passe toujours par le JSON, même fraîche : pas de clé numérique ni de tuple dans `rec`. Avant de publier, `node tests/site.mjs chromium publication` ouvre chaque page avec les nouvelles données ; un échec bloque la publication. Après trois échecs en vingt heures, les passages planifiés s'arrêtent. Sécurité : `donnees.yml` sépare « collecte » (lecture seule, code extérieur permis) et « publier » (écriture, aucun code extérieur) ; le colis passe par `colis.py`. Toute nouvelle page affichée doit échapper ses textes avec `esc` et ses liens avec `lien` : `tests/securite.mjs` le vérifie. Relais : `relais.yml` attend sur la minuterie de l'environnement « relais », lance `donnees.yml` avec `relais=true` (même décision qu'un passage planifié), puis se relance. Sans minuterie, il s'arrête seul. `RELAIS: 'oui'` dans `donnees.yml` le fait repartir s'il s'est interrompu.
- `capital.json` : propriétaires directs de chaque média ou société, pour remonter la chaîne sans ouvrir les fiches.
- Une fonction de `construire.py` ne doit pas porter le nom d'un module importé : `test_noms_uniques` le vérifie.
- `pauvrete.py` lit les archives Filosofi de l'Insee : un classeur `.xls` pour 2014, des CSV ensuite. `xls.py` lit ce vieux format sans bibliothèque (valeurs seulement). L'Insee proscrit la comparaison avec 2023 (note d'accompagnement de Filosofi 2023) : les deux séries sont affichées à part.
- `sondages.analyser` : la troisième valeur d'une question vaut 1 pour un premier tour, 2 pour un duel de second tour, 0 sinon. Deux hypothèses se distinguent par leur liste de noms, car la question est souvent la même. La part sans réponse n'est gardée que si elle est lue pour toutes les hypothèses du même tour.
- Le blocage des sondages (`sondages.SILENCES`) doit suivre `calendrier.tours` de `redaction/presidentielle.json` : un test le vérifie.
- `dossiers.json` porte les formations (`f`), les étapes (`e`), les noms (`q`) et la collection (`c`) pour les filtres de la page.
- 26 décembre : `eurostat.py` est un outil commun (`tableau`) pour `prix.py` et `immigration.py`. `ehpad.py` réunit le dernier fichier de l'année d'avant et le plus récent : chaque fichier repart de zéro en janvier. `vacants.py` choisit le fichier des communes d'après son nom, pas d'après l'adresse. `cjip.py` relit tout quand `VERSION` change, et ne publie les montants que si les témoins relus à la main sont justes.
- `cjip_env.py` lit l'encadré officiel de chaque convention. La phrase affichée vient de `redaction/conventions-environnement.json`, écrite à la main. Les exploitations agricoles (GAEC, EARL, SCEA) sont écartées : elles portent souvent le nom d'une famille.
- `redaction/onu.json` : titres traduits, et notes de contexte avec leur source pour les votes que le titre rend trompeurs.
- Les paramètres d'adresse qui servent de clé passent par `Object.hasOwn`. L'attaque simulée du 26 décembre a trouvé cinq textes non protégés dans les nouvelles pages, corrigés avant la mise en ligne.
