import pytest
from fastapi.testclient import TestClient

from app.main import app, get_search_service
from app.models import DocType, DocumentHit
from app.search import SearchService
from app.sources.base import SourceAdapter, SourceError, SourceResult


class FakeAdapter(SourceAdapter):
    name = "fake"

    async def search(self, query):
        return SourceResult(documents=[
            DocumentHit("STM32F407 datasheet", DocType.DATASHEET, "https://st.com/a.pdf",
                        "STMicroelectronics", "STM32F407VET6", "fake"),
            DocumentHit("Board brochure", DocType.DATASHEET, "https://mikroe.com/b.pdf",
                        "MikroElektronika", "MIKROE-5406", "fake"),
        ])


class BrokenAdapter(SourceAdapter):
    name = "broken"

    async def search(self, query):
        raise SourceError("connection refused")


# No "with TestClient(app)": startup (lifespan) doesn't run, so no .env or real DigiKey is needed.
client = TestClient(app)

@pytest.fixture(autouse=True)
def reset_overrides():
    yield                                  # the test runs here
    app.dependency_overrides.clear()


def use_adapters(*adapters):
    app.dependency_overrides[get_search_service] = lambda: SearchService(list(adapters))


def test_search_returns_only_relevant_hits():
    use_adapters(FakeAdapter())
    response = client.get("/api/search", params={"q": "stm32 f407"})
    assert response.status_code == 200
    body = response.json()
    assert [h["part_number"] for h in body["hits"]] == ["STM32F407VET6"]
    assert body["hits"][0]["document_type"] == "datasheet"


def test_one_broken_source_does_not_break_the_search():
    use_adapters(FakeAdapter(), BrokenAdapter())
    body = client.get("/api/search", params={"q": "STM32F407"}).json()
    assert len(body["hits"]) == 1
    assert body["errors"] == ["broken is unavailable"]


def test_query_too_short_is_rejected():
    use_adapters(FakeAdapter())
    assert client.get("/api/search", params={"q": "s"}).status_code == 422

def test_parts_are_returned_as_json():
    import json
    from pathlib import Path

    from app.sources.digi_key import DigiKeyAdapter

    fixture = json.loads((Path(__file__).parent / "fixtures" / "digikey_search_mcxn236.json").read_text(encoding="utf-8"))
    parts = [DigiKeyAdapter._to_part(p, "INR") for p in fixture["Products"]]

    class PartsAdapter(SourceAdapter):
        name = "digikey"

        async def search(self, query):
            return SourceResult(parts=parts)

    use_adapters(PartsAdapter())
    body = client.get("/api/search", params={"q": "MCXN236"}).json()
    chip = body["parts"][0]
    assert chip["part_number"] == "MCXN236VDFT"
    assert chip["currency"] == "INR" and chip["unit_price"] == 1046.93
    assert chip["price_breaks"][0] == {"quantity": 1, "unit_price": 1046.93}
    assert {"name": "Core Processor", "value": "ARM® Cortex®-M33"} in chip["parameters"]
    assert chip["category_path"][-1] == "Microcontrollers"
    assert body["parts"][-1]["kind"] == "board" and body["parts"][-1]["utilized_ic"] == "MCXN236"
