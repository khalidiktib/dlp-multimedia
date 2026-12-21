import torch
from PIL import Image

from src.classifier import inference
from src.classifier.model import CLASSES, build_model


def test_model_has_four_ordered_outputs_without_pretrained_weights():
    torch.set_num_threads(1)
    model = build_model(weights=None)
    with torch.inference_mode():
        output = model(torch.zeros(1, 3, 224, 224))
    assert output.shape == (1, 4)
    assert CLASSES == ("document_sensible", "capture_appli", "photo_ecran", "neutre")


def test_inference_loads_local_weights_lazily_once(tmp_path, monkeypatch):
    torch.set_num_threads(1)
    model = build_model(weights=None)
    monkeypatch.chdir(tmp_path)
    (tmp_path / "models").mkdir()
    torch.save(model.state_dict(), tmp_path / "models" / "classifier.pt")
    monkeypatch.setattr(inference, "_model", None)
    label, confidence = inference.classify_image(Image.new("RGB", (32, 32)))
    first_model = inference._model
    label2, confidence2 = inference.classify_image(Image.new("RGB", (32, 32)))
    assert label in CLASSES and label2 in CLASSES
    assert 0 <= confidence <= 1 and 0 <= confidence2 <= 1
    assert inference._model is first_model
    assert inference.classify_image.last_duration_ms >= 0
