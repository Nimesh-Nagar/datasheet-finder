"""Run popular parts through DigiKey + the relevance filter and print a report.

Usage (from backend/):  python3 -m scripts.check_popular
Also writes the results to scripts/popular_results.csv so you can compare runs.
"""

import asyncio
import csv
from pathlib import Path
from urllib.parse import urlparse

import httpx

from app.config import get_settings
from app.ranking.relevance import is_relevant
from app.sources.base import SourceError
from app.sources.digi_key import DigiKeyAdapter
from app.normalize.query import QueryNormalizer

# (query as a user would type it, manufacturer, what makes it interesting)
PARTS = [
    # Microcontrollers
    ("STM32F103C8", "STMicroelectronics", "Blue Pill MCU"),
    ("ATmega328P", "Microchip", "Arduino Uno MCU"),
    ("samd21", "Microchip", "user skips the AT prefix"),
    ("RP2040", "Raspberry Pi", "Pico MCU"),
    ("nRF52840", "Nordic", "BLE MCU"),
    ("ESP32-S3", "Espressif", "chip vs module naming"),
    ("LPC1768", "NXP", "classic NXP MCU"),
    ("i.MX RT1062", "NXP", "marketing name vs MIMXRT1062"),
    ("MSP430G2553", "Texas Instruments", "TI MCU"),
    ("RA4M1", "Renesas", "family name vs R7FA4M1 part number"),
    # Sensors and interface chips
    ("BME280", "Bosch", "environment sensor"),
    ("ADXL345", "Analog Devices", "accelerometer"),
    ("MPU-6050", "TDK InvenSense", "popular but end-of-life"),
    ("DS18B20", "Analog Devices / Maxim", "part number has a + suffix"),
    ("MCP2515", "Microchip", "CAN controller"),
    ("CP2102N", "Silicon Labs", "USB-UART bridge"),
    ("PCA9685", "NXP", "PWM driver"),
    # Analog and power, made by many manufacturers
    ("LM358", "many", "same part from several makers"),
    ("LM317", "many", "same part from several makers"),
    ("TPS54331", "Texas Instruments", "buck converter"),
    ("1N4148", "many", "diode, very generic name"),
    # Boards
    ("NUCLEO-F446RE", "STMicroelectronics", "dev board"),
    ("arduino uno", "Arduino", "board by name, not part number"),
]

CSV_PATH = Path(__file__).parent / "popular_results.csv"
DELAY_SECONDS = 0.5  # be polite to the API: don't fire 23 requests at once

normalizer = QueryNormalizer()

def domain(url: str) -> str:
    return urlparse(url).netloc.removeprefix("www.")


async def main() -> None:
    rows = []
    async with httpx.AsyncClient(timeout=20) as client:
        adapter = DigiKeyAdapter(get_settings(), client)
        for query, maker, note in PARTS:
            normalized = normalizer.normalize(query)
            raw, error = [], ""
            for term in normalized.search_terms:  # usually 1 term; 2 when an alias applies
                try:
                    raw += await adapter.search(term)
                except SourceError as exc:
                    error = str(exc)
            raw = list({h.url: h for h in raw}.values())  # same PDF found by two terms counts once
            kept = [h for h in raw if is_relevant(h, normalized)]
            rows.append({
                "query": query,
                "expected_maker": maker,
                "raw_hits": len(raw),
                "relevant_hits": len(kept),
                "makers_found": "; ".join(sorted({h.manufacturer for h in kept})),
                "first_part": kept[0].part_number if kept else "",
                "first_url_site": domain(kept[0].url) if kept else "",
                "note": note,
                "error": error,
            })
            await asyncio.sleep(DELAY_SECONDS)

    print(f"\n{'QUERY':<16}{'RAW':>4}{'KEPT':>5}  {'FIRST PART':<22}{'SITE':<22}MAKERS")
    print("-" * 100)
    for r in rows:
        flag = "  <-- ERROR" if r["error"] else ("  <-- none kept" if not r["relevant_hits"] else "")
        print(f"{r['query']:<16}{r['raw_hits']:>4}{r['relevant_hits']:>5}  "
              f"{r['first_part'][:21]:<22}{r['first_url_site'][:21]:<22}{r['makers_found'][:40]}{flag}")

    found = sum(1 for r in rows if r["relevant_hits"])
    print(f"\n{found}/{len(rows)} queries returned at least one relevant datasheet.")

    with CSV_PATH.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    print(f"Saved to {CSV_PATH}")


if __name__ == "__main__":
    asyncio.run(main())