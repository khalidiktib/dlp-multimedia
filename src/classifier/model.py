"""MobileNetV3-small image classifier used by the DLP pipeline."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import torch
from torch import nn
from torchvision.models import MobileNet_V3_Small_Weights, mobilenet_v3_small

CLASSES = ("document_sensible", "capture_appli", "photo_ecran", "neutre")


def build_model(weights: Any = "DEFAULT") -> nn.Module:
    """Build MobileNetV3-small; ``weights=None`` avoids pretrained downloads."""
    if weights == "DEFAULT":
        weights = MobileNet_V3_Small_Weights.DEFAULT
        checkpoint = Path(torch.hub.get_dir()) / "checkpoints" / Path(weights.url).name
        if not checkpoint.is_file():
            raise FileNotFoundError(
                f"Poids pré-entraînés absents du cache torch : {checkpoint}; "
                "utilisez weights=None pour un modèle sans pré-entraînement"
            )
    model = mobilenet_v3_small(weights=weights)
    model.classifier[-1] = nn.Linear(model.classifier[-1].in_features, len(CLASSES))
    return model
