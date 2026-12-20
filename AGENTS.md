# Instructions pour Codex

## Projet
MVP de DLP multimédia en une semaine. Lire docs/MVP.md (périmètre) et docs/SUJET.md
(sujet complet). En cas de conflit, docs/MVP.md prévaut. Ne pas implémenter ce qui
est listé « hors périmètre ».

## Stack et commandes
- Python 3.12.3, FastAPI, PyTorch (CPU), Tesseract, MLflow, pytest, ruff
- Installer : pip install -r requirements.txt
- Tests : make test — Lint : make lint — Lancer l'API : make run

## Règles
- Données exclusivement synthétiques, jamais de vraies données personnelles.
- Secrets uniquement via variables d'environnement (.env), jamais dans le code.
- Les journaux et alertes ne contiennent jamais d'entité sensible en clair (masquer).
- Valider les fichiers reçus : type réel, taille et dimensions maximales.
- Chaque module a des tests pytest ; ne pas modifier les tests pour les faire passer.
- Respecter docs/CONTRATS.md pour les schémas d'API et d'événements.
- Ne modifier que les fichiers du lot demandé ; signaler si un autre module doit changer.
- Petits commits, messages clairs. Ne jamais pousser sur main directement.
- Ne rien installer ni télécharger sans me le dire d'abord.
