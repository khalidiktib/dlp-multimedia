from __future__ import annotations

import json
import random
import shutil
from collections import defaultdict
from pathlib import Path

from PIL import Image

from scripts.generate_dataset import generate_dataset
from src.ml.dataset import is_valid_iban, is_valid_luhn


def test_small_dataset_manifest_and_checksums(tmp_path: Path) -> None:
    output = tmp_path / "dataset"
    generate_dataset(output, seed=103, per_class=3)

    manifest = json.loads((output / "manifest.json").read_text(encoding="utf-8"))
    assert len(manifest) == 12
    assert all((output / row["path"]).is_file() for row in manifest)
    splits_by_source: dict[str, set[str]] = defaultdict(set)
    for row in manifest:
        splits_by_source[row["source_id"]].add(row["split"])
        for entity in row["entities"]:
            if entity["type"] == "iban":
                assert is_valid_iban(entity["value"])
            elif entity["type"] == "payment_card":
                assert is_valid_luhn(entity["value"])
    assert all(len(splits) == 1 for splits in splits_by_source.values())


def test_same_seed_produces_same_manifest(tmp_path: Path) -> None:
    first, second = tmp_path / "first", tmp_path / "second"
    generate_dataset(first, seed=17, per_class=3)
    generate_dataset(second, seed=17, per_class=3)
    assert (first / "manifest.json").read_bytes() == (second / "manifest.json").read_bytes()


def test_entities_are_source_unique_and_present_for_each_class(tmp_path: Path) -> None:
    output = tmp_path / "dataset"
    generate_dataset(output, seed=42, per_class=20)
    rows = json.loads((output / "manifest.json").read_text(encoding="utf-8"))
    entities_by_source: dict[str, dict[str, str]] = {}
    for row in rows:
        if row["class"] == "neutre":
            assert row["entities"] == []
        else:
            assert row["entities"]
        entities_by_source.setdefault(row["source_id"], {e["type"]: e["value"] for e in row["entities"]})
        assert entities_by_source[row["source_id"]] == {e["type"]: e["value"] for e in row["entities"]}
    sources_by_type: dict[str, set[str]] = defaultdict(set)
    values_by_type: dict[str, set[str]] = defaultdict(set)
    for source, entities in entities_by_source.items():
        for kind, value in entities.items():
            sources_by_type[kind].add(source)
            values_by_type[kind].add(value)
    for kind, sources in sources_by_type.items():
        assert len(values_by_type[kind]) >= len(sources)


def test_photo_document_templates_and_moire_amplitude(tmp_path: Path) -> None:
    import numpy as np

    from scripts.generate_dataset import _moire

    output = tmp_path / "dataset"
    generate_dataset(output, seed=42, per_class=20)
    rows = json.loads((output / "manifest.json").read_text(encoding="utf-8"))
    photos = [row for row in rows if row["class"] == "photo_ecran"]
    doc_templates = {"releve_bancaire", "facture", "contrat", "formulaire"}
    assert sum(row["template"] in doc_templates for row in photos) >= 8
    base = np.full((200, 200, 3), 128, dtype=np.uint8)
    altered = np.asarray(_moire(Image.fromarray(base), random.Random(4)), dtype=float)
    added_luminance = (altered - base).mean(axis=2)
    ratio = added_luminance.std() / (base.mean())
    assert 0.02 <= ratio <= 0.06


def test_tesseract_reads_photo_screens(tmp_path: Path) -> None:
    if shutil.which("tesseract") is None:
        import pytest
        pytest.skip("Tesseract is not installed")
    import pytesseract

    output = tmp_path / "dataset"
    generate_dataset(output, seed=42, per_class=20)
    rows = [row for row in json.loads((output / "manifest.json").read_text(encoding="utf-8"))
            if row["class"] == "photo_ecran"][:20]
    counts = []
    for row in rows:
        data = pytesseract.image_to_data(Image.open(output / row["path"]), lang="fra+eng",
                                         config="--psm 6", output_type=pytesseract.Output.DICT)
        counts.append(sum(bool(word.strip()) for word in data["text"]))
    assert min(counts) > 0
    assert sorted(counts)[len(counts) // 2] >= 15
