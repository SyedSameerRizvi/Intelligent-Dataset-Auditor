import io
import pandas as pd


def read_csv_bytes(content: bytes) -> pd.DataFrame:
    # Safe-ish defaults; in real pipelines you may add dialect handling.
    return pd.read_csv(io.BytesIO(content))


def read_json_bytes(content: bytes) -> pd.DataFrame:
    # Support JSON lines or JSON array.
    text = content.decode("utf-8", errors="replace").strip()
    if not text:
        raise ValueError("Empty JSON payload")

    if text[0] == "[":
        return pd.read_json(io.StringIO(text), orient="records")
    # Assume JSONL
    return pd.read_json(io.StringIO(text), lines=True)
