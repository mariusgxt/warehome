import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class AppSettings:
    """Runtime settings, read from environment so the same code runs on a desktop and in a container."""

    settings_data_dir: Path
    settings_host: str = "0.0.0.0"
    settings_port: int = 8420
    settings_extra_synonyms: Path | None = None

    @property
    def settings_db_path(self) -> Path:
        return self.settings_data_dir / "warehome.db"

    @property
    def settings_attachment_dir(self) -> Path:
        return self.settings_data_dir / "attachments"

    @classmethod
    def from_env(cls) -> "AppSettings":
        env_extra_synonyms = os.environ.get("WAREHOME_SYNONYMS")
        return cls(
            settings_data_dir=Path(os.environ.get("WAREHOME_DATA_DIR", "data")).resolve(),
            settings_host=os.environ.get("WAREHOME_HOST", "0.0.0.0"),
            settings_port=int(os.environ.get("WAREHOME_PORT", "8420")),
            settings_extra_synonyms=Path(env_extra_synonyms) if env_extra_synonyms else None,
        )
