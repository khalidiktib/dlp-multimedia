# DLP multimédia

Ce projet est un MVP de prévention des fuites de données pour les images et documents.
Il classe les fichiers, lit leur texte et repère des entités sensibles avec des données synthétiques.
Une politique décide d’autoriser, d’alerter, de mettre en quarantaine ou de bloquer.
Le service ajoute et extrait aussi un tatouage numérique et émet des événements SIEM masqués.
Le périmètre fonctionnel est décrit dans [docs/MVP.md](docs/MVP.md).

## Outils et versions

Les versions testées ci-dessous viennent de `versions.txt`. Le minimum accepté est le plancher retenu pour reproduire cet environnement ; les dépendances Python du projet ne sont pas toutes épinglées dans `requirements.txt`.

| Outil | Version testée | Minimum accepté | Pourquoi |
|---|---:|---:|---|
| Python | 3.12.3 | 3.12.3 | API, pipeline, scripts et tests. |
| Node.js (Codex seulement) | 26.15.1 | 26.15.1 | Exécuter l’outil Codex en ligne de commande dans WSL. |
| npm (Codex seulement) | 11.21.3 | 11.21.3 | Installer Codex en ligne de commande. |
| Git | 2.43.0 | 2.43.0 | Cloner le dépôt et travailler avec branches et PR. |
| Docker Engine | 29.8.2 | 29.8.2 | Exécuter les services conteneurisés. |
| Docker Compose | 5.6.0 | 5.6.0 | Orchestrer l’API, PostgreSQL, MLflow et le profil SIEM. |
| Tesseract | 5.3.4 | 5.3.4 | OCR en français et en anglais ; les langues `fra` et `eng` doivent être installées. |
| FastAPI | 0.168.3 | 0.168.3 | Fournir l’API HTTP. |
| Uvicorn | 0.58.0 | 0.58.0 | Servir l’application FastAPI. |
| NumPy | 2.5.5 | 2.5.5 | Calculs numériques et traitement d’image. |
| SciPy | 1.18.1 | 1.18.1 | Calculs scientifiques et traitement fréquentiel. |
| Pillow | 13.0.0 | 13.0.0 | Charger et manipuler les images. |
| OpenCV headless | 5.1.0.95 | 5.1.0.95 | Analyse d’image sans interface graphique. |
| PyWavelets | 1.10.0 | 1.10.0 | Transformée en ondelettes pour le tatouage. |
| pytesseract | 0.3.13 | 0.3.13 | Appeler Tesseract depuis Python. |
| scikit-learn | 1.10.0 | 1.10.0 | Outils de classification et métriques ML. |
| MLflow | 3.18.2 | 3.18.2 | Suivre les expériences et métriques. |
| pytest | 9.2.0 | 9.2.0 | Lancer les tests. |
| ruff | 0.17.8 | 0.17.8 | Vérifier le style et les erreurs Python. |
| PyTorch CPU / torchvision | à noter après `make install` | à noter après `make install` | Entraîner et exécuter MobileNetV3 sans GPU. |

## Prérequis et commandes par système

### Ubuntu / WSL2 (environnement testé)

Installer Python 3.12, Git, Tesseract avec les données linguistiques françaises et anglaises, ainsi que Docker. Sous WSL2, Docker Desktop doit être installé côté Windows et son intégration WSL activée pour cette distribution.

```bash
sudo apt update
sudo apt install -y python3 python3-venv python3-pip git tesseract-ocr tesseract-ocr-fra tesseract-ocr-eng
python3 --version
git --version
tesseract --version
tesseract --list-langs
docker --version
docker compose version
```

Node.js et npm sont nécessaires uniquement si tu installes Codex dans WSL. Leur installation est décrite plus bas.

### Windows (non testé par l’équipe)

Utiliser WSL2 avec une distribution Ubuntu est le chemin conseillé pour retrouver les commandes testées. Installer Docker Desktop, activer l’intégration WSL pour la distribution, puis suivre les étapes Ubuntu depuis son terminal. Installer Tesseract dans WSL avec les langues `fra` et `eng`.

### macOS (non testé par l’équipe)

Installer Python 3.12, Git, Docker Desktop et Tesseract avec les langues `fra` et `eng` au moyen des installateurs adaptés à macOS. Vérifier que les commandes `python3`, `git`, `tesseract` et `docker compose` sont disponibles, puis suivre les étapes communes ci-dessous.

