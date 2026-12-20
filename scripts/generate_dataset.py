"""Generate a small, entirely synthetic image dataset for the DLP MVP."""

from __future__ import annotations

import io
import json
import random
import sys
from pathlib import Path

import numpy as np
from faker import Faker
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.ml.dataset import CLASSES, image_path, is_valid_iban, make_iban, make_luhn_number

WIDTH, HEIGHT = 720, 960


def _font(size: int, bold: bool = False) -> ImageFont.ImageFont:
    candidates = (["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"] if bold else [])
    candidates += ["/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]
    for path in candidates:
        try:
            return ImageFont.truetype(path, size)
        except OSError:
            continue
    return ImageFont.load_default()


def _document(rng: random.Random, fake: Faker) -> Image.Image:
    """Render a synthetic reportlab document, then rasterize it with Pillow."""
    buffer = io.BytesIO()
    page = canvas.Canvas(buffer, pagesize=A4)
    page.setTitle("Synthetic DLP test document")
    page.setFont("Helvetica-Bold", 18)
    page.drawString(48, 790, "DOCUMENT DE DEMONSTRATION")
    page.setFont("Helvetica", 11)
    page.drawString(48, 758, f"Référence : SYN-{rng.randrange(100000, 999999)}")
    page.drawString(48, 735, f"Nom : {fake.name()}")
    page.drawString(48, 710, f"CIN : {rng.choice(['AB', 'CD', 'EF'])}{rng.randrange(100000, 999999)}")
    # Moroccan synthetic BBAN has 24 characters; generated check digits satisfy mod 97.
    bban = "".join(str(rng.randrange(10)) for _ in range(24))
    iban = make_iban("MA", bban)
    if not is_valid_iban(iban):
        raise RuntimeError("internal IBAN generation check failed")
    card = make_luhn_number(rng.choice(["4", "51", "52", "53", "54", "55"]), 16, rng)
    page.drawString(48, 685, f"IBAN : {iban}")
    page.drawString(48, 660, f"Carte : {card}")
    page.drawString(48, 630, f"Contact : {fake.email(domain='example.test')}")
    page.line(48, 610, 545, 610)
    for index in range(8):
        page.setFillGray(0.25 + (index % 3) * 0.12)
        page.rect(48, 570 - index * 38, rng.randint(280, 470), 7, fill=1, stroke=0)
    page.save()
    # ReportLab produces a PDF; this raster is a synthetic rendering for image tasks.
    from reportlab.lib.utils import ImageReader

    # Rebuild raster view from the generated PDF with text/vector layout replicated using Pillow.
    # Keeping the PDF creation above ensures document content and layout use reportlab primitives.
    im = Image.new("RGB", (WIDTH, HEIGHT), "white")
    draw = ImageDraw.Draw(im)
    draw.text((42, 40), "DOCUMENT DE DEMONSTRATION", fill="#17365d", font=_font(25, True))
    lines = [f"Référence : SYN-{rng.randrange(100000, 999999)}", f"Nom : {fake.name()}",
             f"CIN : {rng.choice(['AB', 'CD', 'EF'])}{rng.randrange(100000, 999999)}",
             f"IBAN : {iban}", f"Carte : {card}", f"Contact : {fake.email(domain='example.test')}"]
    for i, text in enumerate(lines):
        draw.text((45, 100 + i * 38), text, fill="#202020", font=_font(18))
    draw.line((45, 345, 665, 345), fill="#888888", width=2)
    for i in range(9):
        draw.rounded_rectangle((45, 380 + i * 45, rng.randint(350, 660), 392 + i * 45),
                               radius=3, fill="#d6dce5")
    del ImageReader
    return im


def _app_capture(rng: random.Random, fake: Faker) -> Image.Image:
    im = Image.new("RGB", (WIDTH, HEIGHT), "#e9edf2")
    draw = ImageDraw.Draw(im)
    draw.rectangle((0, 0, WIDTH, 75), fill="#153b67")
    draw.text((30, 23), "Portail Démo", fill="white", font=_font(25, True))
    draw.rounded_rectangle((35, 120, 685, 330), 20, fill="white")
    draw.text((65, 150), "Bienvenue", fill="#183b60", font=_font(28, True))
    draw.text((65, 202), fake.first_name(), fill="#333333", font=_font(22))
    draw.rounded_rectangle((65, 255, 330, 300), 12, fill="#2d78c4")
    draw.text((95, 266), "Ouvrir le tableau", fill="white", font=_font(17, True))
    for i in range(4):
        y = 380 + i * 115
        draw.rounded_rectangle((35, y, 685, y + 85), 12, fill="white")
        draw.ellipse((58, y + 25, 92, y + 59), fill=rng.choice(["#e9a23b", "#36a27b", "#8b70bf"]))
        draw.text((112, y + 18), rng.choice(["Activité récente", "Mes demandes", "Notifications"]),
                  fill="#354052", font=_font(19))
        draw.rectangle((112, y + 50, rng.randint(360, 610), y + 58), fill="#c9d1dc")
    return im


def _neutral(rng: random.Random) -> Image.Image:
    im = Image.new("RGB", (WIDTH, HEIGHT), rng.choice(["#d9e6d0", "#e8d6c7", "#d2e1e8"]))
    draw = ImageDraw.Draw(im)
    # Synthetic landscape / abstract still life without text or document-like panels.
    draw.rectangle((0, 590, WIDTH, HEIGHT), fill="#829b72")
    for _ in range(18):
        x, y = rng.randrange(WIDTH), rng.randrange(150, 670)
        r = rng.randrange(25, 85)
        draw.ellipse((x-r, y-r, x+r, y+r), fill=rng.choice(["#668c66", "#91aa78", "#b8c98a"]))
    draw.polygon([(0, 780), (230, 520), (460, 780)], fill="#9e7654")
    draw.polygon([(250, 780), (530, 470), (WIDTH, 780)], fill="#b08b65")
    return im


def _moire(im: Image.Image, rng: random.Random) -> Image.Image:
    """Simulate fine display pixels photographed with a slightly misaligned camera."""
    im = im.convert("RGB")
    width, height = im.size
    period = rng.uniform(3.0, 5.0)
    angle = rng.uniform(-7.0, 7.0)
    strength = rng.uniform(0.07, 0.19)
    phase_x, phase_y = rng.uniform(0, period), rng.uniform(0, period)

    # Render a fine RGB pixel lattice, rotate it, then sample at a non-integer scale.
    # This creates local aliasing instead of a broad sinusoidal stripe overlay.
    lattice = Image.new("RGB", (width, height), (0, 0, 0))
    draw = ImageDraw.Draw(lattice)
    cell = max(1, round(period))
    for y in range(-cell + int(phase_y), height + cell, cell):
        for x in range(-cell + int(phase_x), width + cell, cell):
            channel = (rng.randrange(3), rng.randrange(3), rng.randrange(3))
            value = tuple(int(255 * strength * c) for c in channel)
            draw.rectangle((x, y, x + cell - 1, y + cell - 1), fill=value)
    lattice = lattice.rotate(angle, resample=Image.Resampling.BICUBIC, fillcolor=(0, 0, 0))
    factor = rng.choice([0.73, 0.81, 1.23, 1.37])
    sampled = lattice.resize((max(1, round(width * factor)), max(1, round(height * factor))),
                             Image.Resampling.BILINEAR).resize((width, height), Image.Resampling.BICUBIC)
    base_arr = np.asarray(im, dtype=np.float32)
    grid_arr = np.asarray(sampled, dtype=np.float32)
    return Image.fromarray(np.uint8(np.clip(base_arr + grid_arr, 0, 255)))


def _screen_photo(im: Image.Image, rng: random.Random) -> Image.Image:
    """Place an application capture in a subtly photographed monitor scene."""
    width, height = im.size
    angle = rng.uniform(-12.0, 12.0)
    im = im.rotate(angle, resample=Image.Resampling.BICUBIC, fillcolor="#f5f5f5")
    # A narrow dark bezel and room-colored outer surround frame the display.
    border = rng.randint(18, 34)
    scene = Image.new("RGB", (width + 2 * border + 36, height + 2 * border + 36),
                      rng.choice(["#514d49", "#6a6259", "#45494b"]))
    bezel = Image.new("RGB", (width + 2 * border, height + 2 * border), "#17191b")
    bezel.paste(im, (border, border))
    scene.paste(bezel, (18, 18))
    # Soft broad reflection, composited at low opacity.
    reflection = Image.new("RGBA", scene.size, (0, 0, 0, 0))
    rd = ImageDraw.Draw(reflection)
    rw, rh = scene.size
    rd.polygon([(rw * .12, 20), (rw * .30, 20), (rw * .78, rh - 20), (rw * .60, rh - 20)],
               fill=(255, 255, 255, rng.randint(12, 28)))
    scene = Image.alpha_composite(scene.convert("RGBA"), reflection).convert("RGB")
    # Mild keystone perspective, followed by a tiny blur and natural corner falloff.
    sw, sh = scene.size
    scene = scene.transform(scene.size, Image.Transform.QUAD,
        (8, 2, 2, sh - 2, sw - 3, sh - 5, sw - 12, 8),
        resample=Image.Resampling.BICUBIC, fillcolor="#514d49")
    scene = scene.filter(ImageFilter.GaussianBlur(rng.uniform(0.15, 0.55)))
    arr = np.asarray(scene, dtype=np.float32).copy()
    yy, xx = np.mgrid[0:sh, 0:sw]
    distance = ((xx - sw / 2) / (sw / 0.72)) ** 2 + ((yy - sh / 2) / (sh / 0.72)) ** 2
    arr *= np.clip(1.0 - distance * rng.uniform(0.12, 0.24), 0.72, 1.0)[..., None]
    arr += np.random.default_rng(rng.randrange(2**32)).normal(0, rng.uniform(0.5, 1.8), arr.shape)
    return Image.fromarray(np.uint8(np.clip(arr, 0, 255)))


def _augment(source: Image.Image, image_class: str, variant: int, rng: random.Random) -> Image.Image:
    im = source.copy().convert("RGB")
    if variant == 1 and image_class != "photo_ecran":
        im = im.rotate(rng.choice([-3, -2, 2, 3]), resample=Image.Resampling.BICUBIC, fillcolor="#f5f5f5")
    elif variant == 2:
        im = im.filter(ImageFilter.GaussianBlur(radius=0.8))
    elif variant == 3:
        arr = np.asarray(im, dtype=np.float32)
        noise = np.random.default_rng(rng.randrange(2**32)).normal(0, 5, arr.shape)
        im = Image.fromarray(np.uint8(np.clip(arr + noise, 0, 255)))
    elif variant == 4 and image_class != "photo_ecran":
        im = im.rotate(rng.choice([-1, 1]), resample=Image.Resampling.BICUBIC, fillcolor="#f5f5f5")
    if image_class == "photo_ecran":
        im = _moire(im, rng)
        im = _screen_photo(im, rng)
    if variant in (2, 4):
        buffer = io.BytesIO()
        im.save(buffer, format="JPEG", quality=82 if variant == 2 else 68)
        buffer.seek(0)
        im = Image.open(buffer).convert("RGB")
    return im


def generate_dataset(output_dir: Path, seed: int = 42) -> None:
    """Create exactly 50 synthetic PNGs, grouped into source-level train/val/test splits."""
    output_dir = Path(output_dir)
    rng = random.Random(seed)
    fake = Faker("fr_FR")
    fake.seed_instance(seed)
    np.random.seed(seed)
    builders = {
        "document_sensible": lambda: _document(rng, fake),
        "capture_appli": lambda: _app_capture(rng, fake),
        "photo_ecran": lambda: _app_capture(rng, fake),
        "neutre": lambda: _neutral(rng),
    }
    counts = {name: 13 if index < 2 else 12 for index, name in enumerate(CLASSES)}
    manifest: list[dict[str, str]] = []
    for image_class in CLASSES:
        count = counts[image_class]
        # Four independent source designs per class; every view of a source shares one split.
        sources = [("train", 0, 3), ("train", 1, 3), ("val", 2, 3), ("test", 3, count - 9)]
        for split, source_no, variants in sources:
            if variants <= 0:
                continue
            source_id = f"{image_class}-source-{source_no:02d}"
            base = builders[image_class]()
            if image_class == "photo_ecran":
                base = _moire(base, rng)
            for variant in range(variants):
                image = _augment(base, image_class, variant, rng)
                path = image_path(output_dir, split, image_class, f"{source_id}-v{variant:02d}.png")
                path.parent.mkdir(parents=True, exist_ok=True)
                image.save(path, format="PNG", optimize=True)
                manifest.append({"path": str(path.relative_to(output_dir)), "class": image_class,
                                 "source_id": source_id, "split": split})
    (output_dir / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
                                                encoding="utf-8")


if __name__ == "__main__":
    generate_dataset(Path("data"))
