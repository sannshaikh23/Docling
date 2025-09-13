# from docling.document_converter import DocumentConverter
# from utils.sitemap import get_sitemap_urls

# converter = DocumentConverter()

# # --------------------------------------------------------------
# # Basic PDF extraction
# # --------------------------------------------------------------

# result = converter.convert("p2.pdf")

# document = result.document
# markdown_output = document.export_to_markdown()
# json_output = document.export_to_dict()

# print(markdown_output)

# --------------------------------------------------------------
# Basic HTML extraction
# # --------------------------------------------------------------

# result = converter.convert("https://ds4sd.github.io/docling/")

# document = result.document
# markdown_output = document.export_to_markdown()
# print(markdown_output)

# # --------------------------------------------------------------
# # Scrape multiple pages using the sitemap
# # --------------------------------------------------------------

# sitemap_urls = get_sitemap_urls("https://ds4sd.github.io/docling/")
# conv_results_iter = converter.convert_all(sitemap_urls)

# docs = []
# for result in conv_results_iter:
#     if result.document:
#         document = result.document
#         docs.append(document)











import os
import json
from dotenv import load_dotenv
from docling.document_converter import DocumentConverter

# Load environment variables
load_dotenv()
PDF_FOLDER = os.getenv("PDF_FOLDER")  # default ./pdfs if not set
OUTPUT_FOLDER = "output"

os.makedirs(OUTPUT_FOLDER, exist_ok=True)

converter = DocumentConverter()

# --------------------------------------------------------------
# PDF extraction for all files in folder
# --------------------------------------------------------------

for filename in os.listdir(PDF_FOLDER):
    if filename.lower().endswith(".pdf"):
        pdf_path = os.path.join(PDF_FOLDER, filename)

        result = converter.convert(pdf_path)
        document = result.document

        # Save only dict (JSON), since chunking works with structure
        base_name = os.path.splitext(filename)[0]
        json_file = os.path.join(OUTPUT_FOLDER, f"{base_name}.json")

        with open(json_file, "w", encoding="utf-8") as f:
            json.dump(document.export_to_dict(), f, ensure_ascii=False, indent=2)

        print(f"✅ Extracted {filename} -> {json_file}")


