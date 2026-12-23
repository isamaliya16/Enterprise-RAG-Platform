
import csv
import io
from pathlib import Path

import fitz
from docx import Document
from openpyxl import load_workbook


SUPPORTED_FORMATS = {
    ".pdf", ".docx", ".txt", ".xlsx", ".csv"
}


def extract_document(filename: str, content: bytes) -> dict:
    """
    Extract text from supported document formats.
    Returns extracted text and document metadata.
    """

    extension = Path(filename).suffix.lower()

    if extension not in SUPPORTED_FORMATS:
        raise ValueError(
            f"Unsupported document format: {extension}"
        )

    extracted_text = []
    has_extracted_text = False
    metadata = {
        "filename": filename,
        "file_type": extension.replace(".", "")
    }

    # PDF extraction
    if extension == ".pdf":
        try:
            with fitz.open(stream=content, filetype="pdf") as pdf:
                metadata["total_pages"] = len(pdf)

                for page_number, page in enumerate(pdf, start=1):
                    text = page.get_text("text")
                    has_extracted_text = has_extracted_text or bool(text.strip())

                    extracted_text.append(
                        f"[Page {page_number}]\n{text}"
                    )
        except fitz.FileDataError as exc:
            raise ValueError("The PDF could not be read. Please upload a valid PDF.") from exc

    # DOCX extraction
    elif extension == ".docx":
        document = Document(io.BytesIO(content))

        paragraphs = [
            paragraph.text
            for paragraph in document.paragraphs
            if paragraph.text.strip()
        ]

        tables = []

        for table in document.tables:
            for row in table.rows:
                tables.append(
                    " | ".join(cell.text for cell in row.cells)
                )

        extracted_text.extend(paragraphs)
        extracted_text.extend(tables)

    # TXT extraction
    elif extension == ".txt":
        text = content.decode("utf-8-sig")
        extracted_text.append(text)

    # XLSX extraction
    elif extension == ".xlsx":
        workbook = load_workbook(
            io.BytesIO(content),
            read_only=True,
            data_only=True
        )

        metadata["sheets"] = workbook.sheetnames

        for sheet in workbook.worksheets:
            extracted_text.append(
                f"[Sheet: {sheet.title}]"
            )

            for row in sheet.iter_rows(values_only=True):
                values = [
                    str(value)
                    for value in row
                    if value is not None
                ]
                has_extracted_text = has_extracted_text or any(
                    value.strip() for value in values
                )

                if values:
                    extracted_text.append(" | ".join(values))

        workbook.close()

    # CSV extraction
    elif extension == ".csv":
        text = content.decode("utf-8-sig")

        reader = csv.reader(io.StringIO(text))

        for row in reader:
            extracted_text.append(" | ".join(row))

    final_text = "\n".join(extracted_text).strip()

    if not final_text or (
        extension in {".pdf", ".xlsx"} and not has_extracted_text
    ):
        raise ValueError(
            "No readable text found in the document."
        )

    metadata["character_count"] = len(final_text)

    return {
        "metadata": metadata,
        "text": final_text
    }
