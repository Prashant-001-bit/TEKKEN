"""Application configuration.

Configuration is intentionally small for the MVP, but keeping it in one place
means the application can move from a local SQLite database to a managed
database without changing route code.
"""

import os
from pathlib import Path

from dotenv import load_dotenv


PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DATABASE_PATH = PROJECT_ROOT / "bugbounty.db"
load_dotenv(PROJECT_ROOT / ".env")


def get_database_path() -> Path:
    """Return the configured SQLite path or the project-local default."""

    configured_path = os.getenv("BUGBOUNTY_DB_PATH", "").strip()
    return Path(configured_path).expanduser() if configured_path else DEFAULT_DATABASE_PATH
