
import csv
import json
import math
from pathlib import Path

import fitz
import requests
from docx import Document
from openpyxl import Workbook


PROJECT_ROOT = Path(__file__).resolve().parents[1]
TEST_DIR = PROJECT_ROOT / "datasets" / "test_uploads"
API_URL = "http://127.0.0.1:8000/api/v1/documents/upload"

TEST_DIR.mkdir(parents=True, exist_ok=True)

SAMPLE_TEXT = """
Company Work From Home Policy

Employees are allowed to work from home
for two days per week.

Employees must obtain manager approval
before requesting remote work.

Working hours are from 9 AM to 6 PM.
"""


def create_test_files():
    # TXT
    (TEST_DIR / "test_policy.txt").write_text(
        SAMPLE_TEXT, encoding="utf-8"
    )

    # PDF
    pdf = fitz.open()
    page = pdf.new_page()
    page.insert_text((50, 50), SAMPLE_TEXT)
    pdf.save(TEST_DIR / "test_policy.pdf")
    pdf.close()

    # DOCX
    doc = Document()
    for line in SAMPLE_TEXT.strip().splitlines():
        doc.add_paragraph(line)
    doc.save(TEST_DIR / "test_policy.docx")

    # XLSX
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Policy"
    sheet.append(["Topic", "Details"])
    sheet.append(["Remote Work", "Two days per week"])
    sheet.append(["Approval", "Manager approval required"])
    workbook.save(TEST_DIR / "test_policy.xlsx")

    # CSV
    with (TEST_DIR / "test_policy.csv").open(
        "w", newline="", encoding="utf-8"
    ) as file:
        writer = csv.writer(file)
        writer.writerow(["Topic", "Details"])
        writer.writerow(["Remote Work", "Two days per week"])
        writer.writerow(["Approval", "Manager approval required"])

    print("Five test documents created successfully.")


def test_uploads():
    formats = ["txt", "pdf", "docx", "xlsx", "csv"]
    results = []

    for extension in formats:
        file_path = TEST_DIR / f"test_policy.{extension}"

        print(f"\nTesting {extension.upper()} upload...")

        with file_path.open("rb") as file:
            response = requests.post(
                API_URL,
                files={
                    "file": (
                        file_path.name,
                        file,
                    )
                },
                timeout=180,
            )

        assert response.status_code == 200, (
            f"{extension.upper()} upload failed: {response.text}"
        )

        data = response.json()

        assert data["success"] is True
        assert data["total_chunks"] > 0
        assert data["embedding_dimensions"] == 384

        processed_path = Path(data["processed_file"])
        assert processed_path.exists()

        processed = json.loads(
            processed_path.read_text(encoding="utf-8")
        )

        assert len(processed["chunks"]) == data["total_chunks"]

        for chunk in processed["chunks"]:
            vector = chunk["embedding"]

            assert len(vector) == 384
            assert all(math.isfinite(x) for x in vector)

            magnitude = math.sqrt(sum(x * x for x in vector))
            assert abs(magnitude - 1.0) < 0.001

            assert (
                chunk["metadata"]["document_id"]
                == data["document_id"]
            )

        results.append({
            "format": extension.upper(),
            "status": "PASSED",
            "chunks": data["total_chunks"],
            "dimensions": data["embedding_dimensions"],
        })

        print(f"{extension.upper()} upload: PASSED")
        print("Chunks:", data["total_chunks"])
        print("Dimensions:", data["embedding_dimensions"])

    print("\n========== FINAL TEST RESULTS ==========")

    for result in results:
        print(
            f"{result['format']}: {result['status']} | "
            f"Chunks: {result['chunks']} | "
            f"Dimensions: {result['dimensions']}"
        )

    assert len(results) == 5

    print("\nALL FIVE DOCUMENT UPLOAD TESTS PASSED!")


if __name__ == "__main__":
    create_test_files()
    test_uploads()
