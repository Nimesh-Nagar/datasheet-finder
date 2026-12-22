"""DigiKey product details, parsed from a real API response (tests/fixtures/digikey_search_mcxn236.json)."""

import asyncio
import json
from pathlib import Path

import httpx

from app.config import Settings
from app.models import BOARD, COMPONENT
from app.normalize.query import QueryNormalizer
from app.search import SearchService
from app.sources.digi_key import DigiKeyAdapter

FIXTURE = json.loads((Path(__file__).parent / "fixtures" / "digikey_search_mcxn236.json").read_text(encoding="utf-8"))
PRODUCTS = FIXTURE["Products"]
CHIP, BOARD_PRODUCT, CHIP_NO_STOCK_FIELD = PRODUCTS


def part(product):
    return DigiKeyAdapter._to_part(product, "INR")


def test_chip_basics():
    p = part(CHIP)
    assert (p.part_number, p.manufacturer, p.kind) == ("MCXN236VDFT", "NXP USA Inc.", COMPONENT)
    assert p.description == "IC MCU 32BIT 1MB FLASH 184VFBGA"
    assert p.category_path == ("Integrated Circuits (ICs)", "Embedded", "Microcontrollers")
    assert (p.series, p.base_product) == ("MCX N", "MCXN236")
    assert p.datasheet_url == "https://www.nxp.com/docs/en/data-sheet/MCXN23x.pdf"


def test_chip_price_stock_and_lifecycle():
    p = part(CHIP)
    assert (p.currency, p.unit_price) == ("INR", 1046.93)
    assert len(p.price_breaks) == 6 and p.price_breaks[0].quantity == 1 and p.price_breaks[-1].quantity == 520
    assert (p.stock, p.min_order, p.lead_weeks) == (1290, 1, 13)
    assert (p.status, p.discontinued, p.end_of_life) == ("Active", False, False)


def test_chip_compliance():
    p = part(CHIP)
    assert (p.rohs, p.reach) == ("ROHS3 Compliant", "REACH Unaffected")
    assert p.msl == "3 (168 Hours)"          # DigiKey's double space cleaned up
    assert (p.eccn, p.hts) == ("5A992C", "8542.31.0025")


def test_spec_table_drops_empty_and_noise_values():
    names = [param.name for param in part(CHIP).parameters]
    assert "Core Processor" in names and "RAM Size" in names
    assert "EEPROM Size" not in names        # value was "-"
    assert "DigiKey Programmable" not in names


def test_board_without_datasheet_is_still_a_part():
    p = part(BOARD_PRODUCT)
    assert p.kind == BOARD
    assert p.datasheet_url == ""
    assert p.utilized_ic == "MCXN236"        # the chip on the board
    assert p.category_path[-1] == "Embedded MCU, DSP Evaluation Boards"


def test_missing_fields_fall_back_safely():
    p = part(CHIP_NO_STOCK_FIELD)
    assert p.description.startswith("ARM® Cortex®-M33F")   # "IC" alone was too short
    assert p.stock == 0                      # no QuantityAvailable: summed from the variations
    assert p.base_product == ""              # BaseProductNumber was {}
    assert p.eccn == ""


def test_full_search_returns_documents_and_parts_with_board():
    def handler(request):
        if request.url.path.endswith("/token"):
            return httpx.Response(200, json={"access_token": "t", "expires_in": 600})
        return httpx.Response(200, json=FIXTURE)

    async def run():
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            adapter = DigiKeyAdapter(Settings(digikey_client_id="id", digikey_client_secret="s", _env_file=None), client)
            raw = await adapter.search("MCXN236")
            result = await SearchService([adapter], QueryNormalizer(aliases={})).search("MCXN236")
            return raw, result

    raw, result = asyncio.run(run())
    assert len(raw.documents) == 2 and len(raw.parts) == 3      # the board has no datasheet, but is a part
    assert len(result.hits) == 1                                # both chips share MCXN23x.pdf
    assert set(result.hits[0].variants) == {"MCXN236VDFT", "MCXN236VKLT"}
    assert [p.part_number for p in result.parts] == ["MCXN236VDFT", "MCXN236VKLT", "FRDM-MCXN236"]  # in stock first, board last
