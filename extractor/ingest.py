from __future__ import annotations

import logging
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Iterable

from pypdf import PdfReader

logger = logging.getLogger(__name__)

SUPPORTED_TEXT_SUFFIXES = {".txt", ".md", ".csv"}
SUPPORTED_PDF_SUFFIXES = {".pdf"}


@dataclass(frozen=True)
class ExtractedDocument:
    source: str
    text: str
    page_count: int | None = None
    empty_pages: tuple[int, ...] = ()
    pages: tuple[str, ...] = ()

    def to_dict(self) -> dict[str, str | int | None]:
        return asdict(self)


def extract_document(source: str | Path) -> ExtractedDocument:
    """Extract text from a PDF or UTF-8 text file."""
    path = Path(source).expanduser().resolve()

    if not path.is_file():
        raise FileNotFoundError(f"Input file does not exist: {path}")

    suffix = path.suffix.lower()
    logger.info("Extracting document: %s", path.name)

    if suffix in SUPPORTED_PDF_SUFFIXES:
        return _extract_pdf(path)

    if suffix in SUPPORTED_TEXT_SUFFIXES:
        text = path.read_text(encoding="utf-8")
        logger.info("Extracted %d characters from %s", len(text), path.name)
        return ExtractedDocument(source=str(path), text=text, pages=(text,))

    raise ValueError(f"Unsupported input format: {path.suffix or '<none>'}")


def _extract_pdf(path: Path) -> ExtractedDocument:
    reader = PdfReader(str(path))
    pages: list[str] = []
    empty: list[int] = []
    page_texts: list[str] = []

    for page_number, page in enumerate(reader.pages, start=1):
        page_text = page.extract_text() or ""
        page_texts.append(page_text.strip())

        if not page_text.strip():
            logger.warning("No text found on page %d of %s", page_number, path.name)
            empty.append(page_number)
            continue

        pages.append(f"\n--- PAGE {page_number} ---\n{page_text.strip()}\n")

    text = "".join(pages).strip()

    logger.info(
        "Extracted %d pages and %d characters from %s",
        len(reader.pages),
        len(text),
        path.name,
    )

    return ExtractedDocument(
        source=str(path),
        text=text,
        page_count=len(reader.pages),
        empty_pages=tuple(empty),
        pages=tuple(page_texts),
    )


def iter_supported_files(directory: str | Path) -> Iterable[Path]:
    path = Path(directory).expanduser().resolve()

    if not path.is_dir():
        raise NotADirectoryError(f"Input directory does not exist: {path}")

    supported = SUPPORTED_PDF_SUFFIXES | SUPPORTED_TEXT_SUFFIXES

    yield from sorted(
        candidate
        for candidate in path.iterdir()
        if candidate.is_file() and candidate.suffix.lower() in supported
    )


def extract_directory(directory: str | Path) -> list[ExtractedDocument]:
    """Extract all supported files directly inside a directory."""
    files = list(iter_supported_files(directory))

    logger.info("Found %d supported files in %s", len(files), directory)

    return [extract_document(path) for path in files]