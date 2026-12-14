"""DigiKey Product Information API v4 adapter."""

import time

import httpx

from app.config import Settings
from app.models import DocType, DocumentHit
# from app.ranking.relevance import is_relevant
from app.sources.base import SourceAdapter, SourceError


class DigiKeyAdapter(SourceAdapter):
    """Finds datasheets through DigiKey's keyword search."""

    name = "digikey"
    TOKEN_URL = "https://api.digikey.com/v1/oauth2/token"
    SEARCH_URL = "https://api.digikey.com/products/v4/search/keyword"
    TOKEN_REFRESH_MARGIN = 60  # seconds: get a new token this long before the old one expires
    RESULT_LIMIT = 25  # products per search

    def __init__(self, settings: Settings, client: httpx.AsyncClient) -> None:
        self._settings = settings
        self._client = client
        self._access_token: str | None = None
        self._token_expiry = 0.0  # time.monotonic() value when the token stops working

    async def _get_access_token(self) -> str:
        """Return a valid OAuth2 token, fetching a new one only when needed."""
        if self._access_token and self._token_expiry - time.monotonic() > self.TOKEN_REFRESH_MARGIN:
            return self._access_token

        form = {
            "grant_type": "client_credentials",
            "client_id": self._settings.digikey_client_id,
            "client_secret": self._settings.digikey_client_secret.get_secret_value(),
        }
        try:
            response = await self._client.post(self.TOKEN_URL, data=form)
            response.raise_for_status()
            token_data = response.json()

            self._access_token = token_data["access_token"]
            self._token_expiry = time.monotonic() + float(token_data["expires_in"])

        except (httpx.HTTPError, ValueError, KeyError) as exc:
            raise SourceError(f"DigiKey login failed: {exc}") from exc

        return self._access_token

    async def search(self, query: str) -> list[DocumentHit]:
        """Search DigiKey and return one hit per distinct datasheet URL."""
        token = await self._get_access_token()

        headers = {
            "Authorization": f"Bearer {token}",
            "X-DIGIKEY-Client-Id": self._settings.digikey_client_id,
        }

        payload = {
            "Keywords": query, 
            "Limit": self.RESULT_LIMIT, 
            "Offset": 0
        }

        try:
            response = await self._client.post(self.SEARCH_URL, json=payload, headers=headers)
            response.raise_for_status()
            data = response.json()

        except (httpx.HTTPError, ValueError) as exc:
            raise SourceError(f"DigiKey search failed: {exc}") from exc

        hits: list[DocumentHit] = []
        seen_urls: set[str] = set()

        for product in data.get("Products", []):
            hit = self._to_hit(product)
            
            if hit and hit.url not in seen_urls:  
                # many variants share one datasheet
                seen_urls.add(hit.url)
                hits.append(hit)

        # hits = [hit for hit in await DigiKeyAdapter.search(query) if is_relevant(hit, query)]
        # hits = []

        # for hit in await DigiKeyAdapter.search(query):
        #     if is_relevant(hit, query):
        #         hits.append(hit)

        return hits

    

    @staticmethod
    def _to_hit(product: dict) -> DocumentHit | None:
        """
        Turn one DigiKey product into a DocumentHit, or None if it has no datasheet.
        1 product can have many variants, but they usually share one datasheet.

        """
        url = (product.get("DatasheetUrl") or "").strip()
        if not url:
            return None  # e.g. dev boards like FRDM-MCXN236
        if url.startswith("//"):
            url = "https:" + url  # DigiKey sometimes omits the scheme

        part_number = product.get("ManufacturerProductNumber", "")
        manufacturer = (product.get("Manufacturer") or {}).get("Name", "")

        return DocumentHit(
            title=f"{part_number} datasheet",
            document_type=DocType.DATASHEET,
            url=url,
            manufacturer=manufacturer,
            part_number=part_number,
            source="digikey",
        )

    