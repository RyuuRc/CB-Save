import os
import sys
from pathlib import Path


def resource_path(relative: str) -> Path:
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).parent))
    return base / relative


def data_dir() -> Path:
    if os.name == "nt":
        base = Path(os.getenv("LOCALAPPDATA", Path.home())) / "CB-Save"
    else:
        base = Path.home() / ".local" / "share" / "cb-save"
    base.mkdir(parents=True, exist_ok=True)
    return base


def find_logo() -> Path | None:
    for name in ("logo.ico", "logo.png", "logo.jpeg", "logo.jpg"):
        p = resource_path(f"assets/{name}")
        if p.exists():
            return p
    return None


DB_PATH = data_dir() / "history.db"