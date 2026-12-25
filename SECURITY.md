# Sécurité

## Signaler une faille

Utilise le formulaire privé : https://github.com/saliox/Nexus-/security/advisories/new. S'il n'est pas encore ouvert, crée un ticket qui dit seulement « faille de sécurité à signaler », sans détail : https://github.com/saliox/Nexus-/issues/new.

Ne mets jamais de donnée personnelle dans un ticket : ils sont publics.

## Ce qui protège le lecteur

- Aucun compte, aucun cookie, aucune mesure d'audience, aucun fichier chargé depuis un autre site.
- Une politique de contenu stricte sur toutes les pages : seuls les scripts de Nexus peuvent s'exécuter.
- Les sites ouverts depuis Nexus ne savent pas que tu viens d'ici, et les liens sont chiffrés.
- Nexus masque son contenu s'il est affiché à l'intérieur d'un autre site.

## Ce qui protège les données

- Tout ce qui vient d'une source est traité comme du texte. `tests/securite.mjs` piège chaque texte et chaque lien, puis ouvre toutes les pages.
- La tâche qui lit les sites externes ne peut pas modifier le dépôt. Une seconde tâche, qui n'installe rien, contrôle le colis reçu (`collecte/colis.py`) puis publie.
- Avant chaque publication, chaque fichier est contrôlé : ni courriel, ni téléphone, ni numéro bancaire ou de sécurité sociale, ni balise active.
- Les outils de GitHub sont fixés par leur empreinte exacte.

## Limites

- GitHub Pages ne permet pas d'ajouter des en-têtes HTTP. La protection contre l'affichage dans un autre site repose donc sur un script : elle ne couvre pas les pages de dossiers à partager.
- Une source officielle piratée pourrait publier une fausse information crédible. Aucun contrôle automatique ne peut le voir : chaque information renvoie donc à sa source.
