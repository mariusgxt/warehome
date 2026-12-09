import json
from pathlib import Path

from warehome.search.text import TextNormalizer

DEFAULT_SYNONYM_FILE = Path(__file__).resolve().parent.parent / "data" / "synonyms.json"


class SynonymRegistry:
    """Groups of words that mean the same thing when searching.

    Groups live in a JSON file rather than in code so users can extend them
    for their own vocabulary without touching Python.
    """

    def __init__(self, synonym_groups: list[list[str]], text_normalizer: TextNormalizer | None = None):
        self.text_normalizer = text_normalizer or TextNormalizer()
        self._synonym_index: dict[str, set[str]] = {}
        for group_words in synonym_groups:
            self.add_group(group_words)

    def add_group(self, group_words: list[str]) -> None:
        group_terms: set[str] = set()
        for group_word in group_words:
            group_terms.update(self.text_normalizer.tokenize(group_word) if " " in group_word else [self._single(group_word)])
        for group_term in group_terms:
            for lookup_key in {group_term, self.text_normalizer.stem(group_term)}:
                self._synonym_index.setdefault(lookup_key, set()).update(group_terms)

    def _single(self, word: str) -> str:
        word_tokens = self.text_normalizer.tokenize(word)
        return "".join(word_tokens) if word_tokens else word.casefold()

    def expand(self, token: str) -> set[str]:
        expanded_terms = set(self._synonym_index.get(token, set()))
        expanded_terms |= self._synonym_index.get(self.text_normalizer.stem(token), set())
        expanded_terms.discard(token)
        return expanded_terms

    @classmethod
    def from_files(cls, *synonym_paths: Path | None) -> "SynonymRegistry":
        registry_groups: list[list[str]] = []
        for synonym_path in synonym_paths:
            if synonym_path is not None and synonym_path.exists():
                registry_groups.extend(json.loads(synonym_path.read_text(encoding="utf-8"))["groups"])
        return cls(registry_groups)
