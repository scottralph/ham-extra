"""Saved explanations (data/explanations.json): reuse them, and append extra detail on request.

    {"E5B04": {"text": "...", "sources": ["https://..."], "addenda": [{"ts": "...", "text": "..."}]}}
"""
import json
import os
from pathlib import Path

from .pool import ROOT
from .progress import now

PATH = Path(os.environ.get("HAM_EXTRA_EXPLANATIONS", ROOT / "data" / "explanations.json"))


def load(path: Path = None) -> dict:
    path = Path(path or PATH)
    return json.loads(path.read_text()) if path.exists() else {}


def save(qid: str, text: str, sources=(), add=False, path: Path = None):
    """Store the base explanation, or with add=True append more detail to an existing one."""
    path = Path(path or PATH)
    data = load(path)
    entry = data.get(qid)
    if add:
        if not entry:
            raise ValueError(f"no saved explanation for {qid} to add to")
        entry.setdefault("addenda", []).append({"ts": now().isoformat(timespec="seconds"), "text": text})
        entry["sources"] = list(dict.fromkeys(entry.get("sources", []) + list(sources)))
    else:
        data[qid] = {"text": text, "sources": list(sources), "addenda": entry.get("addenda", []) if entry else []}
    path.write_text(json.dumps(dict(sorted(data.items())), indent=1, ensure_ascii=False) + "\n")
    return data[qid]
