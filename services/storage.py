import hashlib
from pathlib import Path


def sha256_bytes(content: bytes) -> str:
    h = hashlib.sha256()
    h.update(content)
    return h.hexdigest()


def write_bytes_atomic(base_dir: str, filename: str, content: bytes) -> str:
    Path(base_dir).mkdir(parents=True, exist_ok=True)
    safe_name = filename.replace("\\", "_").replace("/", "_")
    path = Path(base_dir) / safe_name
    path.write_bytes(content)
    return str(path)
