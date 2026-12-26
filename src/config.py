"""Every setting that is worth changing lives here."""
import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

# Files
DATA_DIR = Path(os.getenv("BRANDSTORY_DATA") or ROOT / "data")   # override to try the app on a scratch copy
PARSED_DIR = DATA_DIR / "parsed"
STORAGE_DIR = DATA_DIR / "storage"
EMBEDDING_CACHE = DATA_DIR / "embeddings.sqlite3"
TRACES = DATA_DIR / "traces.jsonl"       # what each step did for every question, for "manage.py why"
ALLOWED_TYPES = {".pdf", ".txt", ".md"}
MAX_FILE_BYTES = 25 * 1024 * 1024

# Models
EMBEDDING_MODEL = "gemini-embedding-001"
EMBEDDING_DIMS = 768
RERANKER_MODEL = "cross-encoder/ms-marco-MiniLM-L-6-v2"

# Parsing
MIN_PAGE_CHARS = 30          # a page with less text than this and a large picture is a scan
MAX_SCANNED_PAGES = 40       # each takes a few seconds to read
MAX_DESCRIBED_FIGURES = 12   # sent to Gemini in one request, only if the person asks for it
REPEAT_MIN_PAGES = 3         # shorter documents never lose lines as "repeated headers"
REPEAT_SHARE = 0.6

# Chunking, in reranker tokens. Its input limit is 512, shared by:
# question (100) + chunk header (40) + chunk body (320) + 3 separators = 463.
CHUNK_TOKENS = 320
HEADER_TOKENS = 40
OVERLAP_TOKENS = 48
ATTACHED_TOKENS = 120        # caption, notes and links that travel with every part of a table

# Words dropped from the end of a plan name, so "Growth Plan" and "Growth Retainer" match.
PLAN_WORDS = ("retainer", "plan", "package", "tier")

# Ranking
TOP_K = 20                   # candidates from each search
RRF_K = 60
RERANK_LIMIT = 20            # best of the merged list, scored by the reranker (the slowest local step)
MAX_PASSAGES = 5             # sent to the model
QUESTION_TOKENS = 100
# Check 1 refuses only when BOTH scores are below these. Refusing a good question loses the answer,
# while letting a bad one through costs one model call and check 2 still refuses it. So the first
# limit stays under every valid question measured on three sets of documents. See ARCHITECTURE.md 5.3.
DENSE_CUTOFF = 0.60          # embedding similarity
RERANK_CUTOFF = -10.7        # raw reranker score, not squeezed to 0-1

# Answering
ANSWER_MODEL = "gemini-3.5-flash-lite"
MAX_ANSWER_TOKENS = 4096     # a runaway reply is cut off here

# Which document category wins when two current documents disagree
FIELD_AUTHORITY = {"monthly_price": "pricing", "price": "pricing", "setup_fee": "pricing",
                   "minimum_term": "pricing", "refund_window": "policies"}
