"""Writes all standard part models as STL files: python -m warehome.models3d [target_dir]"""

import sys
from pathlib import Path

from warehome.models3d.parts import STANDARD_MODELS

DEFAULT_TARGET = Path("models")


def main() -> None:
    target_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_TARGET
    target_dir.mkdir(parents=True, exist_ok=True)
    for part_model in STANDARD_MODELS:
        model_path = target_dir / f"{part_model.model_key}.stl"
        model_path.write_bytes(part_model.to_stl())
        print(f"{model_path.name}: {part_model.model_title}")


if __name__ == "__main__":
    main()
