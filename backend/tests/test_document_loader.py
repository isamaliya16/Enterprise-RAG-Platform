from io import BytesIO

import pymupdf
import pytest
from openpyxl import Workbook

from app.services.document_loader import extract_document


def make_pdf(text=""):
    with pymupdf.open() as document:
        page = document.new_page()
        if text:
            page.insert_text((72, 72), text)
        return document.tobytes()


def make_spreadsheet(value=None):
    workbook = Workbook()
    if value is not None:
        workbook.active["A1"] = value
    buffer = BytesIO()
    workbook.save(buffer)
    workbook.close()
    return buffer.getvalue()


@pytest.mark.parametrize(
    ("filename", "content"),
    [
        ("blank.pdf", make_pdf()),
        ("blank.xlsx", make_spreadsheet()),
        ("whitespace.xlsx", make_spreadsheet("   ")),
    ],
)
def test_blank_documents_are_rejected(filename, content):
    with pytest.raises(ValueError, match="No readable text"):
        extract_document(filename, content)


def test_malformed_pdf_is_rejected():
    with pytest.raises(ValueError, match="PDF could not be read"):
        extract_document("broken.pdf", b"not a PDF")


@pytest.mark.parametrize(
    ("filename", "content", "label"),
    [
        ("policy.pdf", make_pdf("Annual leave policy"), "[Page 1]"),
        ("policy.xlsx", make_spreadsheet("Annual leave policy"), "[Sheet: Sheet]"),
    ],
)
def test_documents_with_text_load(filename, content, label):
    result = extract_document(filename, content)
    assert label in result["text"]
    assert "Annual leave policy" in result["text"]
