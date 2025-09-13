# from typing import List
# import os
# import logging

# import lancedb
# from docling.chunking import HybridChunker
# from docling.document_converter import DocumentConverter
# from dotenv import load_dotenv
# from lancedb.embeddings import get_registry
# from lancedb.pydantic import LanceModel, Vector
# from openai import OpenAI
# from utils.tokenizer import OpenAITokenizerWrapper
# from pdf2image import convert_from_path
# from PIL import Image
# import google.generativeai as genai

# # --------------------------------------------------------------
# # Setup
# # --------------------------------------------------------------
# logging.basicConfig(level=logging.INFO)
# load_dotenv()

# # -------------------------------
# # Environment variables
# # -------------------------------
# OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
# GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
# POPPLER_PATH = os.getenv("POPPLER_PATH")  # optional, required on Windows

# if not OPENAI_API_KEY:
#     raise ValueError("OPENAI_API_KEY not found in .env")
# if not GEMINI_API_KEY:
#     raise ValueError("GEMINI_API_KEY not found in .env")

# # -------------------------------
# # Initialize clients
# # -------------------------------
# client = OpenAI()  # uses OPENAI_API_KEY
# tokenizer = OpenAITokenizerWrapper()
# MAX_TOKENS = 8191

# genai.configure(api_key=GEMINI_API_KEY)
# gemini_model = genai.GenerativeModel("gemini-1.5-flash")

# # --------------------------------------------------------------
# # Step 1: Convert PDF to text chunks
# # --------------------------------------------------------------
# converter = DocumentConverter()
# result = converter.convert("w2.pdf")

# chunker = HybridChunker(
#     tokenizer=tokenizer,
#     max_tokens=MAX_TOKENS,
#     merge_peers=True,
# )
# chunks = list(chunker.chunk(dl_doc=result.document))
# logging.info(f"✅ Extracted {len(chunks)} text chunks")

# # --------------------------------------------------------------
# # Step 2: Render PDF pages as images & interpret with Gemini
# # --------------------------------------------------------------
# class SimpleDocChunk:
#     def __init__(self, text, meta):
#         self.text = text
#         self.meta = type("Meta", (), {})()
#         self.meta.origin = meta["origin"]
#         self.meta.doc_items = meta.get("doc_items", [])
#         self.meta.headings = meta.get("headings", [])

# # Convert PDF pages to PIL.Images
# def pdf_to_images(pdf_file: str, dpi: int = 300) -> List[Image.Image]:
#     if POPPLER_PATH:
#         return convert_from_path(pdf_file, dpi=dpi, poppler_path=POPPLER_PATH)
#     else:
#         return convert_from_path(pdf_file, dpi=dpi)

# image_chunks = []
# pages_as_images = pdf_to_images("w2.pdf")

# for page_no, page_image in enumerate(pages_as_images, start=1):
#     try:
#         response = gemini_model.generate_content(
#             [page_image, "Describe this page. Include colors, objects, and any visible text."]
#         )
#         interpreted_text = response.text
#     except Exception as e:
#         logging.warning(f"Gemini interpretation failed for page {page_no}: {e}")
#         interpreted_text = "Image could not be interpreted."

#     image_chunks.append(
#         SimpleDocChunk(
#             interpreted_text,
#             {
#                 "origin": {"filename": "w2.pdf"},
#                 "doc_items": [],
#                 "headings": [f"Rendered Image page {page_no}"],
#             },
#         )
#     )

# logging.info(f"Extracted {len(image_chunks)} image interpretation chunks")

# # Merge text + image chunks
# chunks.extend(image_chunks)
# logging.info(f"Total chunks (text + image): {len(chunks)}")

# # --------------------------------------------------------------
# # Step 3: Create LanceDB table and embeddings
# # --------------------------------------------------------------
# db = lancedb.connect("data/lancedb")
# func = get_registry().get("openai").create(name="text-embedding-3-large")

# class ChunkMetadata(LanceModel):
#     filename: str | None
#     page_numbers: List[int] | None
#     title: str | None

# class Chunks(LanceModel):
#     text: str = func.SourceField()
#     vector: Vector(func.ndims()) = func.VectorField()
#     metadata: ChunkMetadata

# table = db.create_table("docling", schema=Chunks, mode="overwrite")

# # --------------------------------------------------------------
# # Step 4: Prepare chunks for LanceDB
# # --------------------------------------------------------------
# processed_chunks = []
# for chunk in chunks:
#     processed_chunks.append(
#         {
#             "text": chunk.text,
#             "metadata": {
#                 "filename": getattr(chunk.meta.origin, "filename", None),
#                 "page_numbers": [
#                     page_no
#                     for page_no in sorted(
#                         set(
#                             prov.page_no
#                             for item in getattr(chunk.meta, "doc_items", [])
#                             for prov in getattr(item, "prov", [])
#                         )
#                     )
#                 ]
#                 or None,
#                 "title": chunk.meta.headings[0] if chunk.meta.headings else None,
#             },
#         }
#     )

