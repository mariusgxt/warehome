import pytest

from warehome.search.quantities import Quantity, QuantityParser
from warehome.search.text import TextNormalizer


@pytest.mark.parametrize(
    ("raw_text", "expected_tokens"),
    [
        ("9 Volt Batterie", ["9v", "batterie"]),
        ("9-Volt-Block", ["9v", "block"]),
        ("Lötzinn", ["loetzinn"]),
        ("10Ω bis 470Ω", ["10ohm", "bis", "470ohm"]),
        ("2,2 kOhm", ["2.2kohm"]),
        ("IC's", ["ics"]),
        ("1N4148", ["1n4148"]),
    ],
)
def test_tokenize(raw_text, expected_tokens):
    assert TextNormalizer().tokenize(raw_text) == expected_tokens


@pytest.mark.parametrize(
    ("token", "expected"),
    [
        ("220ohm", Quantity(220, "ohm")),
        ("4k7", Quantity(4700, "ohm")),
        ("2.2kohm", Quantity(2200, "ohm")),
        ("1mohm", Quantity(1_000_000, "ohm")),
        ("100k", Quantity(100_000, "ohm")),
        ("100nf", Quantity(pytest.approx(1e-7), "f")),
        ("9v", Quantity(9, "v")),
        ("batterie", None),
    ],
)
def test_quantity_parser(token, expected):
    assert QuantityParser().parse(token) == expected
