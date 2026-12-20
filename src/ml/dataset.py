"""Synthetic image dataset helpers for the four DLP image classes."""

from __future__ import annotations

import hashlib
import random
from pathlib import Path

CLASSES = ("document_sensible", "capture_appli", "photo_ecran", "neutre")
SPLITS = ("train", "val", "test")


def split_for_source(source_id: str, seed: int = 42) -> str:
    """Assign a source document to one stable split (all its views stay together)."""
    digest = hashlib.sha256(f"{seed}:{source_id}".encode("utf-8")).digest()
    bucket = int.from_bytes(digest[:8], "big") % 10
    return "train" if bucket < 7 else "val" if bucket < 8 else "test"


def make_iban(country: str, bban: str) -> str:
    """Build an IBAN from a country code and BBAN using ISO 13616 mod 97."""
    country = country.upper()
    bban = "".join(bban.split()).upper()
    if len(country) != 2 or not country.isalpha() or not bban.isalnum():
        raise ValueError("country must be two letters and BBAN must be alphanumeric")
    rearranged = f"{bban}{country}00"
    numeric = "".join(str(ord(c) - 55) if c.isalpha() else c for c in rearranged)
    check_digits = f"{98 - (int(numeric) % 97):02d}"
    return f"{country}{check_digits}{bban}"


def is_valid_iban(value: str) -> bool:
    """Return whether an IBAN has valid structure and mod-97 check digits."""
    compact = "".join(value.split()).upper()
    if len(compact) < 5 or len(compact) > 34 or not compact.isalnum():
        return False
    if not compact[:2].isalpha() or not compact[2:4].isdigit():
        return False
    rearranged = compact[4:] + compact[:4]
    remainder = 0
    for char in rearranged:
        digits = str(ord(char) - 55) if char.isalpha() else char
        for digit in digits:
            remainder = (remainder * 10 + int(digit)) % 97
    return remainder == 1


def make_luhn_number(prefix: str, length: int, rng: random.Random) -> str:
    """Create a synthetic numeric identifier with a valid Luhn check digit."""
    if not prefix.isdigit() or not 2 <= length <= 19 or len(prefix) >= length:
        raise ValueError("prefix and length do not describe a valid numeric identifier")
    body = prefix + "".join(str(rng.randrange(10)) for _ in range(length - len(prefix) - 1))
    total = 0
    for index, char in enumerate(reversed(body)):
        digit = int(char) * (2 if index % 2 == 0 else 1)
        total += digit - 9 if digit > 9 else digit
    return body + str((-total) % 10)


def is_valid_luhn(value: str) -> bool:
    """Return whether a digit string passes the Luhn checksum."""
    digits = "".join(c for c in value if c.isdigit())
    if not digits or any(not (c.isdigit() or c.isspace() or c == "-") for c in value):
        return False
    total = 0
    for index, char in enumerate(reversed(digits)):
        digit = int(char)
        if index % 2:
            digit *= 2
            if digit > 9:
                digit -= 9
        total += digit
    return total % 10 == 0


def image_path(output_dir: Path, split: str, image_class: str, filename: str) -> Path:
    """Return a conventional split/class destination, rejecting unknown labels."""
    if split not in SPLITS or image_class not in CLASSES:
        raise ValueError("unknown split or image class")
    return output_dir / split / image_class / filename
