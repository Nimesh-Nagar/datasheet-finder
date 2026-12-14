"""Manual check: run real DigiKey searches.  Usage (from backend/):  python -m scripts.try_digikey"""

import asyncio

import httpx

from app.config import get_settings
from app.sources.base import SourceError
from app.sources.digi_key import DigiKeyAdapter

# QUERIES = ["STM32F407", "MCXN236", "frdm mcxn236", "esp32", "nonexistentpartnumber12345", "LM317", "ATmega328P", "74HC595", "ADXL345", "MAX7219"]

QUERIES = ["STM32F407", "MCXN236", "frdm mcxn236", "ATmega328P", "MAX7219"]



async def main() -> None:
    async with httpx.AsyncClient(timeout=15) as client:
        adapter = DigiKeyAdapter(get_settings(), client)
        for query in QUERIES:
            try:
                hits = await adapter.search(query)
            except SourceError as exc:
                print(f"\n{query}: ERROR {exc}")
                continue
            print(f"\n{query}: {len(hits)} hit(s)")
            for hit in hits:
                print(f"  {hit.part_number} -> {hit.url}")


if __name__ == "__main__":
    asyncio.run(main())