# # --------------------------------------------------------------
# # Step 5: Insert into LanceDB
# # --------------------------------------------------------------
# table.add(processed_chunks)
# logging.info(f"✅ Added {len(processed_chunks)} chunks (text + images) to LanceDB")
# logging.info("✅ File embedding generation complete. All text and image chunks are ready for search/Q&A.")




import os
import json
import logging
import gc
from dotenv import load_dotenv
from PIL import Image
from pdf2image import convert_from_path
import lancedb
from lancedb.embeddings import get_registry
from lancedb.pydantic import LanceModel, Vector
import google.generativeai as genai

# -------------------------
# Setup
# -------------------------
logging.basicConfig(level=logging.INFO)
load_dotenv()

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
POPPLER_PATH = os.getenv("POPPLER_PATH")
PDF_FOLDER = os.getenv("PDF_FOLDER", "./pdfs")
CHUNKS_FOLDER = "chunks"

if not OPENAI_API_KEY or not GEMINI_API_KEY:
    raise ValueError("Missing API keys in .env")

genai.configure(api_key=GEMINI_API_KEY)
gemini_model = genai.GenerativeModel("gemini-1.5-flash")

# -------------------------
# LanceDB Setup
# -------------------------
db = lancedb.connect("data/lancedb")
func = get_registry().get("openai").create(name="text-embedding-3-large")

class ChunkMetadata(LanceModel):
    filename: str | None
    page_numbers: list[int] | None
    title: str | None

class Chunks(LanceModel):
    text: str = func.SourceField()
    vector: Vector(func.ndims()) = func.VectorField()
    metadata: ChunkMetadata

# Append mode
if "docling" in db.table_names():
    table = db.open_table("docling")
    logging.info("Using existing LanceDB table")
else:
    table = db.create_table("docling", schema=Chunks, mode="create")
    logging.info("Created new LanceDB table")

# -------------------------
# Helper: Convert PDF pages to PIL images
# -------------------------
def pdf_to_images(pdf_file: str, dpi: int = 150):
    if POPPLER_PATH:
        return convert_from_path(pdf_file, dpi=dpi, poppler_path=POPPLER_PATH)
    return convert_from_path(pdf_file, dpi=dpi)

# -------------------------
# Process each chunk file
# -------------------------
for chunk_file in os.listdir(CHUNKS_FOLDER):
    if not chunk_file.endswith("_chunks.json"):
        continue

    base_name = chunk_file.replace("_chunks.json", "")
    chunk_path = os.path.join(CHUNKS_FOLDER, chunk_file)
    pdf_path = os.path.join(PDF_FOLDER, f"{base_name}.pdf")

    # -------------------------
    # Load text chunks safely
    # -------------------------
    try:
        with open(chunk_path, "r", encoding="utf-8") as f:
            text_chunks = json.load(f)
    except json.JSONDecodeError as e:
        logging.warning(f"Skipping {chunk_file} – JSON decode error: {e}")
        continue

    processed_chunks = []
    for chunk in text_chunks:
        processed_chunks.append({
            "text": chunk.get("text", ""),
            "metadata": {
                "filename": f"{base_name}.pdf",
                "page_numbers": chunk.get("metadata", {}).get("page_numbers", None),
                "title": chunk.get("metadata", {}).get("title", None)
            }
        })

    # -------------------------
    # Gemini image interpretation
    # -------------------------
    image_chunks = []
    try:
        pages = pdf_to_images(pdf_path, dpi=150)
        for page_no, page_image in enumerate(pages, start=1):
            try:
                page_image = page_image.resize((1024, 1024))
                response = gemini_model.generate_content(
                    [page_image, "Describe this page. Include colors, objects, and any visible text."]
                )
                interpreted_text = response.text
            except Exception as e:
                logging.warning(f"Gemini failed for {base_name} page {page_no}: {e}")
                interpreted_text = "Image could not be interpreted."

            image_chunks.append({
                "text": interpreted_text,
                "metadata": {
                    "filename": f"{base_name}.pdf",
                    "page_numbers": [page_no],
                    "title": f"Rendered Image page {page_no}"
                }
            })

    except Exception as e:
        logging.warning(f"Skipping image conversion for {base_name}: {e}")
    finally:
        if "pages" in locals():
            del pages
        gc.collect()

    # -------------------------
    # Merge text + image chunks
    # -------------------------
    all_chunks = processed_chunks + image_chunks

    # -------------------------
    # Insert into LanceDB
    # -------------------------
    if all_chunks:
        table.add(all_chunks)
        logging.info(f"{base_name}.pdf -> Added {len(all_chunks)} chunks to LanceDB")

    del processed_chunks, image_chunks, all_chunks
    gc.collect()

logging.info("All PDFs processed and embedded safely")
