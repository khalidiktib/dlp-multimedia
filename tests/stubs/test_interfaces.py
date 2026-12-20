import inspect
from pathlib import Path

from PIL import Image

from src import stubs


def test_public_stub_functions_match_contract_signatures() -> None:
    expected = {
        "generate_dataset": ["output_dir", "seed"],
        "classify_image": ["image"],
        "train_classifier": ["data_dir", "mlflow_tracking_uri"],
        "evaluate_policy": ["image_class", "entities", "context", "policy"],
        "create_access_token": ["user_id", "role"],
        "analyze_upload": ["file", "context"],
        "record_audit": ["actor_id", "action", "resource_id", "metadata"],
        "embed_watermark": ["image", "user_id", "timestamp", "key"],
        "extract_watermark": ["image", "key"],
        "measure_quality": ["original", "watermarked"],
        "extract_text": ["image", "languages"],
        "detect_entities": ["text"],
        "mask_entity": ["entity_type", "value"],
        "screen_probability": ["image"],
        "build_siem_event": ["decision"],
        "append_event": ["event", "path"],
    }
    for name, parameters in expected.items():
        function = getattr(stubs, name)
        assert list(inspect.signature(function).parameters) == parameters


def test_stub_outputs_respect_basic_contract_values(tmp_path: Path) -> None:
    image = Image.new("RGB", (2, 2))
    assert stubs.classify_image(image) == ("neutre", 0.5)
    assert 0 <= stubs.screen_probability(image) <= 1
    assert stubs.evaluate_policy("neutre", [], {}, {}) == (0.0, "allow")
    assert stubs.extract_watermark(image, b"")["status"] == "not_found"
    assert stubs.mask_entity("email", "secret") == "******"
    stubs.generate_dataset(tmp_path / "synthetic")
    assert (tmp_path / "synthetic").is_dir()


def test_siem_event_stub_has_contract_keys_and_no_entity_values() -> None:
    event = stubs.build_siem_event({"entities": [{"type": "email", "value": "secret"}]})
    assert {
        "schema_version", "event_id", "event_type", "timestamp", "request_id",
        "actor_id", "channel", "image_class", "risk_score", "decision", "entities",
        "processing_ms", "policy_version",
    } <= event.keys()
    assert "secret" not in repr(event)

