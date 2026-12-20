# Plan d'architecture — MVP DLP multimédia

## Principes

Le service traite uniquement des fichiers synthétiques pour l'entraînement et les jeux de validation. L'API reçoit une image/document, vérifie son type réel, sa taille et ses dimensions, puis orchestre les modules. Les fichiers et entités détectées ne sont jamais copiés dans les journaux SIEM : seules les entités masquées et leurs types y figurent.

La décision doit être rendue en moins de 3 secondes par image sur CPU. Cette cible s'applique au chemin API complet et doit être mesurée sur le jeu synthétique. Les modèles CPU, l'OCR et les limites d'entrée doivent être choisis en conséquence.

## Modules

| Module | Responsabilité | Dépendances |
|---|---|---|
| `src/api` | FastAPI, upload, endpoints de décision et tatouage, validation d'entrée, orchestration | `src/auth`, `src/pipeline`, `src/storage`, `src/siem` |
| `src/auth` | JWT, rôles `analyste` et `admin`, contrôle d'accès | configuration via variables d'environnement |
| `src/pipeline` | orchestration du traitement d'une image | classifier, OCR/entités, détection photo d'écran, politique |
| `src/classifier` | MobileNetV3 PyTorch, classes document sensible/capture/photo écran/neutre | modèle entraîné par `src/ml` |
| `src/screen_detector` | mesure FFT/moiré complémentaire | NumPy/OpenCV |
| `src/ocr` | extraction Tesseract fra+eng et normalisation du texte en mémoire | Tesseract |
| `src/entities` | regex, validation IBAN mod 97 et carte Luhn, masquage | OCR |
| `src/policy` | score et décision chargés depuis `policies/policy.yaml` | sortie du pipeline |
| `src/watermark` | insertion et extraction DWT-DCT avec correction d'erreurs | Pillow/OpenCV/NumPy |
| `src/storage` | PostgreSQL pour décisions/audit, quarantaine locale pour fichiers retenus | PostgreSQL, volume de quarantaine |
| `src/audit` | journal d'audit des actions et changements administratifs | PostgreSQL, masquage |
| `src/siem` | sérialisation contractuelle et écriture JSON Lines dans `logs/events.jsonl` | volume partagé; Filebeat en option |
| `src/ml` | génération de données synthétiques, entraînement, métriques et suivi MLflow | Faker, PyTorch, MLflow |

Les chemins exacts de packages sont à créer par les lots ; les signatures stables figurent dans `docs/LOTS.md`.

## Flux de bout en bout

1. Un client authentifié avec un JWT appelle `POST /v1/decisions` avec un fichier et le contexte d'envoi. Le serveur vérifie les permissions, taille, type réel et dimensions maximales.
2. Le pipeline calcule la classe MobileNetV3 et le signal FFT de photo d'écran, puis passe l'image à Tesseract.
3. Le détecteur d'entités valide les formats/sommes de contrôle (IBAN mod 97, carte Luhn) et retourne les types, valeurs en mémoire et valeurs masquées. Les valeurs brutes ne sont ni stockées dans l'audit ni émises vers le SIEM.
4. Le moteur calcule le score et applique `policies/policy.yaml` : `allow`, `alert`, `quarantine` ou `block`.
5. L'API persiste la décision et l'audit dans PostgreSQL. La quarantaine, si nécessaire, utilise un répertoire isolé monté dans le conteneur.
6. Le producteur écrit un événement conforme à `docs/CONTRATS.md` en une ligne dans `logs/events.jsonl`. Le profil optionnel `siem` fait lire ce fichier par Filebeat et l'envoie à Elasticsearch; Kibana expose les visualisations exportées.
7. Pour les documents distribués, un endpoint d'insertion applique le tatouage contenant `user_id` et horodatage. L'endpoint d'extraction retourne le contenu décodé et son statut de confiance.

## Dépendances et exécution

- API: Python 3.12, FastAPI, PyTorch CPU, Tesseract fra+eng, PostgreSQL.
- MLflow: suivi des expériences et métriques; données/modèles restent synthétiques et entraînement reproductible.
- Compose par défaut: API, PostgreSQL, MLflow et écriture JSONL locale partagée.
- Profil Compose `siem`: Elasticsearch single-node (heap 512 Mo), Kibana et Filebeat. Il est inactif par défaut; démarrage par `docker compose --profile siem up`.
- Wazuh est une alternative SIEM possible, mais reste hors périmètre du MVP.
- Les secrets, clés JWT et mots de passe viennent de `.env`/variables d'environnement. Aucun secret n'est versionné.

## Limites MVP

Pas d'agent endpoint, inspection de trafic chiffré, vidéo, connecteur mail/dossier, photo d'écran pour la robustesse du tatouage, Vault/KMS, DVC complet, NER spaCy, boucle de feedback, Wazuh ou contrôles de signature/scan d'image conteneur. Le tatouage est mesuré sur JPEG 90/70/50 et recadrage léger; la survie à une photo d'écran est hors périmètre.
