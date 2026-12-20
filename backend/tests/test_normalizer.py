from app.models import DocType, DocumentHit
from app.normalize.query import QueryNormalizer
from app.ranking.relevance import is_relevant

REAL = QueryNormalizer()   # uses aliases.json


def hit(part_number: str) -> DocumentHit:
    return DocumentHit("t", DocType.DATASHEET, "u", "m", part_number, "digikey")


def test_plain_query_has_only_its_own_prefix():
    nq = QueryNormalizer(aliases={}).normalize("stm32 f407")
    assert nq.key == "STM32F407"
    assert nq.prefixes == ("STM32F407",)
    assert nq.manufacturer is None


def test_alias_adds_the_real_prefix_and_manufacturer():
    nq = QueryNormalizer(aliases={"SAMD21": {"prefixes": ["ATSAMD21"], "manufacturer": "Microchip"}}).normalize("samd21")
    assert nq.prefixes == ("SAMD21", "ATSAMD21")
    assert nq.manufacturer == "Microchip"


def test_marketing_name_with_dots_and_spaces():
    assert "MIMXRT1062" in REAL.normalize("i.MX RT1062").prefixes


def test_aliases_fix_the_real_misses():
    assert is_relevant(hit("ATSAMD21G18A-AU"), REAL.normalize("samd21"))
    assert is_relevant(hit("MIMXRT1062DVL6B"), REAL.normalize("i.MX RT1062"))
    assert is_relevant(hit("R7FA4M1AB3CFM#AA0"), REAL.normalize("RA4M1"))
    assert is_relevant(hit("SC0914(13)"), REAL.normalize("rp2040"))


def test_alias_does_not_pull_in_sibling_products():
    assert not is_relevant(hit("SC0915"), REAL.normalize("rp2040"))   # that's the Pico board


def test_empty_alias_dict_stays_empty():
    assert QueryNormalizer(aliases={}).normalize("samd21").prefixes == ("SAMD21",)