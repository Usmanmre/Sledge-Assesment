from pathlib import Path

import pytest
from pypdf import PdfWriter

from extractor.ingest import extract_document, extract_directory


def test_extract_text_file(tmp_path: Path) -> None:
    source = tmp_path / "change.txt"
    source.write_text("Change order 001", encoding="utf-8")

    document = extract_document(source)

    assert document.source == str(source.resolve())
    assert document.text == "Change order 001"
    assert document.page_count is None


def test_extract_pdf(tmp_path: Path) -> None:
    source = tmp_path / "change.pdf"
    writer = PdfWriter()
    writer.add_blank_page(width=612, height=792)
    with source.open("wb") as file:
        writer.write(file)

    document = extract_document(source)

    assert document.page_count == 1
    assert "PAGE 1" in document.text


def test_extract_directory(tmp_path: Path) -> None:
    (tmp_path / "a.txt").write_text("A", encoding="utf-8")
    (tmp_path / "b.md").write_text("B", encoding="utf-8")
    (tmp_path / "ignored.bin").write_bytes(b"ignored")

    documents = extract_directory(tmp_path)

    assert [Path(document.source).name for document in documents] == ["a.txt", "b.md"]


def test_missing_file(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        extract_document(tmp_path / "missing.pdf")


def test_unsupported_file(tmp_path: Path) -> None:
    source = tmp_path / "change.docx"
    source.write_text("test", encoding="utf-8")

    with pytest.raises(ValueError, match="Unsupported input format"):
        extract_document(source)
