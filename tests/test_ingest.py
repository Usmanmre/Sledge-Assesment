
from pathlib import Path

import pytest
from pypdf import PdfWriter

from extractor.ingest import extract_document, extract_directory


def test_extract_text_file(tmp_path: Path, save_test_result) -> None:
    source = tmp_path / "change.txt"
    source.write_text("Change order 001", encoding="utf-8")

    document = extract_document(source)

    result = {
        "test": "test_extract_text_file",
        "source": document.source,
        "text": document.text,
        "page_count": document.page_count,
        "empty_pages": list(document.empty_pages),
        "passed": (
            document.source == str(source.resolve())
            and document.text == "Change order 001"
            and document.page_count is None
        ),
    }

    save_test_result("test_extract_text_file", result)

    assert document.source == str(source.resolve())
    assert document.text == "Change order 001"
    assert document.page_count is None


def test_extract_pdf(tmp_path: Path, save_test_result) -> None:
    source = tmp_path / "change.pdf"
    writer = PdfWriter()
    writer.add_blank_page(width=612, height=792)

    with source.open("wb") as file:
        writer.write(file)

    document = extract_document(source)

    result = {
        "test": "test_extract_pdf",
        "source": document.source,
        "text": document.text,
        "page_count": document.page_count,
        "empty_pages": list(document.empty_pages),
        "passed": (
            document.page_count == 1
            and document.text == ""
            and document.empty_pages == (1,)
        ),
    }

    save_test_result("test_extract_pdf", result)

    assert document.page_count == 1
    assert document.text == ""
    assert document.empty_pages == (1,)


def test_extract_directory(tmp_path: Path, save_test_result) -> None:
    (tmp_path / "a.txt").write_text("A", encoding="utf-8")
    (tmp_path / "b.md").write_text("B", encoding="utf-8")
    (tmp_path / "ignored.bin").write_bytes(b"ignored")

    documents = extract_directory(tmp_path)

    filenames = [Path(document.source).name for document in documents]

    result = {
        "test": "test_extract_directory",
        "files": filenames,
        "texts": [document.text for document in documents],
        "passed": filenames == ["a.txt", "b.md"],
    }

    save_test_result("test_extract_directory", result)

    assert filenames == ["a.txt", "b.md"]


def test_missing_file(tmp_path: Path, save_test_result) -> None:
    try:
        with pytest.raises(FileNotFoundError):
            extract_document(tmp_path / "missing.pdf")

        save_test_result("test_missing_file", {
            "test": "test_missing_file",
            "expected_exception": "FileNotFoundError",
            "passed": True,
        })
    except Exception:
        save_test_result("test_missing_file", {
            "test": "test_missing_file",
            "passed": False,
        })
        raise


def test_unsupported_file(tmp_path: Path, save_test_result) -> None:
    source = tmp_path / "change.docx"
    source.write_text("test", encoding="utf-8")

    try:
        with pytest.raises(ValueError, match="Unsupported input format"):
            extract_document(source)

        save_test_result("test_unsupported_file", {
            "test": "test_unsupported_file",
            "expected_exception": "ValueError",
            "passed": True,
        })
    except Exception:
        save_test_result("test_unsupported_file", {
            "test": "test_unsupported_file",
            "passed": False,
        })
        raise
