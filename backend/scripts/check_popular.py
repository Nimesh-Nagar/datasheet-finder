"""Run popular parts through the full search pipeline (SearchService) and print a report.

Usage (from backend/):  python3 -m scripts.check_popular
Also writes the results to scripts/popular_results.csv so you can compare runs.
"""

import asyncio
import csv
from pathlib import Path
from urllib.parse import urlparse

import httpx

from app.config import get_settings
from app.ranking.ranker import CHIP
from app.search import SearchService
from app.sources.digi_key import DigiKeyAdapter

# (query as a user would type it, manufacturer, what makes it interesting)
PARTS = [
    # Microcontrollers
    ("esp32", "Espressif", "generic family name"),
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

def domain(url: str) -> str:
    return urlparse(url).netloc.removeprefix("www.")


async def main() -> None:
    rows = []
    async with httpx.AsyncClient(timeout=20) as client:
        service = SearchService([DigiKeyAdapter(get_settings(), client)])  # same path as the website
        for query, maker, note in PARTS:
            result = await service.search(query)
            chip_docs = [r for r in result.hits if r.group == CHIP]
            top = result.hits[0] if result.hits else None
            rows.append({
                "query": query,
                "expected_maker": maker,
                "raw_hits": result.raw_count,
                "chip_docs": len(chip_docs),
                "related_docs": len(result.hits) - len(chip_docs),
                "first_part": top.hit.part_number if top else "",
                "first_type": top.hit.document_type.value if top else "",
                "first_site": domain(top.hit.url) if top else "",
                "first_official": bool(top and top.official),
                "first_score": top.score if top else "",
                "first_variants": len(top.variants) if top else 0,
                "makers_found": "; ".join(sorted({r.hit.manufacturer for r in chip_docs})),
                "note": note,
                "error": "; ".join(result.errors),
            })
            await asyncio.sleep(DELAY_SECONDS)

    print(f"\n{'QUERY':<14}{'RAW':>4}{'CHIP':>5}{'REL':>4}  {'FIRST PART':<20}{'TYPE':<11}{'SITE':<22}{'OFF':<4}{'VAR':>4}")
    print("-" * 92)
    for r in rows:
        flag = "  <-- ERROR" if r["error"] else ("  <-- nothing" if not r["first_part"] else "")
        print(f"{r['query'][:13]:<14}{r['raw_hits']:>4}{r['chip_docs']:>5}{r['related_docs']:>4}  "
              f"{r['first_part'][:19]:<20}{r['first_type'][:10]:<11}{r['first_site'][:21]:<22}"
              f"{'yes' if r['first_official'] else '-':<4}{r['first_variants']:>4}{flag}")

    total = len(rows)
    found = sum(1 for r in rows if r["chip_docs"])
    official_first = sum(1 for r in rows if r["first_official"])
    print(f"\n{found}/{total} queries found the chip's own documents.")
    print(f"{official_first}/{total} queries show a manufacturer-site document first.")

    with CSV_PATH.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    print(f"Saved to {CSV_PATH}")


if __name__ == "__main__":
    asyncio.run(main())