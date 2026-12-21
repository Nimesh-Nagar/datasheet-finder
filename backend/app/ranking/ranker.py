"""Scores relevant hits so the best document comes first.

Each document gets points for signals we can check:
  - how cleanly its part number matches the query  (ATMEGA328P-AU beats ATMEGA328PB-AU)
  - whether the link is on the manufacturer's own website (nxp.com beats mm.digikey.com)
  - whether it comes from the manufacturer we expect (from the alias table)
  - its document type, and whether it is a real PDF
It is also tagged "chip" (the part's own documents) or "related" (boards, kits, probes, other makers).
"""

import re
from dataclasses import dataclass
from urllib.parse import urlparse

from app.models import DocType, DocumentHit
from app.normalize.query import NormalizedQuery
from app.normalize.text import normalize
from app.ranking.doctype import filename_subject, is_not_a_document, is_pdf

CHIP = "chip"
RELATED = "related"


@dataclass(frozen=True)
class RankedHit:
    """One document after ranking."""

    hit: DocumentHit                # the best-matching part that uses this document
    score: int
    group: str                      # CHIP or RELATED
    official: bool                  # link is on the manufacturer's own website
    pdf: bool                       # link is a PDF file, not a web page or image
    variants: tuple[str, ...] = ()  # every part number that shares this document


