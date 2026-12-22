"""SearchService: what gets sent to the sources, and how results are merged."""

import asyncio

from app.models import DocType, DocumentHit
from app.normalize.query import QueryNormalizer
from app.search import SearchService
from app.sources.base import SourceAdapter, SourceError, SourceResult

ALIASES = {"IMXRT1062": {"prefixes": ["MIMXRT1062"], "manufacturer": "NXP"}}


class RecordingAdapter(SourceAdapter):
    """Remembers every search term it receives and returns one fixed chip."""

    name = "recording"

    def __init__(self) -> None:
        self.received: list = []

    async def search(self, query):
        self.received.append(query)
        if query == "MIMXRT1062":  # like DigiKey: only the real prefix finds the chip
            return SourceResult(documents=[DocumentHit("RT1060 datasheet", DocType.DATASHEET, "https://nxp.com/rt1060.pdf",
                                                       "NXP", "MIMXRT1062DVJ6B", self.name)])
        return SourceResult(documents=[DocumentHit("Teensy board", DocType.DATASHEET, "https://sparkfun.com/teensy.pdf",
                                                   "SparkFun", "28368", self.name)])


class FailingAdapter(SourceAdapter):
    name = "down"

    async def search(self, query):
        raise SourceError("timeout")


def run(service, query):
    return asyncio.run(service.search(query))


def test_sources_get_the_users_text_not_an_object():
    adapter = RecordingAdapter()
    run(SearchService([adapter], QueryNormalizer(aliases={})), "stm32 f407")
    assert adapter.received == ["stm32 f407"]


def test_alias_also_searches_with_the_real_prefix():
    adapter = RecordingAdapter()
    run(SearchService([adapter], QueryNormalizer(aliases=ALIASES)), "i.MX RT1062")
    assert adapter.received == ["i.MX RT1062", "MIMXRT1062"]


def test_alias_search_finds_the_chip_and_drops_the_board():
    result = run(SearchService([RecordingAdapter()], QueryNormalizer(aliases=ALIASES)), "i.MX RT1062")
    assert [r.hit.part_number for r in result.hits] == ["MIMXRT1062DVJ6B"]


def test_failed_source_is_reported_once_even_with_two_terms():
    result = run(SearchService([FailingAdapter()], QueryNormalizer(aliases=ALIASES)), "i.MX RT1062")
    assert result.errors == ["down is unavailable"]


def test_search_terms_without_alias_is_just_the_raw_text():
    assert QueryNormalizer(aliases={}).normalize("esp32").search_terms == ("esp32",)
