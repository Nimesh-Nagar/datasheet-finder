"""DigiKey Product Information API v4 adapter."""

import time

import httpx

from app.config import Settings
from app.models import BOARD, COMPONENT, DocType, DocumentHit, Parameter, PartInfo, PriceBreak
from app.ranking.doctype import classify_document
from app.sources.base import SourceAdapter, SourceError, SourceResult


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

    async def search(self, query: str) -> SourceResult:
        """Search DigiKey: documents for products that have one, part details for every product."""
        token = await self._get_access_token()

        headers = {
            "Authorization": f"Bearer {token}",
            "X-DIGIKEY-Client-Id": self._settings.digikey_client_id,
            "X-DIGIKEY-Locale-Site": self._settings.digikey_locale_site,
            "X-DIGIKEY-Locale-Language": self._settings.digikey_locale_language,
            "X-DIGIKEY-Locale-Currency": self._settings.digikey_locale_currency,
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

        products = data.get("Products", [])
        currency = (data.get("SearchLocaleUsed") or {}).get("Currency", "")  # e.g. "INR" for digikey.in

        # Every product becomes a PartInfo (boards too, even without a datasheet).
        # Products with a datasheet also become a DocumentHit; several may share one URL,
        # and SearchService groups those as variants of one document.
        hits = (self._to_hit(product) for product in products)
        return SourceResult(
            documents=[hit for hit in hits if hit is not None],
            parts=[self._to_part(product, currency) for product in products],
        )

    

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

        doc_type = classify_document(url, default=DocType.DATASHEET)  # DigiKey calls everything a datasheet
        return DocumentHit(
            title=f"{part_number} {doc_type.value.replace('_', ' ')}",
            document_type=doc_type,
            url=url,
            manufacturer=manufacturer,
            part_number=part_number,
            source="digikey",
        )

    # ---- product details ------------------------------------------------------------

    # Parameters that are noise for our users.
    SKIP_PARAMETERS = {"DigiKey Programmable"}
    BOARD_CATEGORY_WORDS = ("development boards", "kits", "programmers")

    @classmethod
    def _to_part(cls, product: dict, currency: str = "") -> PartInfo:
        """Turn one DigiKey product into a PartInfo. Every field is optional in DigiKey's data."""
        description = product.get("Description") or {}
        short = (description.get("ProductDescription") or "").strip()
        detailed = (description.get("DetailedDescription") or "").strip()
        if len(short) < 4:          # some products just say "IC"
            short = detailed

        parameters = tuple(
            Parameter(name=p.get("ParameterText", ""), value=p.get("ValueText", ""))
            for p in product.get("Parameters") or []
            if p.get("ValueText") not in (None, "", "-") and p.get("ParameterText") not in cls.SKIP_PARAMETERS
        )
        utilized_ic = next((p.value for p in parameters if p.name == "Utilized IC / Part"), "")

        category_path = cls._category_path(product.get("Category") or {})
        is_board = bool(category_path) and any(w in category_path[0].lower() for w in cls.BOARD_CATEGORY_WORDS)

        variation = (product.get("ProductVariations") or [{}])[0]
        price_breaks = tuple(
            PriceBreak(quantity=int(b["BreakQuantity"]), unit_price=float(b["UnitPrice"]))
            for b in variation.get("StandardPricing") or []
            if "BreakQuantity" in b and "UnitPrice" in b
        )
        unit_price = product.get("UnitPrice")

        stock = product.get("QuantityAvailable")
        if stock is None and product.get("ProductVariations"):
            stock = sum(v.get("QuantityAvailableforPackageType") or 0 for v in product["ProductVariations"])

        classifications = product.get("Classifications") or {}
        url = (product.get("DatasheetUrl") or "").strip()

        return PartInfo(
            part_number=product.get("ManufacturerProductNumber", ""),
            manufacturer=(product.get("Manufacturer") or {}).get("Name", ""),
            source=cls.name,
            kind=BOARD if is_board else COMPONENT,
            description=short,
            detailed_description=detailed,
            category_path=category_path,
            series=(product.get("Series") or {}).get("Name", "") or "",
            base_product=(product.get("BaseProductNumber") or {}).get("Name", "") or "",
            utilized_ic=utilized_ic,
            photo_url=product.get("PhotoUrl") or "",
            product_url=product.get("ProductUrl") or "",
            video_url=product.get("PrimaryVideoUrl") or "",
            datasheet_url="https:" + url if url.startswith("//") else url,
            currency=currency,
            unit_price=float(unit_price) if unit_price not in (None, "") else None,
            price_breaks=price_breaks,
            stock=int(stock) if stock is not None else None,
            min_order=variation.get("MinimumOrderQuantity"),
            lead_weeks=cls._to_int(product.get("ManufacturerLeadWeeks")),
            status=(product.get("ProductStatus") or {}).get("Status", "") or "",
            discontinued=bool(product.get("Discontinued")),
            end_of_life=bool(product.get("EndOfLife")),
            rohs=classifications.get("RohsStatus", "") or "",
            reach=classifications.get("ReachStatus", "") or "",
            msl=" ".join((classifications.get("MoistureSensitivityLevel") or "").split()),  # "3  (168 Hours)" -> "3 (168 Hours)"
            eccn=classifications.get("ExportControlClassNumber", "") or "",
            hts=classifications.get("HtsusCode", "") or "",
            parameters=parameters,
        )

    @staticmethod
    def _category_path(category: dict) -> tuple[str, ...]:
        """Walk DigiKey's nested category tree: ('Integrated Circuits (ICs)', 'Embedded', 'Microcontrollers')."""
        path = []
        while category:
            if category.get("Name"):
                path.append(category["Name"])
            children = category.get("ChildCategories") or []
            category = children[0] if children else None
        return tuple(path)

    @staticmethod
    def _to_int(value) -> int | None:
        """'13' -> 13; '', None or junk -> None."""
        try:
            return int(str(value).strip())
        except (TypeError, ValueError):
            return None
