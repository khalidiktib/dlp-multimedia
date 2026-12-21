# Fiche du classifieur

## Modèle

MobileNetV3-small de torchvision avec une tête de classification à quatre sorties, dans l'ordre `document_sensible`, `capture_appli`, `photo_ecran`, `neutre`. L'entraînement et l'inférence s'exécutent sur CPU. Les poids ImageNet pré-entraînés ne sont utilisés qu'à partir du cache local; aucune récupération distante n'est déclenchée. Les tests peuvent construire le réseau avec `weights=None`.

## Données et entraînement

L'entraînement lit `manifest.json` et les fichiers synthétiques indiqués par `path`. Il suit les champs `split` et `template` du manifeste, sans recalculer les partitions. Les données doivent rester synthétiques. L'augmentation activée est une rotation aléatoire légère de ±5° sur train uniquement. La graine, le nombre d'époques, le taux d'apprentissage, la taille d'image, le SHA-256 du manifeste et le commit Git sont enregistrés dans MLflow. Les métriques précision, rappel, F1 et taux de faux positifs de la classe sensible sont relevées par époque sur val, puis sur test. Les métriques test sont aussi calculées par gabarit.

Les sorties locales sont `models/classifier.pt`, `models/meta.json` et les matrices de confusion CSV/PNG. Elles sont ignorées par Git.

## Résultats

Les valeurs mesurées seront inscrites dans `models/meta.json` et dans la run MLflow après entraînement sur le jeu choisi. Aucun résultat d'entraînement n'est revendiqué dans cette fiche tant que cet entraînement n'a pas été exécuté. Les objectifs du MVP sont un rappel supérieur à 90 % et un taux de faux positifs inférieur à 5 % pour `document_sensible`; ils restent à vérifier sur test.

## Limites

Les scores dépendent du jeu synthétique, de sa couverture de gabarits et du matériel. Les performances sur des images réelles ne sont pas établies. MobileNetV3-small ne remplace pas l'OCR, la validation d'entités ni le détecteur fréquentiel de photo d'écran. La mesure de latence exposée par l'inférence concerne le classifieur seul; elle ne garantit pas le budget bout en bout de trois secondes.
