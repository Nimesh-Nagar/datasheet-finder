from app.models import DocType, DocumentHit
from app.ranking.relevance import is_relevant, normalize


def hit(part_number: str) -> DocumentHit:
    return DocumentHit("t", DocType.DATASHEET, "u", "m", part_number, "digikey")


def test_normalize():
    assert normalize("stm32 f407") == "STM32F407"
    assert normalize("STM32-E407") == "STM32E407"
    assert normalize("mcxn236") == "MCXN236"


def test_keeps_the_chip():
    assert is_relevant(hit("STM32F407VET6TR"), "stm32 f407")
    assert is_relevant(hit("MCXN236VDFT"), "MCXN236")


def test_drops_related_products():
    assert not is_relevant(hit("STM32-E407"), "STM32F407")
    assert not is_relevant(hit("MIKROE-5406"), "STM32F407")
    assert not is_relevant(hit("STM3240GPRIMER"), "STM32F407")

def test_third_party_board_is_not_the_chip():
    assert not is_relevant(hit("SPARKFUN-ESP32-THING"), "esp32")

    