"""Thread-safe JSON file persistence for the planner."""
import json
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DB_DIR = ROOT / "db"
DB_DIR.mkdir(exist_ok=True)
_LOCK = threading.RLock()
COLLECTIONS = ("users", "teams", "boards", "tasks")

def _path(collection):
    if collection not in COLLECTIONS:
        raise ValueError("Unknown collection")
    return DB_DIR / f"{collection}.json"

def read_all(collection):
    with _LOCK:
        path = _path(collection)
        if not path.exists():
            return []
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError) as exc:
            raise RuntimeError(f"Could not read {collection} storage") from exc
        if not isinstance(data, list):
            raise RuntimeError(f"Invalid storage format for {collection}")
        return data

def write_all(collection, rows):
    with _LOCK:
        path = _path(collection)
        temp = path.with_suffix(".json.tmp")
        temp.write_text(json.dumps(rows, indent=2, ensure_ascii=False), encoding="utf-8")
        temp.replace(path)

def now():
    from datetime import datetime, timezone
    return datetime.now(timezone.utc).isoformat(timespec="seconds")

def new_id():
    import uuid
    return str(uuid.uuid4())
