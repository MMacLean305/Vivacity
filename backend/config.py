import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def resolve_firebase_credentials_path(configured_path=None):
    configured_path = configured_path or os.getenv("FIREBASE_CREDENTIALS_PATH", "serviceAccountKey.json")
    path = Path(configured_path).expanduser()
    return path if path.is_absolute() else PROJECT_ROOT / path


FIREBASE_API_KEY = os.getenv("FIREBASE_API_KEY")
USDA_API_KEY = os.getenv("USDA_API_KEY")
USDA_BASE = "https://api.nal.usda.gov/fdc/v1"
