# Nexus France

Qui est lié à qui dans la vie publique française, et quel document le prouve.

Site : https://saliox.github.io/Nexus-/

Observatoire citoyen indépendant. Les données viennent de registres officiels, téléchargés et contrôlés chaque jour par GitHub Actions. Aucun serveur, aucun service payant, aucun traceur.

## Comment ça marche

- `collecte/` : un programme Python par source, sans dépendance. `construire.py` assemble, `verifier.py` bloque la publication au moindre défaut.
- `redaction/dossiers/` : dossiers rédigés, une source par affirmation.
- `donnees/` : fichiers générés. Ne jamais les modifier à la main.
- `app/`, `pages/`, `index.html` : le site, sans étape de compilation.
- `tests/` : collecteurs, puis site sur Chromium, Firefox et WebKit, avec contrôle d'accessibilité.

## Lancer en local

    python3 collecte/construire.py && python3 collecte/verifier.py
    python3 -m http.server

Règles éditoriales : [METHODOLOGIE.md](METHODOLOGIE.md). État et suite : [STATUS.md](STATUS.md).
