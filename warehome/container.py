from warehome.config import AppSettings
from warehome.db import Database
from warehome.repositories.items import AttachmentRepository, ItemRepository
from warehome.repositories.rooms import RoomRepository
from warehome.repositories.shopping import ShoppingRepository
from warehome.repositories.storage_units import CompartmentRepository, StorageUnitRepository
from warehome.search.engine import SearchEngine
from warehome.search.synonyms import DEFAULT_SYNONYM_FILE, SynonymRegistry
from warehome.services.attachments import AttachmentStore
from warehome.services.backup import BackupService
from warehome.services.inventory import InventoryService
from warehome.services.presets import PresetCatalog
from warehome.services.search_service import SearchService
from warehome.services.shopping_service import ShoppingService
from warehome.services.unit_service import UnitService


class ServiceContainer:
    """Wires repositories and services once at startup.

    Hand-written wiring instead of a DI framework: the graph is small, and
    tests can build a container against a temporary database in one line.
    """

    def __init__(self, settings: AppSettings, database: Database | None = None):
        self.settings = settings
        self.database = database or Database(settings.settings_db_path)

        self.compartment_repository = CompartmentRepository(self.database)
        self.unit_repository = StorageUnitRepository(self.database, self.compartment_repository)
        self.attachment_repository = AttachmentRepository(self.database)
        self.item_repository = ItemRepository(self.database, self.attachment_repository)
        self.shopping_repository = ShoppingRepository(self.database)
        self.room_repository = RoomRepository(self.database)

        self.synonym_registry = SynonymRegistry.from_files(DEFAULT_SYNONYM_FILE, settings.settings_extra_synonyms)
        self.search_service = SearchService(SearchEngine(self.synonym_registry), self.unit_repository, self.item_repository)
        self.unit_service = UnitService(self.unit_repository, self.compartment_repository)
        self.inventory_service = InventoryService(self.item_repository, self.unit_repository)
        self.shopping_service = ShoppingService(self.shopping_repository, self.item_repository)
        self.attachment_store = AttachmentStore(settings.settings_attachment_dir, self.attachment_repository, self.item_repository)
        self.preset_catalog = PresetCatalog()
        self.backup_service = BackupService(
            self.database, self.unit_repository, self.compartment_repository, self.item_repository, self.shopping_repository,
            self.room_repository,
        )
