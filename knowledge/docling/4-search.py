# import lancedb

# # --------------------------------------------------------------
# # Connect to the database
# # --------------------------------------------------------------

# uri = "data/lancedb"
# db = lancedb.connect(uri)


# # --------------------------------------------------------------
# # Load the table
# # --------------------------------------------------------------

# table = db.open_table("docling")


# # --------------------------------------------------------------
# # Search the table
# # --------------------------------------------------------------

# result = table.search(query="what's docling?", query_type="vector").limit(3)
# result.to_pandas()







# import lancedb

# # --------------------------------------------------------------
# # Connect to the database
# # --------------------------------------------------------------

# uri = "data/lancedb"
# db = lancedb.connect(uri)


# # --------------------------------------------------------------
# # Load the table
# # --------------------------------------------------------------

# table = db.open_table("docling")


# # --------------------------------------------------------------
# # Search the table
# # --------------------------------------------------------------

# result = table.search(query="what's docling?", query_type="vector").limit(3)
# result.to_pandas()







import os
import lancedb
from dotenv import load_dotenv
from lancedb.embeddings import get_registry

# --------------------------------------------------------------
# 1. Load environment variables
# --------------------------------------------------------------
load_dotenv()
api_key = os.getenv("OPENAI_API_KEY")
if not api_key:
    raise ValueError("❌ OPENAI_API_KEY not found in environment!")
#print("✅ API key loaded from env:", api_key[:10] + "...")

# Register the key inside LanceDB registry
registry = get_registry()
registry.set_var("OPENAI_API_KEY", api_key)

# --------------------------------------------------------------
# 2. Connect to the database
# --------------------------------------------------------------
uri = "data/lancedb"
db = lancedb.connect(uri)

# --------------------------------------------------------------
# 3. Load the table
# --------------------------------------------------------------
table = db.open_table("docling")

# --------------------------------------------------------------
# 4. Search the table
# --------------------------------------------------------------

result = table.search(
    query="Tenali Rama", 
    query_type="vector"
).limit(3)

# --------------------------------------------------------------
# 5. Show results
# --------------------------------------------------------------
#print("✅ Search completed, rows found:", len(result.to_list()))
print(result.to_pandas())