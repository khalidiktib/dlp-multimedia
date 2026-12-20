"""Implementations déterministes et minimales des contrats inter-lots.

Ces fonctions servent au câblage initial. Elles ne réalisent aucune analyse réelle.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, BinaryIO

from PIL import Image


def generate_dataset(output_dir: Path, seed: int = 42) -> None:
    """Prépare le répertoire de sortie sans générer de données réelles."""
    del seed
    output_dir.mkdir(parents=True, exist_ok=True)


def classify_image(image: Image.Image) -> tuple[str, float]:
    """Retourne la classe neutre par défaut et une confiance valide."""
    del image
    return "neutre", 0.5


def train_classifier(data_dir: Path, mlflow_tracking_uri: str) -> dict[str, Any]:
    """Retourne un résultat de stub sans entraîner ni journaliser de modèle."""
    del data_dir, mlflow_tracking_uri
    return {"status": "stub", "metrics": {}}


def evaluate_policy(
    image_class: str,
    entities: list[dict[str, Any]],
    context: dict[str, Any],
    policy: dict[str, Any],
) -> tuple[float, str]:
    """Décision neutre et valide en attendant le moteur de politique."""
    del image_class, entities, context, policy
    return 0.0, "allow"


def create_access_token(user_id: str, role: str) -> str:
    """Jeton factice opaque; aucun secret ou JWT n'est créé."""
    del user_id, role
    return "stub-token"


def analyze_upload(file: BinaryIO, context: dict[str, Any]) -> dict[str, Any]:
    """Retourne une décision de forme contractuelle sans lire le fichier."""
    del file, context
    return {
        "request_id": "00000000-0000-4000-8000-000000000000",
        "image_class": "neutre",
        "risk_score": 0.0,
        "decision": "allow",
        "entities": [],
        "processing_ms": 0,
        "created_at": "2026-12-20T00:00:00Z",
    }


def record_audit(actor_id: str, action: str, resource_id: str, metadata: dict[str, Any]) -> None:
    """No-op conforme à l'interface d'audit."""
    del actor_id, action, resource_id, metadata


def embed_watermark(image: Image.Image, user_id: str, timestamp: str, key: bytes) -> Image.Image:
    """Retourne l'image inchangée; aucun tatouage n'est inséré."""
    del user_id, timestamp, key
    return image.copy()


def extract_watermark(image: Image.Image, key: bytes) -> dict[str, Any]:
    """Indique qu'aucun tatouage n'a été trouvé."""
    del image, key
    return {"status": "not_found", "user_id": None, "timestamp": None, "confidence": 0.0}


def measure_quality(original: Image.Image, watermarked: Image.Image) -> dict[str, float]:
    """Fournit une mesure factice pour un pipeline intégrable."""
    del original, watermarked
    return {"psnr": 0.0, "ber": 1.0}


def extract_text(image: Image.Image, languages: str = "fra+eng") -> str:
    """OCR factice: retourne une chaîne vide."""
    del image, languages
    return ""


def detect_entities(text: str) -> list[dict[str, Any]]:
    """Ne détecte aucune entité et n'expose donc aucune donnée sensible."""
    del text
    return []


def mask_entity(entity_type: str, value: str) -> str:
    """Masque entièrement la valeur reçue."""
    del entity_type
    return "*" * len(value)


def screen_probability(image: Image.Image) -> float:
    """Probabilité neutre factice dans l'intervalle contractuel."""
    del image
    return 0.0


def build_siem_event(decision: dict[str, Any]) -> dict[str, Any]:
    """Construit un événement minimal sans copier de données sensibles."""
    del decision
    return {
        "schema_version": "1.0",
        "event_id": "00000000-0000-4000-8000-000000000001",
        "event_type": "dlp.decision",
        "timestamp": "2026-12-20T00:00:00Z",
        "request_id": "00000000-0000-4000-8000-000000000000",
        "actor_id": "synthetic-stub",
        "channel": "upload",
        "image_class": "neutre",
        "risk_score": 0.0,
        "decision": "allow",
        "entities": [],
        "processing_ms": 0,
        "policy_version": "1",
    }


def append_event(event: dict[str, Any], path: Path = Path("logs/events.jsonl")) -> None:
    """No-op: le stub ne crée ni fichier ni événement persistant."""
    del event, path

