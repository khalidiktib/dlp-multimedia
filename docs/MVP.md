# MVP — DLP multimédia (1 semaine, 5 personnes)

## Objectif
Service qui reçoit une image/document, la classifie, extrait le texte (OCR),
détecte les entités sensibles, calcule un score, applique une politique
(autoriser / alerter / quarantaine / bloquer), tatoue les documents exportés
et permet d'extraire le tatouage d'une image suspecte.

## Stack retenue
- Classification : MobileNetV3 (PyTorch, transfert d'apprentissage), 4 classes :
  document_sensible, capture_appli, photo_ecran, neutre
- Photo d'écran : analyse fréquentielle (FFT, moiré) en complément du classifieur
- OCR : Tesseract (fra+eng) ; entités : regex + Luhn / mod 97 (CIN, IBAN, email,
  téléphone, mots-clés internes)
- Tatouage : DWT-DCT + code correcteur d'erreurs, contenu = user_id + horodatage
- Politique : règles YAML versionnées (policies/policy.yaml)
- Service : FastAPI ; stockage : PostgreSQL + dossier de quarantaine
- SIEM : événements JSON vers ELK ou Wazuh (MVP : JSON lines + ingestion simple)
- Suivi : MLflow ; conteneurs : Docker Compose

## Dans le périmètre MVP (EF1 à EF9, version simple)
- EF1 : upload via API (pas de connecteur mail)
- EF2 : classification 4 classes
- EF3 : OCR + entités validées
- EF4-5 : score de risque + décision selon policy.yaml
- EF6-7 : insertion et extraction du tatouage (survie JPEG 90/70/50 et recadrage léger)
- EF8 : événements JSON, entités masquées
- EF9 : authentification JWT, 2 rôles (analyste, admin), journal d'audit

## Hors périmètre (à discuter dans le rapport comme limites / perspectives)
Vault/KMS, Cosign, Trivy, Evidently, DVC complet, boucle de feedback analyste,
NER spaCy, survie du tatouage à la photo d'écran, connecteurs mail / dossier surveillé.

## Critères d'acceptation
- Décision < 3 s par image sur CPU
- Rappel > 90 % sur la classe document_sensible, faux positifs < 5 % (jeu de test synthétique)
- Tatouage : PSNR > 38 dB, BER mesuré après JPEG 90/70/50 et recadrage
- IBAN valides détectés avec mod 97, cartes avec Luhn
- Alertes ne contiennent jamais l'entité en clair
- make test et make lint passent

## Données
100 % synthétiques (Faker, faux CIN/IBAN valides en forme), générées par
scripts/ ; jamais de vraies données. Découpage train/val/test par document source.

## Lots (1 branche par lot)
1. DevOps/SIEM : Docker Compose, CI, pre-commit, Bandit/gitleaks, SIEM
2. Data/ML : génération du dataset, augmentation, classifieur, MLflow
3. Software : API, moteur de politique, auth, audit, PostgreSQL
4. Tatouage : DWT-DCT, code correcteur, extraction, mesures PSNR/BER
5. OCR/entités + détection de photo d'écran (FFT)
