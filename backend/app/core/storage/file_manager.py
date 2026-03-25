from pathlib import Path

from app.utils.paths import OUTPUT_ROOT


def ensure_task_dirs(task_id: str) -> dict[str, Path]:
    base = OUTPUT_ROOT / task_id
    directories = {
        "base": base,
        "raw": base / "raw",
        "extracted": base / "extracted",
        "ai": base / "ai",
        "rendered": base / "rendered",
    }
    for path in directories.values():
        path.mkdir(parents=True, exist_ok=True)
    return directories

