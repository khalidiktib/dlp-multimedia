Projet 5 :
         Détection de fuite de documents et d'images (DLP
                            multimédia)
1. Contexte et objectif
        Contexte : les fuites passent souvent par des captures d'écran, des photos de
         documents prises au téléphone ou des scans envoyés par mail ou messagerie. Les
         outils DLP classiques, qui lisent le texte, ne voient pas le contenu des images.
        Objectif : construire un service qui inspecte les images et documents sortants, détecte
         les contenus sensibles, applique une politique (autoriser, alerter, bloquer) et permet de
         remonter à la source d'une fuite grâce à un tatouage invisible nominatif.
        Utilisateurs cibles : équipe SOC ou sécurité, responsable de la conformité,
         administrateur.

2. Périmètre
Inclus

        Classification d'images : document sensible, capture d'écran d'application interne,
         photo d'écran, contenu neutre.
        OCR et détection de données personnelles ou confidentielles (CIN, IBAN/RIB, e-
         mails, numéros de téléphone, mots-clés internes).
        Détection d'une photo d'écran (effet moiré, reflets, bords de l'écran).
        Moteur de politiques configurables.
        Tatouage invisible nominatif sur les documents distribués, avec outil d'extraction pour
         l'enquête.
        Intégration d'alertes dans un SIEM (ELK ou Wazuh).

Exclus

        Agent poste de travail complet (endpoint DLP).
        Inspection du trafic chiffré de bout en bout.
        Analyse de vidéos.

3. Exigences fonctionnelles
        EF1 : recevoir un fichier via API ou connecteur (dossier surveillé, passerelle de
         messagerie simulée, point d'upload).
        EF2 : classifier l'image par un modèle (document sensible, capture, photo d'écran,
         neutre).
        EF3 : extraire le texte par OCR et détecter les entités sensibles (expressions régulières,
         validations de somme de contrôle comme Luhn ou mod 97 pour l'IBAN, NER).
        EF4 : calculer un score de risque en combinant la classe de l'image, les entités
         détectées et le contexte (utilisateur, destinataire).
        EF5 : appliquer la politique : autoriser, alerter, mettre en quarantaine ou bloquer.
     EF6 : insérer un tatouage invisible contenant l'identifiant de l'utilisateur et l'horodatage
      sur les documents exportés.
     EF7 : extraire le tatouage d'une image suspecte (même recadrée, recompressée ou
      capturée) pour retrouver l'origine.
     EF8 : envoyer les événements au SIEM (format JSON) et offrir un tableau de bord.
     EF9 : authentification, rôles et journal d'audit.

4. Exigences non fonctionnelles
     Performance : décision en moins de 3 s par image sur CPU (objectif à ajuster).
     Qualité : rappel supérieur à 90% sur les documents sensibles, taux de faux positifs
      inférieur à 5% (objectifs indicatifs, à fixer avec les utilisateurs métier).
     Tatouage : extraction correcte (BER faible) après compression JPEG, recadrage partiel
      et capture d'écran. Qualité visuelle préservée (PSNR supérieur à 38 dB, objectif
      indicatif).
     Sécurité : TLS, chiffrement au repos, secrets hors du code, mise en quarantaine isolée.
     Confidentialité : le DLP voit des contenus sensibles. Il faut minimiser la conservation,
      masquer les entités dans les alertes et limiter l'accès aux analystes.
     Reproductibilité : entraînement relançable à partir d'un commit et d'une version des
      données.

5. Données
     Documents : générer des documents fictifs (factures, contrats, formulaires, relevés)
      avec des données synthétiques (Faker, générateurs de faux CIN et IBAN valides en
      forme mais inexistants).
     Jeux publics possibles : RVL-CDIP ou DocLayNet pour la classification de
      documents, à vérifier pour les licences.
     Captures et photos d'écran : produire un jeu maison (captures d'applications fictives,
      photos d'écrans avec plusieurs téléphones, angles et éclairages).
     Neutres : images variées sans contenu sensible.
     Augmentation : rotation, perspective, flou, bruit, compression, moiré simulé.
     Découpage : séparer par document source.
     Versionnage : DVC.
6. Architecture technique




7. Volet MLOps
     Suivi des expériences dans MLflow (précision, rappel, F1 par classe, matrice de
      confusion).
     Registre de modèles, avec versions séparées pour la classification et la détection
      d'écran.
     Barrière de qualité en CI : promotion seulement si le rappel sur la classe « sensible » et
      le taux de faux positifs respectent les seuils.
     Boucle de retour : les décisions des analystes (faux positif, vrai positif) enrichissent le
      jeu de réentraînement, après masquage des données.
     Surveillance en production : distribution des classes, volume d'alertes, dérive des
      images (nouveaux modèles de documents), latence.
     Test de non-régression du tatouage à chaque version (BER après attaques).

8. Volet DevSecOps
     Code : Bandit, gitleaks, pre-commit hooks.
     Dépendances : pip-audit, SBOM (Syft).
     Conteneurs : image minimale, utilisateur non root, scan Trivy, signature Cosign.
     Traitement des fichiers : décodage et OCR dans un conteneur isolé sans privilèges
      (seccomp), limites de taille et de dimensions, contrôle du type réel.
     Clés du tatouage : stockage dans Vault ou un KMS, rotation, séparation entre clé
      d'insertion et clé d'extraction.
     API : limitation de débit, DAST avec OWASP ZAP, journalisation sans contenu
      sensible.
     Politiques : revue de code obligatoire pour toute modification de règle, journal d'audit
      des changements.
     Modélisation des menaces : STRIDE, avec le scénario d'un employé qui contourne le
      DLP (retouche, recadrage, photo de photo, changement de format) et d'un attaquant
      qui tente de supprimer le tatouage.

9. Évaluation
     Classification : précision, rappel et F1 par classe, matrice de confusion.
     Entités : précision et rappel de détection de CIN, IBAN et e-mails, avec taux de faux
      positifs.
     Tatouage : PSNR, SSIM, BER après JPEG (qualités 90, 70, 50), recadrage,
      redimensionnement, impression-capture ou photo d'écran.
     Bout en bout : taux de fuites détectées dans un scénario de test, nombre d'alertes par
      jour simulé, temps de traitement.
     Contournement : mesurer l'efficacité face aux tentatives d'évasion (rotation,
      recadrage, filtre, capture).
     Limites à discuter : un tatouage ne survit pas à toutes les attaques, la photo d'une
      photo est difficile, la surveillance des employés pose des questions juridiques et
      éthiques (information préalable, proportionnalité).

10. Livrables
     Dépôt Git avec README, tests et pipeline CI/CD.
     Modèles enregistrés avec leur fiche (données, métriques, limites).
     Service conteneurisé avec tableau de bord d'alertes dans le SIEM.
     Outil d'extraction du tatouage avec scénario d'enquête démontré.
     Rapport et présentation de 10 minutes.
