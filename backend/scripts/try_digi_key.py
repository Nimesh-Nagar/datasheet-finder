"""Manual check: run real DigiKey searches.  Usage (from backend/):  python3 -m scripts.try_digi_key"""

import asyncio

import httpx

from app.config import get_settings
from app.sources.base import SourceError
from app.sources.digi_key import DigiKeyAdapter
from app.ranking.relevance import is_relevant
from app.normalize.query import QueryNormalizer

# QUERIES = ["STM32F407", "MCXN236", "frdm mcxn236", "esp32", "nonexistentpartnumber12345", "LM317", "ATmega328P", "74HC595", "ADXL345", "MAX7219"]

# QUERIES = ["DS18B20", "CP2102N"]

#QUERIES = ["RP2040"] # Rpi 

QUERIES = ["i.MX RT1062", "MIMXRT1062","frdm mcxn236", "esp32", "RP2040"]
FILTER_RELEVANT = False # True = only relevant hits, False = everything DigiKey returned

async def main() -> None:
    async with httpx.AsyncClient(timeout=15) as client:
        adapter = DigiKeyAdapter(get_settings(), client)
        normalizer = QueryNormalizer()
        for query in QUERIES:
            try:
                hits = (await adapter.search(query)).documents
                if FILTER_RELEVANT:
                    hits = [h for h in hits if is_relevant(h, normalizer.normalize(query))]
            except SourceError as exc:
                print(f"\n{query}: ERROR {exc}")
                continue
            print(f"\n{query}: {len(hits)} hit(s)")
            for hit in hits:
                print(f"  {hit.part_number}  [{hit.manufacturer}]  -> {hit.url}")


if __name__ == "__main__":
    asyncio.run(main())

