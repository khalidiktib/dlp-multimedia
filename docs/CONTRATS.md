# Contrats communs — API et événements SIEM

Les champs JSON sont en `snake_case`. Tous les horodatages sont ISO 8601 UTC. Aucun endpoint ni événement ne doit exposer une entité sensible en clair. Les identifiants et exemples ci-dessous sont synthétiques.

## API OpenAPI 3.1

```yaml
openapi: 3.1.0
info:
  title: DLP multimédia API
  version: 1.0.0
servers:
  - url: http://localhost:8000
security:
  - bearerAuth: []
paths:
  /v1/decisions:
    post:
      operationId: createDecision
      summary: Analyser un fichier et appliquer la politique
      requestBody:
        required: true
        content:
          multipart/form-data:
            schema:
              type: object
              required: [file]
              properties:
                file: { type: string, format: binary }
                user_id: { type: string, maxLength: 128 }
                recipient: { type: string, maxLength: 256 }
                channel: { type: string, enum: [upload] }
      responses:
        '200':
          description: Analyse et décision terminées
          content:
            application/json:
              schema: { $ref: '#/components/schemas/Decision' }
        '400': { description: Fichier invalide ou paramètres mal formés }
        '401': { description: JWT absent ou invalide }
        '403': { description: Rôle insuffisant }
        '413': { description: Fichier trop grand }
        '415': { description: Type réel non accepté }
        '422': { description: Dimensions non acceptées }
  /v1/watermarks/extract:
    post:
      operationId: extractWatermark
      summary: Extraire le tatouage d'une image suspecte
      requestBody:
        required: true
        content:
          multipart/form-data:
            schema:
              type: object
              required: [file]
              properties:
                file: { type: string, format: binary }
      responses:
        '200':
          description: Résultat d'extraction
          content:
            application/json:
              schema: { $ref: '#/components/schemas/WatermarkExtraction' }
        '401': { description: JWT absent ou invalide }
        '403': { description: Rôle insuffisant }
        '413': { description: Fichier trop grand }
        '415': { description: Type réel non accepté }
  /v1/auth/token:
    post:
      operationId: createToken
      security: []
      summary: Émettre un JWT pour un utilisateur de démonstration configuré
      requestBody:
        required: true
        content:
          application/json:
            schema:
              type: object
              required: [username, password]
              properties:
                username: { type: string }
                password: { type: string, format: password }
      responses:
        '200':
          description: Jeton émis
          content:
            application/json:
              schema:
                type: object
                required: [access_token, token_type, expires_in]
                properties:
                  access_token: { type: string }
                  token_type: { const: bearer }
                  expires_in: { type: integer, minimum: 1 }
        '401': { description: Identifiants invalides }
components:
  securitySchemes:
    bearerAuth:
      type: http
      scheme: bearer
      bearerFormat: JWT
  schemas:
    Entity:
      type: object
      required: [type, masked_value]
      properties:
        type: { type: string, enum: [cin, iban, payment_card, email, phone, internal_keyword] }
        masked_value: { type: string, description: Valeur masquée, jamais la valeur brute }
    Decision:
      type: object
      required: [request_id, image_class, risk_score, decision, entities, processing_ms, created_at]
      properties:
        request_id: { type: string, format: uuid }
        image_class: { type: string, enum: [document_sensible, capture_appli, photo_ecran, neutre] }
        risk_score: { type: number, minimum: 0, maximum: 1 }
        decision: { type: string, enum: [allow, alert, quarantine, block] }
        entities: { type: array, items: { $ref: '#/components/schemas/Entity' } }
        processing_ms: { type: integer, minimum: 0 }
        created_at: { type: string, format: date-time }
    WatermarkExtraction:
      type: object
      required: [status, user_id, timestamp, confidence]
      properties:
        status: { type: string, enum: [found, not_found, invalid] }
        user_id: { type: [string, 'null'] }
        timestamp: { type: [string, 'null'], format: date-time }
        confidence: { type: number, minimum: 0, maximum: 1 }
```

### Exemple de décision

```json
{
  "request_id": "9fb743e1-86cd-4fa0-a925-a5f7a81caf2d",
  "image_class": "document_sensible",
  "risk_score": 0.93,
  "decision": "quarantine",
  "entities": [
    {"type": "iban", "masked_value": "MA** **** **** **** **** **42"},
    {"type": "email", "masked_value": "a***@e******.test"}
  ],
  "processing_ms": 1840,
  "created_at": "2026-12-20T12:00:00Z"
}
```

## Événement SIEM JSON Lines

Un objet JSON complet par ligne dans `logs/events.jsonl`. Le producteur peut ajouter des champs techniques non sensibles seulement après accord de contrat; les clés ci-dessous constituent le minimum stable.

```json
{
  "schema_version": "1.0",
  "event_id": "e81ae9c2-dc0b-4fd2-9de6-b59b0dfe5a1e",
  "event_type": "dlp.decision",
  "timestamp": "2026-12-20T12:00:00Z",
  "request_id": "9fb743e1-86cd-4fa0-a925-a5f7a81caf2d",
  "actor_id": "synthetic-user-17",
  "channel": "upload",
  "image_class": "document_sensible",
  "risk_score": 0.93,
  "decision": "quarantine",
  "entities": [
    {"type": "iban", "masked_value": "MA** **** **** **** **** **42"},
    {"type": "email", "masked_value": "a***@e******.test"}
  ],
  "processing_ms": 1840,
  "policy_version": "1"
}
```

`actor_id` et `request_id` sont des identifiants synthétiques/de service, pas des entités détectées. Les événements ne contiennent ni OCR brut, ni nom de fichier, ni destinataire en clair, ni valeur d'entité, ni contenu d'image. Les types d'entités autorisés sont `cin`, `iban`, `payment_card`, `email`, `phone`, `internal_keyword`.
