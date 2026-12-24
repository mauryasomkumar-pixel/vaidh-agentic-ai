import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

# Paths
BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = (BASE_DIR / ".." / "VAIDH_Agentic_AI_Data_230").resolve()

# Evaluation-only files (agent ko kabhi access nahi dena)
FORBIDDEN_FILES = {
    (DATA_DIR / "common" / "expected.json").resolve(),
    (DATA_DIR / "research" / "reference_evidence.json").resolve(),
}

# LLM Config
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")

# Local state (memory & traces)
STATE_DIR = BASE_DIR / "state"
STATE_DIR.mkdir(exist_ok=True)