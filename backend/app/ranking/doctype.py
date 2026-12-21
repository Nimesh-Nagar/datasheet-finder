"""Guess a document's type and format from its URL.

DigiKey calls every link a "datasheet", but the URL often tells the truth:
    .../quick-start-guides/QSG123-CP2102N-EK-QuickStartGuide.pdf  -> user guide
    .../errata_sheet/es0182.pdf                                     -> errata
"""

import re
from urllib.parse import unquote, urlparse

from app.models import DocType

# Checked in order: the first pattern found in the URL path wins.
_RULES: tuple[tuple[DocType, re.Pattern], ...] = (
    (DocType.ERRATA, re.compile(r"errat(a|um)|\bes\d{4}")),
    (DocType.REFERENCE_MANUAL, re.compile(r"reference[-_ ]?manual|technical[-_ ]reference|\brm\d{4}")),
    (DocType.USER_GUIDE, re.compile(r"users?[-_ ]?guide|user[-_ ]?manual|quick[-_ ]?start|getting[-_ ]started|\bug\d{3}")),
    (DocType.APP_NOTE, re.compile(r"app(lication)?[-_ ]?notes?|\ban\d{3,5}")),
    (DocType.OTHER, re.compile(r"brochure|catalog|product[-_ ]?brief|data[-_ ]?brief|flyer|handling|selection[-_ ]guide")),
)


def _path(url: str) -> str:
    """The URL's path, decoded and lowercased: '%20' becomes a space."""
    return unquote(urlparse(url).path).lower()


def classify_document(url: str, default: DocType = DocType.DATASHEET) -> DocType:
    """Return the document type the URL suggests, or `default` if nothing matches."""
    path = _path(url)
    for doc_type, pattern in _RULES:
        if pattern.search(path):
            return doc_type
    return default


def is_pdf(url: str) -> bool:
    """True if the link points at a PDF file (query strings like ?_gl=... are ignored)."""
    return _path(url).endswith(".pdf")


_IMAGE_ENDINGS = (".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg")
_NOT_DOCUMENT_HOSTS = ("docs.google.com", "drive.google.com")
_SHOP_PATHS = ("/products/", "/product/", "/shop/", "/cart")


def is_not_a_document(url: str) -> bool:
    """True for links that are clearly not a document: images, Google Docs, shop pages.

    Many real datasheet links don't end in .pdf (e.g. ti.com/lit/gpn/msp430g2553 redirects to one),
    so "not .pdf" alone is no reason to rank a link down.
    """
    parsed = urlparse(url)
    host = parsed.netloc.lower()
    path = _path(url)
    return (
        path.endswith(_IMAGE_ENDINGS)
        or any(h in host for h in _NOT_DOCUMENT_HOSTS)
        or host.startswith("shop.")
        or any(p in path for p in _SHOP_PATHS)
    )


# Words that are not part of a document's subject: "esp32_datasheet_en.pdf" is about "esp32".
_FILENAME_NOISE = {"datasheet", "data", "sheet", "ds", "en", "rev", "web", "preliminary", "pdf", "product", "spec", "specification"}


def filename_subject(url: str) -> str:
    """The normalized subject of the file name: 'esp32_datasheet_en.pdf' -> 'ESP32', 'esp32-c3_datasheet_en.pdf' -> 'ESP32C3'."""
    name = _path(url).rsplit("/", 1)[-1]
    stem = name.rsplit(".", 1)[0] if "." in name else name
    words = [w for w in re.split(r"[^a-z0-9]+", stem) if w and w not in _FILENAME_NOISE]
    return "".join(words).upper()