## Installation du projet

Depuis le terminal Ubuntu/WSL2 ou un terminal compatible :

```bash
git clone <URL_DU_DEPOT>
cd dlp-multimedia
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
cp .env.example .env
```

Éditer `.env` et remplacer les valeurs d’exemple par des secrets locaux. Ne jamais committer ce fichier. Puis installer les dépendances et vérifier le projet :

```bash
make install
make test
```

`make install` installe les dépendances Python puis PyTorch et torchvision depuis l’index CPU. À la fin, noter les versions effectivement installées de `torch` et `torchvision` dans `versions.txt`.

Pour lancer l’API directement dans l’environnement virtuel :

```bash
make run
```

## Démarrage avec Docker Compose

Le fichier Compose utilise par défaut l’image `dlp-multimedia-api:local`, mais le dépôt ne contient pas de `Dockerfile` pour la construire. Il faut donc que le lot 1 fournisse/construise cette image avant de démarrer le service `api`. Tant que ce n’est pas le cas, Compose ne peut pas démarrer l’ensemble de la pile.

Créer et renseigner `.env` comme ci-dessus, puis démarrer la pile sans SIEM :

```bash
docker compose up -d
```

Pour inclure Elasticsearch, Kibana et Filebeat :

```bash
docker compose --profile siem up -d
```

Arrêter les services avec `docker compose down`. Elasticsearch utilise un heap Java de 512 Mo (`-Xms512m -Xmx512m`). Il faut prévoir cette mémoire en plus de celle consommée par les autres services. Sur Linux/WSL2, Elasticsearch peut aussi exiger `vm.max_map_count` à au moins `262144` ; voir la section des problèmes fréquents.

## Travail en équipe

Les cinq personnes prennent chacune un lot de [docs/MVP.md](docs/MVP.md) et travaillent sur une branche nommée `lotN-nom` (par exemple `lot1-ali`). Ouvrir une Pull Request vers la branche d’intégration du projet, faire relire le changement et résoudre les conflits avant fusion.

Suivre les fichiers attribués et les contrats de [docs/LOTS.md](docs/LOTS.md). Ne pas modifier de fichier attribué à un autre lot. Les fichiers communs (`requirements.txt`, `Makefile` et `README.md`) sont partagés : selon `docs/LOTS.md`, on n’y ajoute que des lignes, jamais de réécriture. Pour le présent guide, la consigne de réécriture explicite prime ; pour les prochaines PR, coordonner toute modification de ces fichiers communs avec l’équipe. Signaler les dépendances ou changements nécessaires dans un autre lot plutôt que de les modifier directement. Les chemins transverses `src/stubs/` et `tests/stubs/` sont communs, selon `docs/LOTS.md`.

## Codex (optionnel)

Pour utiliser Codex depuis WSL, installer Node.js et npm dans WSL (par exemple avec `nvm`), puis installer Codex avec npm :

```bash
npm install -g @openai/codex
codex
```

Dans Codex, `/status` affiche l’état de la session et les permissions actives. Lire les demandes de permission et n’autoriser que les actions nécessaires au travail en cours. Garder les secrets dans `.env` et ne pas demander à Codex de les afficher ou de les versionner.

## Problèmes fréquents

- **« docker introuvable dans WSL »** : démarrer Docker Desktop sous Windows et activer *Settings → Resources → WSL Integration* pour la distribution Ubuntu utilisée. Fermer puis rouvrir le terminal WSL.
- **« node introuvable »** : Codex ou le terminal Windows est probablement appelé depuis WSL sans Node dans l’environnement Linux. Installer `nvm` et Node.js dans WSL, puis rouvrir le shell.
- **« No module named src »** : vérifier que `pytest.ini` est présent à la racine et contient `pythonpath = .`, activer `.venv`, puis lancer `make test` depuis la racine du dépôt.
- **`POSTGRES_PASSWORD` manquante** : Compose exige cette variable. Créer `.env` depuis `.env.example` et renseigner `POSTGRES_PASSWORD` avant `docker compose up`.
- **Elasticsearch échoue avec `vm.max_map_count`** : sur Linux/WSL2, exécuter `sudo sysctl -w vm.max_map_count=262144`, puis relancer le profil `siem`. Cette valeur peut devoir être réappliquée après redémarrage.
