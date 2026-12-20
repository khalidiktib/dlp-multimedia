from __future__ import annotations

import random

from src.ml.dataset import is_valid_iban, is_valid_luhn, make_iban, make_luhn_number


def test_generated_iban_passes_mod97_and_rejects_changed_check_digit() -> None:
    iban = make_iban("MA", "123456789012345678901234")
    assert is_valid_iban(iban)
    altered = iban[:2] + ("00" if iban[2:4] != "00" else "01") + iban[4:]
    assert not is_valid_iban(altered)


def test_generated_card_passes_luhn_and_rejects_changed_final_digit() -> None:
    card = make_luhn_number("4", 16, random.Random(7))
    assert is_valid_luhn(card)
    changed = card[:-1] + str((int(card[-1]) + 1) % 10)
    assert not is_valid_luhn(changed)