class Ranker:
    """Turns relevant hits into a sorted list of RankedHit."""

    # Points per signal. Change them here and watch check_popular to see the effect.
    EXACT_MATCH = 30          # the part number IS the query: BME280
    CLEAN_MATCH = 15          # the match ends at a separator: ATMEGA328P-AU
    OFFICIAL_SITE = 20
    EXPECTED_MAKER = 15
    NAMED_AFTER_QUERY = 20    # the file is named after exactly what was searched: esp32_datasheet_en.pdf for "esp32"
    PDF = 5
    NOT_A_DOCUMENT = -15      # images, Google Docs, shop pages (an unknown link that may be a PDF gets 0)
    TYPE_POINTS = {
        DocType.DATASHEET: 10,
        DocType.REFERENCE_MANUAL: 9,
        DocType.ERRATA: 7,
        DocType.USER_GUIDE: 5,
        DocType.APP_NOTE: 4,
        DocType.OTHER: 0,
    }

    # Hosts that serve copies, never the original.
    DISTRIBUTOR_HOSTS = ("digikey.", "mouser.", "farnell.", "newark.", "arrow.", "lcsc.", "octopart.")

    # Manufacturers whose website is not simply their first word (keyed by normalized first word).
    KNOWN_DOMAINS = {
        "STMICROELECTRONICS": ("st.com",),
        "TEXAS": ("ti.com",),
        "SILICON": ("silabs.com",),
        "TDK": ("invensense.com", "tdk.com"),
        "MAXIM": ("analog.com",),
    }

    # Words in a part number that mean "board or kit".
    # Short ones only as a separate word (CP2102N-EK); long ones anywhere (ESP32-S3-DEVKITC, TPS54331EVM-232).
    KIT_PATTERN = re.compile(r"(^|[-_/ ])(EK|DK|EV)([-_/ ]|$)|EVK|EVB|EVM|EVAL|KIT|MINIEK|BRD|BOARD")

    def rank(self, documents: list[list[DocumentHit]], query: NormalizedQuery) -> list[RankedHit]:
        """`documents`: one list per distinct URL, holding every hit that points at that URL."""
        chip_makers = self._chip_makers(documents, query)
        query_is_kit = bool(self.KIT_PATTERN.search(query.raw.upper()))

        ranked = [self._rank_one(hits, query, chip_makers, query_is_kit) for hits in documents]
        # Chip documents first, then by score (highest first).
        # Ties: a document covering more variants is usually the mainstream one; then alphabetical, for a stable order.
        ranked.sort(key=lambda r: (r.group != CHIP, -r.score, -len(r.variants), r.hit.part_number))
        return ranked

    # ---- one document -------------------------------------------------------

    def _rank_one(self, hits, query, chip_makers, query_is_kit) -> RankedHit:
        best = max(hits, key=lambda h: self._match_points(h.part_number, query))  # e.g. 328P-AU over 328P-PU tie: first wins
        official = self._is_official(best.url, best.manufacturer)
        pdf = is_pdf(best.url)

        score = self._match_points(best.part_number, query)
        score += self.OFFICIAL_SITE if official else 0
        score += self.EXPECTED_MAKER if query.manufacturer and self._same_maker(best.manufacturer, query.manufacturer) else 0
        score += self.TYPE_POINTS.get(best.document_type, 0)
        score += self.NAMED_AFTER_QUERY if filename_subject(best.url) in query.prefixes else 0
        if pdf:
            score += self.PDF
        elif is_not_a_document(best.url):
            score += self.NOT_A_DOCUMENT

        is_kit = bool(self.KIT_PATTERN.search(best.part_number.upper())) and not query_is_kit
        other_maker = bool(chip_makers) and self._maker_key(best.manufacturer) not in chip_makers
        group = RELATED if is_kit or other_maker else CHIP

        variants = tuple(dict.fromkeys([best.part_number, *(h.part_number for h in hits)]))
        return RankedHit(hit=best, score=score, group=group, official=official, pdf=pdf, variants=variants)

    def _match_points(self, part_number: str, query: NormalizedQuery) -> int:
        """Points for how cleanly the part number matches one of the query's prefixes."""
        part = normalize(part_number)
        best = 0
        for prefix in query.prefixes:
            if part == prefix:
                return self.EXACT_MATCH
            if part.startswith(prefix) and not self._char_after(part_number, prefix).isalnum():
                best = max(best, self.CLEAN_MATCH)
        return best

    @staticmethod
    def _char_after(raw_part: str, prefix: str) -> str:
        """The raw character right after the matched prefix: '-' for ATMEGA328P-AU, 'B' for ATMEGA328PB-AU."""
        count = 0
        for i, ch in enumerate(raw_part):
            if ch.isalnum():
                count += 1
            if count == len(prefix):
                return raw_part[i + 1] if i + 1 < len(raw_part) else ""
        return ""

    # ---- manufacturers and websites -------------------------------------------

    @staticmethod
    def _maker_key(manufacturer: str) -> str:
        """'NXP USA Inc.' -> 'NXP', 'Microchip Technology' -> 'MICROCHIP': first word, normalized."""
        words = manufacturer.split()
        return normalize(words[0]) if words else ""

    def _same_maker(self, a: str, b: str) -> bool:
        return bool(a and b) and self._maker_key(a) == self._maker_key(b)

    def _is_official(self, url: str, manufacturer: str) -> bool:
        host = urlparse(url).netloc.lower().removeprefix("www.")
        if not host or any(d in host for d in self.DISTRIBUTOR_HOSTS):
            return False
        key = self._maker_key(manufacturer)
        if any(host == d or host.endswith("." + d) for d in self.KNOWN_DOMAINS.get(key, ())):
            return True
        return len(key) >= 3 and key in normalize(host)  # e.g. NXP in nxp.com, RASPBERRY in datasheets.raspberrypi.com

    def _chip_makers(self, documents, query: NormalizedQuery) -> set[str]:
        """Who makes the chip itself.

        - The alias table says so (e.g. RP2040 -> Raspberry Pi): trust it, nobody else.
        - Otherwise guess: anyone with a non-kit document on their own website.
        Empty set = unknown, and then nobody is pushed to "related" for being another maker.
        """
        if query.manufacturer:
            return {self._maker_key(query.manufacturer)}
        makers: set[str] = set()
        for hits in documents:
            for h in hits:
                if self._is_official(h.url, h.manufacturer) and not self.KIT_PATTERN.search(h.part_number.upper()):
                    makers.add(self._maker_key(h.manufacturer))
        return makers
