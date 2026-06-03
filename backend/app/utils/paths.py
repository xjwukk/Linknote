from __future__ import annotations

import os
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[3]


def _path_from_env(name: str, default: Path) -> Path:
    value = os.environ.get(name, "").strip()
    if value:
        return Path(value).expanduser().resolve()
    return default


OUTPUT_ROOT = _path_from_env("LINKNOTE_OUTPUT_DIR", PROJECT_ROOT / "output")
TEMP_ROOT = _path_from_env("LINKNOTE_TEMP_DIR", PROJECT_ROOT / "temp")
LOG_ROOT = _path_from_env("LINKNOTE_LOG_DIR", PROJECT_ROOT / "logs")
MODELS_ROOT = _path_from_env("LINKNOTE_MODELS_DIR", PROJECT_ROOT / "models")

DOWNLOADS_DIR = OUTPUT_ROOT / "downloads"
