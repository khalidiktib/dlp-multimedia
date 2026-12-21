docs/EQUIPE.md <<'EOF'
# Guide d'équipe : qui fait quoi, et comment

Le projet est découpé en **5 lots indépendants**. Chaque personne prend **un lot**, travaille sur **sa branche** et ne touche qu'à **ses fichiers**. Cela fonctionne parce que :
- `docs/CONTRATS.md` fixe les formats d'API et d'événements, communs à tous ;
- `docs/LOTS.md` fixe les fichiers et les signatures Python de chaque lot ;
- `src/stubs/` contient une version factice de chaque fonction, avec les mêmes signatures. On peut donc développer son lot sans attendre les autres.

## Attribution

| Lot | Contenu | Responsable |
|---|---|---|
| 1 | DevOps / SIEM | _à remplir_ |
| 2 | Data / ML | _à remplir_ |
| 3 | Software : API, politique, auth | _à remplir_ |
| 4 | Tatouage | _à remplir_ |
| 5 | OCR / entités / photo d'écran | _à remplir_ |

## Règles pour tout le monde

**À faire**
- Lire en entier `docs/MVP.md`, `docs/CONTRATS.md` et **votre section** de `docs/LOTS.md`.
- Travailler sur la branche `lotN-prenom` (ex. `lot4-sara`), jamais directement sur `main`.
- Respecter exactement les signatures de votre lot : d'autres lots les appellent.
- Écrire des tests pour chaque fonction. `make test` et `make lint` doivent passer avant chaque Pull Request.
- Utiliser uniquement des **données synthétiques**.
- Mettre les secrets dans `.env` et masquer toute entité sensible (CIN, IBAN, carte…) dans les journaux et événements.
- Ajouter vos dépendances dans `requirements.txt` sous un commentaire `# lot N`, en ajoutant des lignes sans rien réécrire.
- Faire des petits commits clairs, et un `git pull --rebase` régulier.
- Prévenir l'équipe dès qu'un problème touche un autre lot.

**À ne pas faire**
- Ne pas modifier un fichier attribué à un autre lot, même pour « juste corriger une ligne ». Signalez-le à son responsable.
- Ne pas modifier `src/stubs/`, `tests/stubs/` ni `docs/CONTRATS.md` seul : toute modification passe par une Pull Request annoncée à l'équipe.
- Ne pas changer un nom de classe d'image, de type d'entité ou de décision :
  - classes : `document_sensible`, `capture_appli`, `photo_ecran`, `neutre` ;
  - entités : `cin`, `iban`, `payment_card`, `email`, `phone`, `internal_keyword` ;
  - décisions : `allow`, `alert`, `quarantine`, `block`.
- Ne jamais commiter `.env`, des clés, des fichiers de `data/` ou `models/`, ni de vraies données personnelles.
- Ne pas écrire de valeur sensible en clair dans un log, une alerte ou un test affiché.
- Ne pas réécrire `README.md`, `Makefile` ou `requirements.txt` : on y ajoute seulement des lignes.
- Ne pas pousser sur `main`, sauf accord de l'équipe.
- Ne pas implémenter ce qui est « hors périmètre » dans `docs/MVP.md` (Vault, Cosign, Trivy, Evidently, NER spaCy, connecteurs mail…).

## Workflow Git

```bash
git switch main && git pull
git switch -c lotN-prenom
# ... travail ...
make test && make lint
git add -A && git commit -m "feat(lotN): description courte"
git push -u origin lotN-prenom
```

Ensuite, sur GitHub : ouvrir une **Pull Request** vers `main`. Un autre membre relit, puis fusionne. Après la fusion, tout le monde fait `git pull --rebase`.

---

## Lot 1 : DevOps / SIEM

**Rôle** : faire tourner l'ensemble du projet de façon reproductible, et envoyer les événements d'alerte vers le SIEM.

**Vos fichiers** : `Dockerfile`, `docker-compose.yml`, `.pre-commit-config.yaml`, `.github/workflows/ci.yml`, `src/siem/events.py`, `src/siem/jsonl.py`, `tests/siem/`, `siem/filebeat.yml`, `siem/kibana/dlp-dashboard.ndjson`.

