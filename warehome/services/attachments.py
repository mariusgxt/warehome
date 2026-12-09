import re
import uuid
from pathlib import Path
from typing import BinaryIO

from warehome.domain.models import Attachment
from warehome.repositories.items import AttachmentRepository, ItemRepository

_UNSAFE_CHARS = re.compile(r"[^A-Za-z0-9._ -]+")


class AttachmentTooLargeError(ValueError):
    pass


class AttachmentStore:
    """Keeps uploaded files (datasheets, STEP/STL models, photos) on disk next to the database.

    Files are stored under a random name: the original filename is only
    metadata, so odd or duplicate names can never escape or clash in the folder.
    """

    store_max_bytes = 200 * 1024 * 1024
    _chunk_bytes = 1024 * 1024

    def __init__(self, store_dir: Path, attachment_repository: AttachmentRepository, item_repository: ItemRepository):
        self.store_dir = store_dir
        self.attachment_repository = attachment_repository
        self.item_repository = item_repository
        self.store_dir.mkdir(parents=True, exist_ok=True)

    @staticmethod
    def safe_filename(raw_filename: str) -> str:
        filename_base = Path(raw_filename or "file").name
        return _UNSAFE_CHARS.sub("_", filename_base).strip() or "file"

    def save(self, item_id: int, raw_filename: str, content_type: str | None, file_stream: BinaryIO) -> Attachment:
        self.item_repository.get(item_id)
        attachment_filename = self.safe_filename(raw_filename)
        stored_name = f"{uuid.uuid4().hex}{Path(attachment_filename).suffix.lower()}"
        stored_path = self.store_dir / stored_name
        written_bytes = 0
        try:
            with stored_path.open("wb") as stored_file:
                while file_chunk := file_stream.read(self._chunk_bytes):
                    written_bytes += len(file_chunk)
                    if written_bytes > self.store_max_bytes:
                        raise AttachmentTooLargeError(f"file larger than {self.store_max_bytes // (1024 * 1024)} MB")
                    stored_file.write(file_chunk)
        except Exception:
            stored_path.unlink(missing_ok=True)
            raise
        return self.attachment_repository.create(
            item_id, attachment_filename, stored_name, content_type or "application/octet-stream", written_bytes
        )

    def resolve(self, attachment_id: int) -> tuple[Attachment, Path]:
        attachment, stored_name = self.attachment_repository.get_with_stored_name(attachment_id)
        return attachment, self.store_dir / stored_name

    def delete(self, attachment_id: int) -> None:
        _, stored_path = self.resolve(attachment_id)
        self.attachment_repository.delete(attachment_id)
        stored_path.unlink(missing_ok=True)

    def delete_for_item(self, item_id: int) -> None:
        for stored_name in self.attachment_repository.stored_names_for_item(item_id):
            (self.store_dir / stored_name).unlink(missing_ok=True)
