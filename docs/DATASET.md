# Jeu de données synthétique

## Classes et contenus

- `document_sensible` : facture, contrat, relevé bancaire et formulaire, avec titres, couleurs et mises en page distincts. Chaque source contient de 1 à 4 entités tirées au hasard parmi CIN, IBAN marocain valide (mod 97), carte valide (Luhn), email, téléphone et mot-clé interne.
- `capture_appli` : portail, CRM et messagerie fictifs, avec entités synthétiques par source.
- `photo_ecran` : photo simulée d'une capture d'application ou d'un document. Les sources tournent sur tous les gabarits documentaires (facture, contrat, relevé bancaire, formulaire) et d'application (portail, CRM, messagerie); quatre gabarits sur sept sont documentaires. Chaque source garde ses entités à travers ses variantes.
- `neutre` : paysages et documents anodins (lettre, menu, notice ou article) sans entité sensible. Avec le réglage par défaut, la moitié des sources neutres sont des documents textuels.

Les images sont rendues en RGB avec DejaVu Sans et DejaVu Sans Bold, embarquées dans `scripts/fonts/` avec leur licence.

## Splits et augmentation

Toutes les vues d'un `source_id` restent dans un seul split. Pour chaque classe, les sources sont réparties au plus près de 70/15/15 (train/val/test), avec au moins une source dans chaque split dès que `--per-class` vaut au moins 3. Le nombre de sources par classe est `max(3, ceil(--per-class / 3))` pour ces valeurs; les images sont distribuées aussi uniformément que possible entre ces sources. Ainsi `--per-class 12` donne 4 sources par classe (2/1/1), et `--per-class 40` en donne 14 (10/2/2). La répartition est déterministe pour une seed donnée.

Avec `--per-class 12`, le jeu contient 48 images au total; avec `--per-class 40`, 160 images. Pour une valeur inférieure à 3, il n'est pas possible de remplir les trois splits; les sources disponibles vont au train puis au test selon le cas.

- Rotation légère : angles choisis parmi −3°, −2°, 2° et 3°.
- Flou gaussien : rayon 0,8.
- Bruit RGB : écart-type 5 niveaux sur 255.
- Compression JPEG intermédiaire : qualité 82 ou 68, puis sauvegarde finale en PNG.
- Photo d'écran : rotation uniforme de −12° à 12° après réduction du contenu pour tenir dans le cadre, bordure de 18 à 34 px, flou gaussien de 0,15 à 0,55 px.
- Moiré de photo : écart-type de luminance ajouté ciblé entre 2 et 6 % de la luminance moyenne; période des bandes de 24 à 58 px; orientation uniforme de 0° à 180°; courbure sinusoïdale avec période de 180 à 420 px et force de 0,12 à 0,38.

Chaque source a son propre générateur dérivé de `(seed, source_id)`; ses entités et son contenu sont donc stables, tandis que les sources distinctes reçoivent des valeurs distinctes. Les transformations sont déterministes pour une seed donnée. Les rotations de capture sont réduites avant transformation afin de conserver l'image complète. Le rendu photo utilise rotation, bordure, flou, moiré, puis JPEG pour les variantes concernées; aucune transformation de perspective n'est appliquée actuellement.

## Manifest

`manifest.json` est une liste d'objets, un par image. Les champs sont :

- `path` : chemin relatif vers l'image;
- `class` : une des quatre classes ci-dessus;
- `source_id` : identifiant de contenu source, commun à ses variantes;
- `split` : `train`, `val` ou `test`;
- `template` : gabarit ou application d'origine;
- `entities` : vérité terrain sous forme de liste `[{"type": ..., "value": ...}]`, vide pour les neutres.

Les noms de types du manifeste suivent `docs/CONTRATS.md` : `cin`, `iban`, `payment_card`, `email`, `phone`, `internal_keyword`.

Les types d'entités sont `cin`, `iban`, `payment_card`, `email`, `phone` et `internal_keyword`. Le manifeste ne contient pas d'horodatage.

## Génération

Depuis la racine du dépôt :

```bash
python scripts/generate_dataset.py --output-dir data --seed 42 --per-class 12
```

`--output-dir` et `--seed` sont facultatifs. La valeur par défaut de `--per-class` conserve le total historique de 50 images; une valeur explicite est le nombre d'images par classe.

## Limites

Le jeu est 100 % synthétique et ne représente pas la diversité des vrais documents, écrans, appareils photo ou conditions de prise de vue. Les distributions et gabarits sont simples et répétitifs; un modèle évalué uniquement sur ces données peut afficher des métriques optimistes qui ne se généralisent pas à la production. La perspective, les reflets réalistes et les variations de capteurs ne sont pas simulés. Les identifiants sont fictifs et ne correspondent pas à des personnes ou comptes réels.