**Fonctions à fournir**
```python
def build_siem_event(decision: dict[str, Any]) -> dict[str, Any]
def append_event(event: dict[str, Any], path: Path = Path("logs/events.jsonl")) -> None
```

**Ce que vous devez livrer**
1. Un `Dockerfile` pour l'API (image `dlp-multimedia-api:local`, utilisateur non root, avec Tesseract fra+eng). Sans lui, Compose ne démarre pas l'API : **c'est votre priorité n°1**.
2. `docker compose up -d` démarre l'API, PostgreSQL et MLflow ; le profil `siem` démarre en plus Elasticsearch (heap 512 Mo), Kibana et Filebeat.
3. Une CI GitHub Actions qui lance `make lint` et `make test` à chaque Pull Request.
4. Des événements JSONL conformes à `CONTRATS.md`, sans aucune donnée sensible en clair.

**Vous utilisez** : les décisions produites par le lot 3. Travaillez avec les stubs.

**À ne pas faire** : écrire du code métier (classification, OCR, tatouage) ou toucher à `policies/policy.yaml` (lot 3).

---

## Lot 2 : Data / ML

**Rôle** : fabriquer le jeu de données synthétique et entraîner le classifieur d'images.

**Vos fichiers** : `scripts/generate_dataset.py`, `src/ml/dataset.py`, `src/classifier/model.py`, `src/classifier/inference.py`, `src/ml/train.py`, `tests/ml/`, `models/` (artefacts documentés uniquement).

**Fonctions à fournir**
```python
def generate_dataset(output_dir: Path, seed: int = 42) -> None
def classify_image(image: Image.Image) -> tuple[str, float]
def train_classifier(data_dir: Path, mlflow_tracking_uri: str) -> dict[str, Any]
```

**Ce que vous devez livrer**
1. **En priorité, un mini-jeu de 50 images** (les lots 4 et 5 en ont besoin pour leurs tests), puis 200 à 300 images par classe.
2. Quatre classes exactes. Documents fictifs avec faux CIN et IBAN valides (mod 97), numéros de carte valides (Luhn), augmentations (rotation, perspective, flou, bruit, JPEG, moiré simulé).
3. Séparation train/val/test **par document source** : jamais les versions d'un même document dans deux sous-ensembles.
4. Classifieur MobileNetV3 (CPU) avec suivi MLflow : précision, rappel, F1 par classe, matrice de confusion.
5. Objectif : rappel > 90 % sur `document_sensible`, faux positifs < 5 %, inférence assez rapide pour tenir dans les 3 s.

**À ne pas faire** : utiliser de vraies données, commiter `data/` ou les poids du modèle, télécharger un jeu public sans vérifier sa licence.

---

## Lot 3 : Software (API, politique, auth, audit, stockage)

**Rôle** : le cœur du service. Il reçoit un fichier, appelle les autres modules, décide et journalise.

**Vos fichiers** : `src/api/app.py`, `src/api/routes.py`, `src/auth/jwt.py`, `src/policy/engine.py`, `policies/policy.yaml`, `src/storage/repository.py`, `src/audit/service.py`, `src/pipeline/service.py`, `tests/api/`, `tests/policy/`, `tests/auth/`.

**Fonctions à fournir**
```python
def evaluate_policy(image_class, entities, context, policy) -> tuple[float, str]
def create_access_token(user_id: str, role: str) -> str
def analyze_upload(file: BinaryIO, context: dict[str, Any]) -> dict[str, Any]
def record_audit(actor_id, action, resource_id, metadata) -> None
```

