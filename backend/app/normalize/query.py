"""Turns what the user typed into a NormalizedQuery the rest of the app can use."""

import json
from dataclasses import dataclass
from pathlib import Path

from app.normalize.text import normalize

ALIAS_PATH = Path(__file__).parent / "aliases.json"


@dataclass(frozen=True)
class NormalizedQuery:
    raw: str                       # what the user typed
    key: str                       # normalize(raw)
    prefixes: tuple[str, ...]      # part-number starts that count as relevant: key + alias prefixes
    manufacturer: str | None = None

    @property
    def search_terms(self) -> tuple[str, ...]:
        """Texts to send to the sources: what the user typed, plus each alias prefix.

        "i.MX RT1062" alone finds only boards at DigiKey; "MIMXRT1062" finds the chips.
        """
        alias_prefixes = [p for p in self.prefixes if p != self.key]
        return tuple(dict.fromkeys([self.raw, *alias_prefixes]))  # dict.fromkeys: drop duplicates, keep order


class QueryNormalizer:
    """Cleans the query and applies the alias table."""

    def __init__(self, aliases: dict | None = None) -> None:
        if aliases is None:  # not "aliases or ...": an empty dict {} must stay empty
            with ALIAS_PATH.open(encoding="utf-8") as f:
                aliases = json.load(f)
        # normalize the keys too, so "i.MX RT1062" written in the file still matches
        self._aliases = {normalize(key): value for key, value in aliases.items()}

    def normalize(self, raw: str) -> NormalizedQuery:
        key = normalize(raw)
        alias = self._aliases.get(key)

        if alias:
            prefixes = (key, *(normalize(p) for p in alias.get("prefixes", [])))
            manufacturer = alias.get("manufacturer")
        else:
            prefixes = (key,)
            manufacturer = None

        return NormalizedQuery(raw=raw, key=key, prefixes=prefixes, manufacturer=manufacturer)
