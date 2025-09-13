# from docling.chunking import HybridChunker
# from docling.document_converter import DocumentConverter
# from dotenv import load_dotenv
# from openai import OpenAI
# from utils.tokenizer import OpenAITokenizerWrapper

# load_dotenv()

# # Initialize OpenAI client (make sure you have OPENAI_API_KEY in your environment variables)
# client = OpenAI()


# tokenizer = OpenAITokenizerWrapper()  # Load our custom tokenizer for OpenAI
# MAX_TOKENS = 8191  # text-embedding-3-large's maximum context length


# # --------------------------------------------------------------
# # Extract the data
# # --------------------------------------------------------------

# converter = DocumentConverter()
# result = converter.convert("w2.pdf")


# # --------------------------------------------------------------
# # Apply hybrid chunking
# # --------------------------------------------------------------

# chunker = HybridChunker(
#     tokenizer=tokenizer,
#     max_tokens=MAX_TOKENS,
#     merge_peers=True,
# )

# chunk_iter = chunker.chunk(dl_doc=result.document)
# chunks = list(chunk_iter)

# len(chunks)












import os
import json
import gc
from dotenv import load_dotenv
from docling.chunking import HybridChunker
from docling.document_converter import DocumentConverter
from utils.tokenizer import OpenAITokenizerWrapper

# -------------------------
# Load environment variables
# -------------------------
load_dotenv()
PDF_FOLDER = os.getenv("PDF_FOLDER", "./pdfs")
CHUNKS_FOLDER = "chunks"
os.makedirs(CHUNKS_FOLDER, exist_ok=True)

# -------------------------
# Setup tokenizer and chunker
# -------------------------
tokenizer = OpenAITokenizerWrapper()
MAX_TOKENS = 8191
chunker = HybridChunker(
    tokenizer=tokenizer,
    max_tokens=MAX_TOKENS,
    merge_peers=True,
)
converter = DocumentConverter()

# -------------------------
# Helper: convert meta to JSON-safe dict
# -------------------------
def serialize_meta(meta):
    if meta is None:
        return {}
    data = {}
    for k, v in meta.__dict__.items():
        try:
            # Try to convert nested objects recursively
            if isinstance(v, list):
                data[k] = [serialize_meta(item) if hasattr(item, "__dict__") else item for item in v]
            elif hasattr(v, "__dict__"):
                data[k] = serialize_meta(v)
            else:
                data[k] = v
        except Exception:
            data[k] = str(v)
    return data

# -------------------------
# Process each PDF one at a time
# -------------------------
for pdf_file in os.listdir(PDF_FOLDER):
    if not pdf_file.endswith(".pdf"):
        continue

    base_name = os.path.splitext(pdf_file)[0]
    pdf_path = os.path.join(PDF_FOLDER, pdf_file)

    try:
        # Convert PDF to Document
        result = converter.convert(pdf_path)
        document = result.document

        # Chunk the document
        chunks = list(chunker.chunk(dl_doc=document))

        # Convert chunks into JSON-safe format
        chunk_dicts = []
        for c in chunks:
            chunk_dicts.append({
                "id": getattr(c, "id", None),
                "text": c.text,
                "metadata": serialize_meta(getattr(c, "meta", None))
            })

        # Save chunks
        chunk_file = os.path.join(CHUNKS_FOLDER, f"{base_name}_chunks.json")
        with open(chunk_file, "w", encoding="utf-8") as f:
            json.dump(chunk_dicts, f, ensure_ascii=False, indent=2)

        print(f"✅ Chunked {pdf_file} -> {chunk_file} ({len(chunks)} chunks)")

    except Exception as e:
        print(f"❌ Failed to process {pdf_file}: {e}")

    finally:
        # Free memory
        del result, document, chunks, chunk_dicts
        gc.collect()
