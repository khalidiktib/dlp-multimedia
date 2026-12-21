"""Generate a reproducible, entirely synthetic image dataset."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import random
import sys
from pathlib import Path

import numpy as np
from faker import Faker
from PIL import Image, ImageDraw, ImageFilter, ImageFont

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.ml.dataset import CLASSES, image_path, make_iban, make_luhn_number

WIDTH, HEIGHT = 720, 960
FONT_DIR = Path(__file__).resolve().parent / "fonts"
KEYWORDS = ("CONFIDENTIEL", "USAGE INTERNE", "NE PAS DIFFUSER")


def _font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    name = "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
    return ImageFont.truetype(str(FONT_DIR / name), size)


def _entities(rng: random.Random, fake: Faker, source_id: str) -> list[dict[str, str]]:
    choices = ["cin", "iban", "payment_card", "email", "phone", "internal_keyword"]
    rng.shuffle(choices)
    result = []
    for kind in choices[:rng.randint(1, 4)]:
        unique = int.from_bytes(hashlib.sha256(source_id.encode()).digest()[:8], "big")
        if kind == "cin":
            value = f"{('AB', 'CD', 'EF', 'GH')[unique % 4]}{unique % 1_000_000:06d}"
        elif kind == "iban":
            value = make_iban("MA", f"{unique:024d}")
        elif kind == "payment_card":
            value = make_luhn_number("4", 16, random.Random(unique))
        elif kind == "email":
            value = f"contact{unique:x}@example.test"
        elif kind == "phone":
            value = f"+212 6{unique % 100_000_000:08d}"
        else:
            value = f"{KEYWORDS[unique % len(KEYWORDS)]}-{unique:016x}"
        result.append({"type": kind, "value": value})
    return result


def _document(rng: random.Random, fake: Faker, template: str, source_id: str) -> tuple[Image.Image, list[dict[str, str]]]:
    layouts = {
        "facture": ("FACTURE", "#17365d", "#e8eef6"),
        "contrat": ("CONTRAT DE SERVICE", "#5a2638", "#f3e8eb"),
        "releve_bancaire": ("RELEVÉ BANCAIRE", "#176b58", "#e6f2ed"),
        "formulaire": ("FORMULAIRE", "#a45a12", "#fbf0df"),
    }
    title, accent, pale = layouts[template]
    entities = _entities(rng, fake, source_id)
    im = Image.new("RGB", (WIDTH, HEIGHT), "white")
    draw = ImageDraw.Draw(im)
    draw.rectangle((0, 0, WIDTH, 128), fill=accent)
    draw.text((42, 34), title, fill="white", font=_font(32, True))
    draw.text((44, 152), f"Référence SYN-{rng.randrange(100000, 999999)}", fill="#333333", font=_font(17))
    draw.text((44, 190), f"Émis le {rng.randrange(1, 29):02d}/06/2026", fill="#555555", font=_font(16))
    draw.rounded_rectangle((40, 240, 680, 340), 12, fill=pale)
    draw.text((62, 262), f"Client : {fake.name()}", fill="#222222", font=_font(19, True))
    draw.text((62, 300), "Document de démonstration synthétique", fill="#444444", font=_font(16))
    y = 375
    for entity in entities:
        label = {"payment_card": "CARTE", "internal_keyword": "MENTION"}.get(entity["type"], entity["type"].upper())
        draw.text((48, y), f"{label} : {entity['value']}", fill="#202020", font=_font(17))
        y += 42
    draw.line((45, 570, 675, 570), fill=accent, width=3)
    draw.text((48, 594), "Détail", fill=accent, font=_font(20, True))
    for i in range(6):
        yy = 640 + i * 42
        draw.rectangle((48, yy, 672, yy + 27), fill=pale if i % 2 == 0 else "#ffffff")
        draw.rectangle((62, yy + 10, rng.randint(250, 630), yy + 15), fill="#b9c1cb")
    return im, entities


def _app_capture(rng: random.Random, fake: Faker, app: str, source_id: str) -> tuple[Image.Image, list[dict[str, str]]]:
    specs = {
        "portail": ("Portail Démo", "#153b67", "Bienvenue"),
        "crm": ("CRM Atlas", "#6e3d83", "Fiches clients"),
        "messagerie": ("Messagerie interne", "#126b65", "Boîte de réception"),
    }
    title, accent, heading = specs[app]
    entities = _entities(rng, fake, source_id)
    im = Image.new("RGB", (WIDTH, HEIGHT), "#e9edf2")
    draw = ImageDraw.Draw(im)
    draw.rectangle((0, 0, WIDTH, 82), fill=accent)
    draw.text((30, 24), title, fill="white", font=_font(25, True))
    draw.rounded_rectangle((35, 120, 685, 330), 18, fill="white")
    draw.text((65, 148), heading, fill=accent, font=_font(27, True))
    draw.text((65, 202), fake.first_name(), fill="#333333", font=_font(21))
    draw.rounded_rectangle((65, 255, 330, 300), 10, fill=accent)
    draw.text((90, 266), "Ouvrir le tableau", fill="white", font=_font(17, True))
    for i in range(4):
        y = 370 + i * 125
        draw.rounded_rectangle((35, y, 685, y + 96), 12, fill="white")
        draw.text((60, y + 15), rng.choice(("Activité récente", "Mes demandes", "Notifications")),
                  fill="#354052", font=_font(18, True))
        text = entities[i % len(entities)]["value"] if entities and i < len(entities) else fake.catch_phrase()
        draw.text((60, y + 52), text[:55], fill="#555555", font=_font(15))
    return im, entities


def _neutral(rng: random.Random, template: str | None = None) -> tuple[Image.Image, str]:
    if template is None:
        im = Image.new("RGB", (WIDTH, HEIGHT), rng.choice(("#d9e6d0", "#e8d6c7", "#d2e1e8")))
        draw = ImageDraw.Draw(im)
        draw.rectangle((0, 590, WIDTH, HEIGHT), fill="#829b72")
        for _ in range(18):
            x, y, radius = rng.randrange(WIDTH), rng.randrange(150, 670), rng.randrange(25, 85)
            draw.ellipse((x-radius, y-radius, x+radius, y+radius), fill=rng.choice(("#668c66", "#91aa78", "#b8c98a")))
        draw.polygon([(0, 780), (230, 520), (460, 780)], fill="#9e7654")
        draw.polygon([(250, 780), (530, 470), (WIDTH, 780)], fill="#b08b65")
        return im, "paysage"
    titles = {"lettre": "Lettre de bienvenue", "menu": "Menu du jour", "notice": "Notice d'utilisation", "article": "Les jardins urbains"}
    im = Image.new("RGB", (WIDTH, HEIGHT), "#fffdf8")
    draw = ImageDraw.Draw(im)
    draw.rectangle((0, 0, WIDTH, 108), fill="#47735d")
    draw.text((42, 30), titles[template], fill="white", font=_font(27, True))
    for i in range(13):
        y = 145 + i * 54
        if i % 4 == 0:
            draw.text((48, y), rng.choice(("Informations pratiques", "À découvrir", "Conseils et idées")), fill="#315943", font=_font(19, True))
        else:
            draw.rectangle((50, y + 8, rng.randint(360, 670), y + 15), fill="#b9c6bd")
            draw.rectangle((50, y + 25, rng.randint(330, 630), y + 32), fill="#d0d8d2")
    return im, template


def _moire(im: Image.Image, rng: random.Random) -> Image.Image:
    im = im.convert("RGB")
    width, height = im.size
    period = rng.uniform(24, 58)
    angle = math.radians(rng.uniform(0, 180))
    amplitude = rng.uniform(0.02, 0.06)
    curve_period = rng.uniform(180, 420)
    curve_strength = rng.uniform(0.12, 0.38)
    phase = rng.uniform(0, 2 * math.pi)
    yy, xx = np.mgrid[0:height, 0:width]
    across = -xx * math.sin(angle) + yy * math.cos(angle)
    along = xx * math.cos(angle) + yy * math.sin(angle)
    curved_phase = (along + curve_strength * curve_period * np.sin(2 * math.pi * across / curve_period + phase))
    bands = np.sin(curved_phase * (2 * math.pi / period) + phase)
    base = np.asarray(im, dtype=np.float32)
    lum = base @ np.array([0.2126, 0.7152, 0.0722], dtype=np.float32)
    added = lum * bands
    added *= amplitude * lum.mean() / (added.std() + 1e-8)
    return Image.fromarray(np.uint8(np.clip(base + added[..., None], 0, 255)))


def _screen_photo(im: Image.Image, rng: random.Random) -> Image.Image:
    width, height = im.size
    angle = rng.uniform(-12, 12)
    radians = math.radians(angle)
    scale = min(width / (abs(width * math.cos(radians)) + abs(height * math.sin(radians))),
                height / (abs(width * math.sin(radians)) + abs(height * math.cos(radians))))
    im = im.resize((max(1, int(width * scale)), max(1, int(height * scale))), Image.Resampling.LANCZOS)
    im = im.rotate(angle, resample=Image.Resampling.BICUBIC, expand=True, fillcolor="#f5f5f5")
    border = rng.randint(18, 34)
    scene = Image.new("RGB", (width + 2 * border + 36, height + 2 * border + 36), "#514d49")
    bezel = Image.new("RGB", (width + 2 * border, height + 2 * border), "#17191b")
    bezel.paste(im, (border, border))
    scene.paste(bezel, (18, 18))
    scene = scene.filter(ImageFilter.GaussianBlur(rng.uniform(0.15, 0.55)))
    scene = _moire(scene, rng)
    return scene.resize((scene.width * 3 // 2, scene.height * 3 // 2), Image.Resampling.LANCZOS)


def _augment(source: Image.Image, image_class: str, variant: int, rng: random.Random) -> Image.Image:
    im = source.copy().convert("RGB")
    if variant == 1 and image_class != "photo_ecran":
        im = im.rotate(rng.choice((-3, -2, 2, 3)), resample=Image.Resampling.BICUBIC, fillcolor="#f5f5f5")
    elif variant == 2:
        im = im.filter(ImageFilter.GaussianBlur(radius=0.8))
    elif variant == 3:
        arr = np.asarray(im, dtype=np.float32)
        noise = np.random.default_rng(rng.randrange(2**32)).normal(0, 5, arr.shape)
        im = Image.fromarray(np.uint8(np.clip(arr + noise, 0, 255)))
    if image_class == "photo_ecran":
        im = _screen_photo(im, rng)
    if variant in (2, 4):
        import io
        buf = io.BytesIO()
        im.save(buf, format="JPEG", quality=82 if variant == 2 else 68)
        buf.seek(0)
        im = Image.open(buf).convert("RGB")
    return im


def _source_splits(image_class: str, count: int, seed: int) -> list[str]:
    """Allocate source documents to splits in 70/15/15 proportions."""
    source_count = max(3, math.ceil(count / 3)) if count >= 3 else count
    if not source_count:
        return []
    sizes = [math.floor(source_count * share) for share in (0.70, 0.15, 0.15)]
    for index in sorted(range(3), key=lambda i: (-(source_count * (0.70, 0.15, 0.15)[i] - sizes[i]), i))[:source_count - sum(sizes)]:
        sizes[index] += 1
    if source_count >= 3:
        for index in range(3):
            if sizes[index] == 0:
                donor = max(range(3), key=lambda i: sizes[i])
                sizes[donor] -= 1
                sizes[index] = 1
    sources = [f"{image_class}-source-{i:02d}" for i in range(source_count)]
    random.Random(f"{seed}:{image_class}").shuffle(sources)
    return [split for split, size in zip(("train", "val", "test"), sizes) for _ in range(size)]


def generate_dataset(output_dir: Path, seed: int = 42, per_class: int = 12) -> None:
    """Write images and a per-image truth manifest, keeping each source in one split."""
    if per_class < 1:
        raise ValueError("per_class must be at least 1")
    output_dir = Path(output_dir)
    manifest = []
    for image_class in CLASSES:
        source_count = max(3, math.ceil(per_class / 3)) if per_class >= 3 else per_class
        split_list = _source_splits(image_class, per_class, seed)
        # Give each source one view, then distribute remaining views round-robin.
        variant_counts = [1] * source_count
        for index in range(per_class - source_count):
            variant_counts[index % source_count] += 1
        sources = [(split_list[i], i, variant_counts[i]) for i in range(source_count)]
        for split, source_no, variants in sources:
            source_id = f"{image_class}-source-{source_no:02d}"
            source_seed = int.from_bytes(hashlib.sha256(f"{seed}:{source_id}".encode()).digest()[:8], "big")
            source_rng, fake = random.Random(source_seed), Faker("fr_FR")
            fake.seed_instance(source_seed)
            if image_class == "document_sensible":
                template = ("facture", "contrat", "releve_bancaire", "formulaire")[source_no % 4]
                base, entities = _document(source_rng, fake, template, source_id)
            elif image_class == "capture_appli":
                template = ("portail", "crm", "messagerie")[source_no % 3]
                base, entities = _app_capture(source_rng, fake, template, source_id)
            elif image_class == "photo_ecran":
                # Rotate through every application and document template, with documents dominant.
                templates = ("facture", "contrat", "releve_bancaire", "formulaire",
                             "portail", "crm", "messagerie")
                template = templates[source_no % len(templates)]
                if template in ("portail", "crm", "messagerie"):
                    base, entities = _app_capture(source_rng, fake, template, source_id)
                else:
                    base, entities = _document(source_rng, fake, template, source_id)
            else:
                template = "paysage" if source_no % 2 == 0 else source_rng.choice(("lettre", "menu", "notice", "article"))
                base, template = _neutral(source_rng, None if template == "paysage" else template)
                entities = []
            for variant in range(variants):
                variant_seed = int.from_bytes(hashlib.sha256(f"{source_seed}:{variant}".encode()).digest()[:8], "big")
                image = _augment(base, image_class, variant, random.Random(variant_seed))
                path = image_path(output_dir, split, image_class, f"{source_id}-v{variant:02d}.png")
                path.parent.mkdir(parents=True, exist_ok=True)
                image.save(path, format="PNG", optimize=True)
                manifest.append({"path": str(path.relative_to(output_dir)), "class": image_class,
                                 "source_id": source_id, "split": split, "template": template,
                                 "entities": entities})
    (output_dir / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate the synthetic DLP image dataset.")
    parser.add_argument("--output-dir", type=Path, default=Path("data"))
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--per-class", type=int, default=12)
    args = parser.parse_args()
    generate_dataset(args.output_dir, seed=args.seed, per_class=args.per_class)
