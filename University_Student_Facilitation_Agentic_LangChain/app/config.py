from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
KB_DIR = ROOT / "data" / "knowledge_base"
DB_PATH = ROOT / "data" / "memory.sqlite3"
OFFICE_FILE = ROOT / "data" / "office_directory.json"
TOP_K = 3
MAX_AGENTIC_ATTEMPTS = 2
EVIDENCE_THRESHOLD = 1.0