**Ce que vous devez livrer**
1. L'API FastAPI conforme à `CONTRATS.md` : upload, décision, extraction du tatouage, authentification.
2. Le moteur de politique lu depuis `policies/policy.yaml` : score entre 0 et 1, puis décision. Les seuils ne sont jamais codés en dur.
3. Authentification JWT avec 2 rôles (analyste, admin) ; le secret vient de l'environnement.
4. Contrôle des uploads : type réel du fichier (pas seulement l'extension), taille et dimensions maximales.
5. Journal d'audit et quarantaine persistés, sans OCR ni entités en clair.

**Vous utilisez** (via les stubs au début) : `classify_image` (lot 2), `extract_text`, `detect_entities`, `screen_probability` (lot 5), `embed_watermark` (lot 4), `build_siem_event` et `append_event` (lot 1). **C'est vous qui les branchez ensemble** dans `src/pipeline/service.py`, au fur et à mesure qu'elles arrivent.

**À ne pas faire** : réimplémenter l'OCR, la classification ou le tatouage dans l'API, ou changer la forme des réponses sans mettre à jour `CONTRATS.md` par une PR annoncée.

---

## Lot 4 : Tatouage

**Rôle** : cacher dans une image l'identité de l'utilisateur et l'horodatage, et pouvoir les retrouver sur une image suspecte.

**Vos fichiers** : `src/watermark/codec.py`, `src/watermark/metrics.py`, `tests/watermark/`, `scripts/evaluate_watermark.py`.

**Fonctions à fournir**
```python
def embed_watermark(image, user_id, timestamp, key: bytes) -> Image.Image
def extract_watermark(image, key: bytes) -> dict[str, Any]
def measure_quality(original, watermarked) -> dict[str, float]
```

**Ce que vous devez livrer**
1. Tatouage DWT-DCT avec code correcteur d'erreurs (bibliothèque `reedsolo`) contenant l'identifiant et l'horodatage.
2. Qualité visuelle : PSNR > 38 dB.
3. Mesure du BER (taux d'erreur) après JPEG qualité 90, 70 et 50, et après un recadrage léger, dans un script d'évaluation avec tableau de résultats pour le rapport.
4. Si le tatouage est absent ou illisible, `extract_watermark` renvoie un statut stable (pas d'exception).

**À ne pas faire** : écrire une clé dans le code ou les tests (elle vient de l'environnement), promettre la survie du tatouage à la photo d'écran (c'est une limite à discuter dans le rapport), ou toucher à l'API (lot 3).

---

## Lot 5 : OCR / entités / photo d'écran

**Rôle** : lire le texte des images, repérer les données sensibles, et détecter une photo d'écran.

**Vos fichiers** : `src/ocr/engine.py`, `src/entities/detectors.py`, `src/entities/masking.py`, `src/screen_detector/fft.py`, `tests/ocr/`, `tests/entities/`, `tests/screen_detector/`.

**Fonctions à fournir**
```python
def extract_text(image, languages: str = "fra+eng") -> str
def detect_entities(text: str) -> list[dict[str, Any]]
def mask_entity(entity_type: str, value: str) -> str
def screen_probability(image) -> float
```

**Ce que vous devez livrer**
1. OCR Tesseract en français et anglais.
2. Détection de `CIN`, `IBAN` (validation mod 97), cartes bancaires (Luhn), `EMAIL`, `PHONE` et mots-clés internes. Les IBAN et cartes invalides sont rejetés.
3. Masquage : aucune valeur complète ne sort de votre module vers les événements (ex. `MA64************1234`).
4. Score de photo d'écran entre 0 et 1, par analyse fréquentielle (FFT) pour repérer le moiré, testé avec des images synthétiques.

**À ne pas faire** : renvoyer ou logger une entité en clair, appeler directement le classifieur ou l'API, ou utiliser de vraies données.

---

## Planning indicatif

| Jour | Livraison |
|---|---|
| 1 | Stubs, squelette CI/Compose, `Dockerfile` (lot 1) |
| 2 | Mini-jeu de données, puis jeu complet (lot 2) |
| 3 | OCR, entités, score de photo d'écran (lot 5) |
| 4 | Classifieur entraîné et suivi MLflow (lot 2) |
| 5 | API, politique, auth, audit, intégration (lot 3) |
| 6 | Tatouage, intégré à l'API (lot 4) |
| 7 | Intégration de bout en bout, corrections, rapport et présentation |

Tout le monde démarre dès le premier jour, grâce aux stubs. Le planning dit simplement quand chaque module doit être prêt.

## Si vous êtes bloqué

1. Vérifiez la section « Problèmes fréquents » du README.
2. Si le problème vient d'un autre lot, écrivez à son responsable : commande, erreur, branche.
3. Si une interface doit changer, proposez-le dans une PR sur `docs/CONTRATS.md` et prévenez tout le monde avant de fusionner.
