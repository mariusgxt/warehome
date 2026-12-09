import re
from dataclasses import dataclass

_OHM_PREFIX = {"": 1.0, "k": 1e3, "m": 1e6}
# For capacitance "m" means milli; nobody stocks megafarads.
_FARAD_PREFIX = {"": 1.0, "p": 1e-12, "n": 1e-9, "u": 1e-6, "m": 1e-3}

_OHM_PLAIN = re.compile(r"^(\d+(?:\.\d+)?)(k|m)?ohm$")
_OHM_SHORT = re.compile(r"^(\d+(?:\.\d+)?)(k|m)$")
_OHM_RKM = re.compile(r"^(\d+)([rkm])(\d+)$")
_OHM_R = re.compile(r"^(\d+(?:\.\d+)?)r$")
_FARAD = re.compile(r"^(\d+(?:\.\d+)?)(p|n|u|m)?f$")
_VOLT = re.compile(r"^(\d+(?:\.\d+)?)v$")


@dataclass(frozen=True)
class Quantity:
    quantity_value: float
    quantity_unit: str  # "ohm", "f" or "v"


class QuantityParser:
    """Reads electrical values from normalized tokens, including RKM notation like 4k7."""

    def parse(self, token: str) -> Quantity | None:
        if match := _OHM_PLAIN.match(token):
            return Quantity(float(match.group(1)) * _OHM_PREFIX[match.group(2) or ""], "ohm")
        if match := _OHM_RKM.match(token):
            rkm_multiplier = {"r": 1.0, "k": 1e3, "m": 1e6}[match.group(2)]
            return Quantity(float(f"{match.group(1)}.{match.group(3)}") * rkm_multiplier, "ohm")
        if match := _OHM_R.match(token):
            return Quantity(float(match.group(1)), "ohm")
        if match := _OHM_SHORT.match(token):
            return Quantity(float(match.group(1)) * _OHM_PREFIX[match.group(2)], "ohm")
        if match := _FARAD.match(token):
            return Quantity(float(match.group(1)) * _FARAD_PREFIX[match.group(2) or ""], "f")
        if match := _VOLT.match(token):
            return Quantity(float(match.group(1)), "v")
        return None

    @staticmethod
    def normalize_unit(raw_unit: str | None) -> str | None:
        if not raw_unit:
            return None
        unit_lowered = raw_unit.strip().casefold().replace("ω", "ohm")
        return {"Ω": "ohm", "ohm": "ohm", "f": "f", "farad": "f", "v": "v", "volt": "v"}.get(unit_lowered, unit_lowered)
