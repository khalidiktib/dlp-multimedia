# Lots de travail — contrats entre cinq personnes

Les lots suivent exactement ceux de `docs/MVP.md`. Chaque branche consomme `docs/CONTRATS.md`; les signatures ci-dessous sont la frontière d'intégration et doivent être conservées. Les noms de fichiers indiquent les cibles prévues, sans imposer les détails internes.

## Ordre de livraison

Les stubs de `src/stubs/` sont un scaffold commun livré au jour 1; ils gardent les signatures ci-dessous et permettent aux lots de s'intégrer avant que leurs implémentations réelles arrivent. Ils ne constituent pas une implémentation fonctionnelle. `tests/stubs/` vérifie leurs signatures et leurs sorties contractuelles. Ces deux chemins sont transverses et ne sont attribués à aucun lot.

| Échéance | Lot | Livraison attendue et dépendances débloquées |
|---|---|---|
| Jour 1 | Scaffold commun, puis lot 1 — DevOps / SIEM | `src/stubs/` et `tests/stubs/`, structure CI/Compose et contrat d'événement SIEM. Les autres lots peuvent démarrer sur les signatures stables. |
| Jour 2 | Lot 2 — Data / ML | Générateur synthétique et split par source, dataset prêt pour l'entraînement du classifieur. |
| Jour 3 | Lot 5 — OCR / entités / photo d'écran | Extraction, détection et masquage d'entités, score photo d'écran; interface consommable par le pipeline. |
| Jour 4 | Lot 2 — Data / ML | Inférence quatre classes et entraînement/mesures MLflow intégrables. |
| Jour 5 | Lot 3 — Software | Politique, auth, audit, stockage et API; intègre les sorties disponibles des lots 2 et 5. |
| Jour 6 | Lot 4 — Tatouage | Insertion, extraction et mesures; intégration à l'API pour l'export et l'enquête. |
| Jour 7 | Lots 1 à 5 | Stabilisation et intégration bout en bout, livraison des éléments d'acceptation de chaque lot et correction des incompatibilités. |

Chaque chemin listé dans les sections de lots ci-dessous appartient à un seul lot. Les chemins transverses ci-dessus sont hors attribution; tout nouveau chemin doit être ajouté à une seule section de lot ou rester explicitement transverse.

## 1. DevOps / SIEM

**Fichiers:** `Dockerfile`, `docker-compose.yml`, `.pre-commit-config.yaml`, `.github/workflows/ci.yml`, `src/siem/events.py`, `src/siem/jsonl.py`, `tests/siem/`, `siem/filebeat.yml`, `siem/kibana/dlp-dashboard.ndjson`.

**Interfaces Python:**

```python
from pathlib import Path
from typing import Any

def build_siem_event(decision: dict[str, Any]) -> dict[str, Any]: ...
def append_event(event: dict[str, Any], path: Path = Path("logs/events.jsonl")) -> None: ...
```

**Acceptation:** Compose démarre API/PostgreSQL/MLflow avec profil par défaut; `siem` démarre Elasticsearch single-node, Kibana et Filebeat; heap ES fixé à 512 Mo; Filebeat indexe les JSONL; dashboard exporté avec visualisations par décision, classe et type d'entité; aucun champ sensible clair; hooks ruff, bandit et gitleaks passent.

## 2. Data / ML

**Fichiers:** `scripts/generate_dataset.py`, `scripts/fonts/`, `src/ml/dataset.py`, `src/classifier/model.py`, `src/classifier/inference.py`, `src/ml/train.py`, `tests/ml/`, `docs/DATASET.md`, `docs/MODELE.md`, `models/` (artefact synthétique/documenté seulement).

**Interfaces Python:**

```python
from pathlib import Path
from PIL import Image
from typing import Any

def generate_dataset(output_dir: Path, seed: int = 42) -> None: ...
def classify_image(image: Image.Image) -> tuple[str, float]: ...
def train_classifier(data_dir: Path, mlflow_tracking_uri: str) -> dict[str, Any]: ...
```

**Acceptation:** dataset exclusivement synthétique avec split par document source; augmentation documentée; quatre classes exactes; mesures précision/rappel/F1 par classe et matrice de confusion tracées dans MLflow; jeu d'acceptation atteint rappel sensible >90% et faux positifs <5%; inférence CPU intégrable dans la cible de 3 s bout en bout.

## 3. Software — API, politique, auth, audit, stockage

**Fichiers:** `src/api/app.py`, `src/api/routes.py`, `src/auth/jwt.py`, `src/policy/engine.py`, `policies/policy.yaml`, `src/storage/repository.py`, `src/audit/service.py`, `src/pipeline/service.py`, `tests/api/`, `tests/policy/`, `tests/auth/`, migrations éventuelles.

**Interfaces Python:**

```python
from pathlib import Path
from typing import Any, BinaryIO

def evaluate_policy(image_class: str, entities: list[dict[str, Any]], context: dict[str, Any], policy: dict[str, Any]) -> tuple[float, str]: ...
def create_access_token(user_id: str, role: str) -> str: ...
def analyze_upload(file: BinaryIO, context: dict[str, Any]) -> dict[str, Any]: ...
def record_audit(actor_id: str, action: str, resource_id: str, metadata: dict[str, Any]) -> None: ...
```

**Acceptation:** endpoints et schémas suivent `docs/CONTRATS.md`; rôles analyste/admin testés; JWT secret en environnement; upload vérifie signature réelle, limites de taille/dimensions; actions/quarantaines persistées; règles YAML versionnées; audit sans OCR ni entités en clair; décisions cohérentes avec les quatre actions.

## 4. Tatouage

**Fichiers:** `src/watermark/codec.py`, `src/watermark/metrics.py`, `tests/watermark/`, `scripts/evaluate_watermark.py`.

**Interfaces Python:**

```python
from PIL import Image
from typing import Any

def embed_watermark(image: Image.Image, user_id: str, timestamp: str, key: bytes) -> Image.Image: ...
def extract_watermark(image: Image.Image, key: bytes) -> dict[str, Any]: ...
def measure_quality(original: Image.Image, watermarked: Image.Image) -> dict[str, float]: ...
```

**Acceptation:** payload identifiant + horodatage; correction d'erreurs; PSNR >38 dB sur les cas acceptés; BER mesuré (rapport/test) après JPEG qualité 90/70/50 et recadrage léger; extraction retourne un statut stable si tatouage absent/illisible; aucun secret de clé codé en dur.

## 5. OCR / entités / photo d'écran

**Fichiers:** `src/ocr/engine.py`, `src/entities/detectors.py`, `src/entities/masking.py`, `src/screen_detector/fft.py`, `tests/ocr/`, `tests/entities/`, `tests/screen_detector/`.

**Interfaces Python:**

```python
from PIL import Image
from typing import Any

def extract_text(image: Image.Image, languages: str = "fra+eng") -> str: ...
def detect_entities(text: str) -> list[dict[str, Any]]: ...
def mask_entity(entity_type: str, value: str) -> str: ...
def screen_probability(image: Image.Image) -> float: ...
```

**Acceptation:** OCR fonctionne en français/anglais; données synthétiques testent CIN, IBAN mod 97, carte Luhn, email, téléphone et mots-clés; rejets des IBAN/cartes invalides; aucune valeur complète renvoyée dans les événements; score FFT dans [0,1], couverture de motifs moiré vérifiée avec images synthétiques.

## Fichiers communs

`requirements.txt`, `Makefile` et `README.md` sont partagés : on n'y ajoute que des lignes, jamais de réécriture. Dans `requirements.txt`, chaque lot ajoute ses dépendances sous un commentaire `# lot N`.
