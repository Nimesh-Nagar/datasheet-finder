"""Save DigiKey's full raw JSON for one part, to see every field it offers.

Usage (from backend/):  python3 -m scripts.dump_product STM32F407VET6
Writes ref-docs/digikey_<part>.json and prints the field names.
"""

import asyncio
import json
import sys
from pathlib import Path

import httpx

from app.config import get_settings
from app.sources.digi_key import DigiKeyAdapter


def field_tree(value, prefix="", depth=0, max_depth=3):
    """Print the structure of a JSON value: names and types, not the data."""
    if depth > max_depth:
        return
    if isinstance(value, dict):
        for key, child in value.items():
            kind = type(child).__name__
            sample = f" = {child!r}"[:70] if not isinstance(child, (dict, list)) else ""
            print(f"{'  ' * depth}{prefix}{key} ({kind}){sample}")
            field_tree(child, "", depth + 1, max_depth)
    elif isinstance(value, list) and value:
        print(f"{'  ' * depth}[{len(value)} items, first one:]")
        field_tree(value[0], "", depth + 1, max_depth)


async def main(part: str) -> None:
    async with httpx.AsyncClient(timeout=20) as client:
        adapter = DigiKeyAdapter(get_settings(), client)
        token = await adapter._get_access_token()  # fine in a one-off diagnostic script
        response = await client.post(
            adapter.SEARCH_URL,
            json={"Keywords": part, "Limit": 1, "Offset": 0},
            headers={"Authorization": f"Bearer {token}", "X-DIGIKEY-Client-Id": get_settings().digikey_client_id},
        )
        response.raise_for_status()
        product = response.json()["Products"][0]

    out = Path(__file__).resolve().parents[1] / "ref-docs" / f"digikey_{part}.json"
    out.write_text(json.dumps(product, indent=2), encoding="utf-8")
    field_tree(product)
    print(f"\nSaved full JSON to {out}")


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1] if len(sys.argv) > 1 else "STM32F407VET6"))
