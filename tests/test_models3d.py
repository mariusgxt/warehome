import struct

import pytest

from warehome.models3d.parts import STANDARD_MODELS, CoinCell


def bounds(stl_bytes):
    triangle_count = struct.unpack_from("<I", stl_bytes, 80)[0]
    points = []
    for index in range(triangle_count):
        values = struct.unpack_from("<12f", stl_bytes, 84 + 50 * index)
        points += [values[3:6], values[6:9], values[9:12]]
    return [(min(p[axis] for p in points), max(p[axis] for p in points)) for axis in range(3)]


def test_coin_cell_matches_standard_size():
    (x_min, x_max), _, (z_min, z_max) = bounds(CoinCell("t", "t", 20.0, 3.2).to_stl())
    assert x_max - x_min == pytest.approx(20.0, abs=0.01)
    assert z_max - z_min == pytest.approx(3.2, abs=0.01)


def test_nine_volt_block_overall_size():
    model = next(m for m in STANDARD_MODELS if m.model_key == "battery_9v_6f22")
    (x_min, x_max), (y_min, y_max), (z_min, z_max) = bounds(model.to_stl())
    assert (round(x_max - x_min, 1), round(y_max - y_min, 1), round(z_max - z_min, 1)) == (26.5, 17.5, 48.5)


def test_model_keys_unique():
    keys = [m.model_key for m in STANDARD_MODELS]
    assert len(keys) == len(set(keys))


@pytest.mark.parametrize("model_key, expected_xy", [
    ("lcd_1602a", (80.0, 36.0)),
    ("oled_091_128x32", (38.0, 12.0)),
    ("seven_segment_5461as", (50.4, 19.0)),
    ("seven_segment_5011as", (12.6, 19.0)),
])
def test_display_footprints(model_key, expected_xy):
    model = next(m for m in STANDARD_MODELS if m.model_key == model_key)
    (x_min, x_max), (y_min, y_max), _ = bounds(model.to_stl())
    assert (round(x_max - x_min, 1), round(y_max - y_min, 1)) == expected_xy


def test_sg90_flange_span_and_height():
    model = next(m for m in STANDARD_MODELS if m.model_key == "servo_sg90")
    (x_min, x_max), _, (z_min, z_max) = bounds(model.to_stl())
    assert round(x_max - x_min, 1) == 32.5
    assert round(z_max - z_min, 1) == 29.9
