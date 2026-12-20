import pytest
from fastapi.testclient import TestClient

from app.main import app, get_search_service
from app.models import DocType, DocumentHit
from app.search import SearchService
from app.sources.base import SourceAdapter, SourceError


class FakeAdapter(SourceAdapter):
    name = "fake"

    async def search(self, query):
        return [
            DocumentHit("STM32F407 datasheet", DocType.DATASHEET, "https://st.com/a.pdf",
                        "STMicroelectronics", "STM32F407VET6", "fake"),
            DocumentHit("Board brochure", DocType.DATASHEET, "https://mikroe.com/b.pdf",
                        "MikroElektronika", "MIKROE-5406", "fake"),
        ]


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