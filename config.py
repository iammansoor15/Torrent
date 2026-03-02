import os
from pathlib import Path

API_HOST = os.getenv("API_HOST", "0.0.0.0")
API_PORT = int(os.getenv("PORT", os.getenv("API_PORT", "8976")))

DEFAULT_DOWNLOAD_DIR = str(Path.home() / "Downloads")

BASE_DIR = Path(__file__).parent
STATE_DIR = BASE_DIR / "state"
SESSION_STATE_FILE = STATE_DIR / "session_state.dat"
RESUME_DATA_DIR = STATE_DIR / "resume_data"
SETTINGS_FILE = STATE_DIR / "settings.json"

ALERT_POLL_INTERVAL = 0.5

# Ensure directories exist
STATE_DIR.mkdir(exist_ok=True)
RESUME_DATA_DIR.mkdir(exist_ok=True)
