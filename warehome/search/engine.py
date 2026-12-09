from dataclasses import dataclass, field

from warehome.domain.models import SearchHit
from warehome.search.quantities import QuantityParser
from warehome.search.synonyms import SynonymRegistry
from warehome.search.text import TextNormalizer

# A literal query word may match loosely (prefix, inside compound words);
# synonyms only match tightly, otherwise "akku" would drag in half the shelf.
_DIRECT_TERM_WEIGHT = 1.0
_SYNONYM_TERM_WEIGHT = 0.6
_RANGE_HIT_SCORE = 3.0


@dataclass
class SearchDocument:
    """Anything findable, flattened to weighted token fields so compartments and items rank on one scale."""

    document_type: str
    document_title: str
    document_fields: list[tuple[float, list[str]]]
    document_location_path: list[str]
    unit_id: int | None = None
    compartment_id: int | None = None
    item_id: int | None = None
    document_value_range: tuple[float, float, str] | None = None
    document_stems: list[tuple[float, list[str]]] = field(default_factory=list)


@dataclass(frozen=True)
class QueryTerm:
    term_text: str
    term_weight: float
    term_is_synonym: bool
    term_origin: str


class SearchEngine:
    def __init__(self, synonym_registry: SynonymRegistry, text_normalizer: TextNormalizer | None = None):
        self.synonym_registry = synonym_registry
        self.text_normalizer = text_normalizer or TextNormalizer()
        self.quantity_parser = QuantityParser()

    def make_document(self, document_type: str, document_title: str, weighted_texts: list[tuple[float, str]], **document_refs) -> SearchDocument:
        document_fields = [(field_weight, self.text_normalizer.tokenize(field_text)) for field_weight, field_text in weighted_texts]
        search_document = SearchDocument(document_type, document_title, document_fields, **document_refs)
        search_document.document_stems = [
            (field_weight, [self.text_normalizer.stem(field_token) for field_token in field_tokens])
            for field_weight, field_tokens in document_fields
        ]
        return search_document

    def _expand_query(self, query_text: str) -> list[list[QueryTerm]]:
        query_groups: list[list[QueryTerm]] = []
        for query_token in self.text_normalizer.tokenize(query_text):
            token_terms = [QueryTerm(query_token, _DIRECT_TERM_WEIGHT, False, query_token)]
            token_terms += [
                QueryTerm(synonym_term, _SYNONYM_TERM_WEIGHT, True, query_token)
                for synonym_term in sorted(self.synonym_registry.expand(query_token))
            ]
            query_groups.append(token_terms)
        return query_groups

    def _match_strength(self, query_term: QueryTerm, field_token: str, field_stem: str) -> float:
        term_text = query_term.term_text
        term_stem = self.text_normalizer.stem(term_text)
        if term_text == field_token or term_stem == field_stem:
            return 1.0
        prefix_min, substring_min = (4, 5) if query_term.term_is_synonym else (2, 4)
        if len(term_text) >= prefix_min and field_token.startswith(term_text):
            return 0.9
        if len(term_stem) >= substring_min and term_stem in field_token:
            return 0.7
        return 0.0

    def _score_token(self, token_terms: list[QueryTerm], search_document: SearchDocument) -> tuple[float, str | None]:
        best_score, best_term = 0.0, None
        for query_term in token_terms:
            for (field_weight, field_tokens), (_, field_stems) in zip(search_document.document_fields, search_document.document_stems):
                for field_token, field_stem in zip(field_tokens, field_stems):
                    term_score = field_weight * query_term.term_weight * self._match_strength(query_term, field_token, field_stem)
                    if term_score > best_score:
                        best_score, best_term = term_score, query_term.term_text
        range_score = self._score_range(token_terms[0].term_text, search_document)
        if range_score > best_score:
            best_score, best_term = range_score, token_terms[0].term_text
        return best_score, best_term

    def _score_range(self, query_token: str, search_document: SearchDocument) -> float:
        if search_document.document_value_range is None:
            return 0.0
        query_quantity = self.quantity_parser.parse(query_token)
        if query_quantity is None:
            return 0.0
        range_min, range_max, range_unit = search_document.document_value_range
        if query_quantity.quantity_unit == range_unit and range_min <= query_quantity.quantity_value <= range_max:
            return _RANGE_HIT_SCORE
        return 0.0

    def search(self, query_text: str, search_documents: list[SearchDocument], hit_limit: int = 50) -> list[SearchHit]:
        query_groups = self._expand_query(query_text)
        if not query_groups:
            return []
        scored_hits: list[tuple[int, float, SearchHit]] = []
        for search_document in search_documents:
            document_score, document_matched_tokens, document_terms = 0.0, 0, []
            for token_terms in query_groups:
                token_score, token_term = self._score_token(token_terms, search_document)
                if token_score > 0:
                    document_score += token_score
                    document_matched_tokens += 1
                    document_terms.append(token_term)
            if document_matched_tokens == 0:
                continue
            scored_hits.append(
                (
                    document_matched_tokens,
                    document_score,
                    SearchHit(
                        hit_type=search_document.document_type,
                        hit_score=round(document_score, 3),
                        hit_matched_terms=document_terms,
                        hit_title=search_document.document_title,
                        hit_location_path=search_document.document_location_path,
                        unit_id=search_document.unit_id,
                        compartment_id=search_document.compartment_id,
                        item_id=search_document.item_id,
                    ),
                )
            )
        if not scored_hits:
            return []
        # Prefer documents that cover every query word; fall back to partial matches only if none does.
        best_coverage = max(hit_coverage for hit_coverage, _, _ in scored_hits)
        scored_hits = [scored_hit for scored_hit in scored_hits if scored_hit[0] == best_coverage]
        scored_hits.sort(key=lambda scored_hit: (scored_hit[1], scored_hit[2].hit_type == "item"), reverse=True)
        return [scored_hit[2] for scored_hit in scored_hits[:hit_limit]]
