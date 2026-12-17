
from pathlib import Path
import csv
import fitz
from docx import Document
from openpyxl import Workbook

OUTPUT_DIR = Path("datasets/test_documents")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# 1. Create PDF
pdf = fitz.open()
page = pdf.new_page()
page.insert_text(
    (50, 50),
    "Enterprise RAG Platform Test Document\n"
    "This is a sample PDF document.\n"
    "Document ingestion extracts text from PDF files.\n"
    "This document contains dummy information only."
)
pdf.save(OUTPUT_DIR / "sample.pdf")
pdf.close()

# 2. Create DOCX
doc = Document()
doc.add_heading("Enterprise RAG Test Document", level=1)
doc.add_paragraph("This is a sample DOCX document.")
doc.add_paragraph("Document ingestion extracts text from Word files.")
doc.save(OUTPUT_DIR / "sample.docx")

# 3. Create XLSX
workbook = Workbook()
sheet = workbook.active
sheet.title = "Employees"
sheet.append(["Employee ID", "Name", "Department"])
sheet.append([101, "John", "IT"])
sheet.append([102, "Alice", "HR"])
workbook.save(OUTPUT_DIR / "sample.xlsx")

# 4. Create CSV
with open(OUTPUT_DIR / "sample.csv", "w", newline="", encoding="utf-8") as file:
    writer = csv.writer(file)
    writer.writerow(["Employee ID", "Name", "Department"])
    writer.writerow([101, "John", "IT"])
    writer.writerow([102, "Alice", "HR"])

print("Test documents created successfully:")
for file in OUTPUT_DIR.iterdir():
    print(file.name)
