import re

# Canonical spelling for units so "9 Volt", "9V" and "9-volt" all end up as "9v".
UNIT_ALIASES: dict[str, str] = {
    "v": "v", "volt": "v", "mv": "mv",
    "a": "a", "amp": "a", "ampere": "a", "ma": "ma", "mah": "mah",
    "w": "w", "watt": "w",
    "ohm": "ohm", "kohm": "kohm", "mohm": "mohm", "kiloohm": "kohm", "megaohm": "mohm", "r": "r", "k": "k", "m": "m",
    "f": "f", "farad": "f", "pf": "pf", "nf": "nf", "uf": "uf", "mf": "mf",
    "mm": "mm", "cm": "cm",
}

_CHAR_MAP = str.maketrans({"ä": "ae", "ö": "oe", "ü": "ue", "ß": "ss", "Ω": "ohm", "ω": "ohm", "µ": "u", "μ": "u", "'": "", "’": ""})
_DECIMAL_COMMA = re.compile(r"(?<=\d),(?=\d)")
_TOKEN_PATTERN = re.compile(r"\d+(?:\.\d+)?[a-z]*\d*|[a-z][a-z0-9]*")
_NUMBER_PATTERN = re.compile(r"^\d+(?:\.\d+)?$")
_NUMBER_WITH_UNIT = re.compile(r"^(\d+(?:\.\d+)?)([a-z]+)$")
# Order matters: longer suffixes first, and only strip when a real word stem remains.
_STEM_SUFFIXES = ("en", "er", "n", "e", "s")


class TextNormalizer:
    """Turns free text into comparable tokens.

    German umlauts are folded to ae/oe/ue instead of dropped so "Lötzinn" and
    "Loetzinn" meet, and number+unit pairs are glued so "9 Volt" matches "9V".
    """

    def normalize(self, text: str) -> str:
        text_lowered = text.translate(_CHAR_MAP).casefold().translate(_CHAR_MAP)
        return _DECIMAL_COMMA.sub(".", text_lowered)

    def tokenize(self, text: str) -> list[str]:
        raw_tokens = _TOKEN_PATTERN.findall(self.normalize(text))
        merged_tokens: list[str] = []
        token_index = 0
        while token_index < len(raw_tokens):
            token_current = raw_tokens[token_index]
            token_next = raw_tokens[token_index + 1] if token_index + 1 < len(raw_tokens) else None
            if token_next is not None and _NUMBER_PATTERN.match(token_current) and token_next in UNIT_ALIASES:
                merged_tokens.append(token_current + UNIT_ALIASES[token_next])
                token_index += 2
                continue
            merged_tokens.append(self._canonical_unit(token_current))
            token_index += 1
        return merged_tokens

    @staticmethod
    def _canonical_unit(token: str) -> str:
        unit_match = _NUMBER_WITH_UNIT.match(token)
        if unit_match and unit_match.group(2) in UNIT_ALIASES:
            return unit_match.group(1) + UNIT_ALIASES[unit_match.group(2)]
        return token

    @staticmethod
    def stem(token: str) -> str:
        if not token.isalpha():
            return token
        for stem_suffix in _STEM_SUFFIXES:
            if token.endswith(stem_suffix) and len(token) - len(stem_suffix) >= 4:
                return token[: -len(stem_suffix)]
        return token
