"""Lazy CPU inference for the trained classifier."""

from __future__ import annotations

import time
from pathlib import Path

import torch
from PIL import Image
from torchvision import transforms

from src.classifier.model import CLASSES, build_model

_model: torch.nn.Module | None = None
_transform = transforms.Compose(
    [transforms.Resize((224, 224)), transforms.ToTensor(),
     transforms.Normalize((0.485, 0.456, 0.406), (0.229, 0.224, 0.225))]
)


def _load_model() -> torch.nn.Module:
    global _model
    if _model is None:
        path = Path("models/classifier.pt")
        if not path.is_file():
            raise FileNotFoundError(f"Poids du classifieur absents : {path}; lancez src/ml/train.py")
        model = build_model(weights=None)
        model.load_state_dict(torch.load(path, map_location="cpu", weights_only=True))
        model.eval()
        _model = model
    return _model


def classify_image(image: Image.Image) -> tuple[str, float]:
    """Return the predicted class and softmax confidence for one image."""
    started = time.perf_counter()
    model = _load_model()
    tensor = _transform(image.convert("RGB")).unsqueeze(0)
    with torch.inference_mode():
        probabilities = model(tensor).softmax(dim=1)[0]
    index = int(probabilities.argmax())
    # Keep the measured per-image duration available for service instrumentation.
    classify_image.last_duration_ms = (time.perf_counter() - started) * 1000
    return CLASSES[index], float(probabilities[index])


classify_image.last_duration_ms = 0.0
