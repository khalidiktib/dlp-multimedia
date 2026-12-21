"""Train and evaluate the four-class classifier from a manifest dataset."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import random
import subprocess
from pathlib import Path
from typing import Any

import mlflow
import numpy as np
import torch
from PIL import Image
from sklearn.metrics import confusion_matrix, precision_recall_fscore_support
from torch.utils.data import DataLoader, Dataset
from torchvision import transforms

from src.classifier.model import CLASSES, build_model


class ManifestDataset(Dataset):
    def __init__(self, root: Path, records: list[dict[str, Any]], image_size: int, training: bool):
        self.root, self.records = root, records
        augmentation = [transforms.RandomRotation(5)] if training else []
        self.transform = transforms.Compose(
            [transforms.Resize((image_size, image_size)), *augmentation,
             transforms.ToTensor(), transforms.Normalize((0.485, 0.456, 0.406),
                                                          (0.229, 0.224, 0.225))]
        )

    def __len__(self) -> int:
        return len(self.records)

    def __getitem__(self, index: int) -> tuple[torch.Tensor, int]:
        record = self.records[index]
        path = (self.root / record["path"]).resolve()
        if self.root.resolve() not in path.parents:
            raise ValueError("manifest path escapes dataset directory")
        with Image.open(path) as image:
            return self.transform(image.convert("RGB")), CLASSES.index(record["class"])


def _metrics(labels: list[int], predictions: list[int]) -> dict[str, float]:
    precision, recall, f1, _ = precision_recall_fscore_support(
        labels, predictions, labels=list(range(len(CLASSES))), zero_division=0
    )
    result = {}
    for i, name in enumerate(CLASSES):
        result[f"{name}_precision"] = float(precision[i])
        result[f"{name}_recall"] = float(recall[i])
        result[f"{name}_f1"] = float(f1[i])
    nonsensitive = [i for i, label in enumerate(labels) if label != CLASSES.index("document_sensible")]
    result["document_sensible_false_positive_rate"] = (
        sum(predictions[i] == CLASSES.index("document_sensible") for i in nonsensitive) / len(nonsensitive)
        if nonsensitive else 0.0
    )
    return result


def _evaluate(model: torch.nn.Module, loader: DataLoader) -> tuple[list[int], list[int]]:
    model.eval()
    labels, predictions = [], []
    with torch.inference_mode():
        for images, targets in loader:
            outputs = model(images)
            labels.extend(targets.tolist())
            predictions.extend(outputs.argmax(dim=1).tolist())
    return labels, predictions


def train_classifier(
    data_dir: str | Path, mlflow_tracking_uri: str, *, epochs: int = 5,
    seed: int = 42, image_size: int = 224, lr: float = 0.001,
) -> dict[str, Any]:
    """Train using the manifest's existing split assignments and log the run."""
    root = Path(data_dir)
    manifest_path = root / "manifest.json"
    manifest_bytes = manifest_path.read_bytes()
    records = json.loads(manifest_bytes)
    if not records or any(r.get("class") not in CLASSES or r.get("split") not in {"train", "val", "test"}
                          for r in records):
        raise ValueError("manifest vide ou classe/split invalide")
    splits = {name: [r for r in records if r["split"] == name] for name in ("train", "val", "test")}
    if any(not rows for rows in splits.values()):
        raise ValueError("le manifest doit contenir des exemples train, val et test")
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    torch.set_num_threads(1)
    mlflow.set_tracking_uri(mlflow_tracking_uri)
    git_commit = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True,
                                text=True, check=False).stdout.strip() or "unknown"
    loaders = {name: DataLoader(ManifestDataset(root, rows, image_size, name == "train"),
                                batch_size=8, shuffle=name == "train")
               for name, rows in splits.items()}
    model = build_model()
    optimizer = torch.optim.AdamW(model.parameters(), lr=lr)
    criterion = torch.nn.CrossEntropyLoss()
    results: dict[str, Any] = {}
    with mlflow.start_run() as run:
        mlflow.log_params({"seed": seed, "epochs": epochs, "lr": lr, "image_size": image_size,
                           "manifest_sha256": hashlib.sha256(manifest_bytes).hexdigest(),
                           "git_commit": git_commit})
        for epoch in range(epochs):
            model.train()
            for images, labels in loaders["train"]:
                optimizer.zero_grad()
                loss = criterion(model(images), labels)
                loss.backward()
                optimizer.step()
            labels, predictions = _evaluate(model, loaders["val"])
            metrics = _metrics(labels, predictions)
            mlflow.log_metrics({f"val_{key}": value for key, value in metrics.items()}, step=epoch)
        labels, predictions = _evaluate(model, loaders["test"])
        test_metrics = _metrics(labels, predictions)
        mlflow.log_metrics({f"test_{key}": value for key, value in test_metrics.items()})
        matrix = confusion_matrix(labels, predictions, labels=list(range(len(CLASSES))))
        out = Path("models")
        out.mkdir(exist_ok=True)
        torch.save(model.state_dict(), out / "classifier.pt")
        with (out / "confusion_matrix.csv").open("w", newline="") as handle:
            writer = csv.writer(handle)
            writer.writerow(["true/predicted", *CLASSES])
            for name, row in zip(CLASSES, matrix):
                writer.writerow([name, *row.tolist()])
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        figure, axis = plt.subplots()
        axis.imshow(matrix, cmap="Blues")
        axis.set(xticks=range(4), yticks=range(4), xticklabels=CLASSES,
                 yticklabels=CLASSES, xlabel="Prédiction", ylabel="Vérité")
        figure.tight_layout()
        figure.savefig(out / "confusion_matrix.png")
        plt.close(figure)
        mlflow.log_artifact(str(out / "confusion_matrix.csv"))
        mlflow.log_artifact(str(out / "confusion_matrix.png"))
        templates = {}
        for template in sorted({r.get("template", "inconnu") for r in splits["test"]}):
            subset = [i for i, record in enumerate(splits["test"])
                      if record.get("template", "inconnu") == template]
            template_metrics = _metrics([labels[i] for i in subset], [predictions[i] for i in subset])
            templates[template] = template_metrics
            mlflow.log_metrics({f"test_template_{template}_{key}": value
                                for key, value in template_metrics.items()})
        meta = {"classes": list(CLASSES), "image_size": image_size, "seed": seed,
                "epochs": epochs, "manifest_sha256": hashlib.sha256(manifest_bytes).hexdigest(),
                "test_metrics": test_metrics, "test_metrics_by_template": templates,
                "mlflow_run_id": run.info.run_id}
        (out / "meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
        mlflow.log_artifact(str(out / "meta.json"))
        results = meta
    return results


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data-dir", type=Path, required=True)
    parser.add_argument("--mlflow-tracking-uri", default="http://localhost:5000")
    parser.add_argument("--epochs", type=int, default=5)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--image-size", type=int, default=224)
    args = parser.parse_args()
    train_classifier(args.data_dir, args.mlflow_tracking_uri, epochs=args.epochs,
                     seed=args.seed, image_size=args.image_size)


if __name__ == "__main__":
    main()
