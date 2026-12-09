from warehome.domain.models import SearchResult
from warehome.repositories.items import ItemRepository
from warehome.repositories.storage_units import StorageUnitRepository
from warehome.search.engine import SearchDocument, SearchEngine
from warehome.search.quantities import QuantityParser
from warehome.services.locations import LocationResolver


class SearchService:
    """Feeds the current inventory into the search engine.

    Documents are rebuilt per query. For a home inventory with a few thousand
    rows that is fast enough and avoids keeping a separate index in sync.
    """

    def __init__(self, search_engine: SearchEngine, unit_repository: StorageUnitRepository, item_repository: ItemRepository):
        self.search_engine = search_engine
        self.unit_repository = unit_repository
        self.item_repository = item_repository

    def _build_documents(self) -> list[SearchDocument]:
        storage_units = self.unit_repository.list_all()
        location_resolver = LocationResolver(storage_units)
        search_documents: list[SearchDocument] = []
        for storage_unit in storage_units:
            for compartment in storage_unit.compartments:
                compartment_range = None
                compartment_range_unit = QuantityParser.normalize_unit(compartment.compartment_value_unit)
                if compartment.compartment_value_min is not None and compartment.compartment_value_max is not None and compartment_range_unit:
                    compartment_range = (compartment.compartment_value_min, compartment.compartment_value_max, compartment_range_unit)
                search_documents.append(
                    self.search_engine.make_document(
                        "compartment",
                        compartment.compartment_label,
                        [
                            (3.0, compartment.compartment_label),
                            (2.0, " ".join(compartment.compartment_keywords)),
                            (0.5, compartment.compartment_notes),
                        ],
                        document_location_path=location_resolver.compartment_path(compartment.compartment_id),
                        unit_id=storage_unit.unit_id,
                        compartment_id=compartment.compartment_id,
                        document_value_range=compartment_range,
                    )
                )
        for item in self.item_repository.list():
            search_documents.append(
                self.search_engine.make_document(
                    "item",
                    item.item_name,
                    [
                        (3.0, item.item_name),
                        (2.0, " ".join(item.item_keywords)),
                        (0.5, f"{item.item_notes} {item.item_location_note}"),
                    ],
                    document_location_path=location_resolver.compartment_path(item.compartment_id) or (
                        [item.item_location_note] if item.item_location_note else []
                    ),
                    unit_id=location_resolver.unit_of_compartment(item.compartment_id),
                    compartment_id=item.compartment_id,
                    item_id=item.item_id,
                )
            )
        return search_documents

    def search(self, query_text: str) -> SearchResult:
        return SearchResult(search_query=query_text, search_hits=self.search_engine.search(query_text, self._build_documents()))
