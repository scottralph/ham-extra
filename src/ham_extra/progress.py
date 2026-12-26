"""Append-only attempt log plus Leitner-style spaced-repetition state derived from it.

The log (data/progress.jsonl, git-ignored) has one JSON object per answered question:
    {"ts": "2026-12-26T12:00:00+00:00", "id": "E1A01", "choice": "B", "correct": false, "mode": "study"}
State is recomputed from the log, so the log is the single source of truth.
"""
import datetime as dt
import json
import os
from pathlib import Path

from .pool import ROOT

PROGRESS_PATH = Path(os.environ.get("HAM_EXTRA_PROGRESS", ROOT / "data" / "progress.jsonl"))

# Days to wait before a question is due again, indexed by Leitner box (1..5).
INTERVALS = {1: 1, 2: 2, 3: 4, 4: 8, 5: 16}
MASTERED_BOX = 4


def now():
    return dt.datetime.now(dt.timezone.utc)


def load(path: Path = None):
    path = Path(path or PROGRESS_PATH)
    if not path.exists():
        return []
    return [json.loads(l) for l in path.read_text().splitlines() if l.strip()]


def record(qid, choice, correct, mode="study", path: Path = None, ts=None):
    path = Path(path or PROGRESS_PATH)
    path.parent.mkdir(parents=True, exist_ok=True)
    entry = {"ts": (ts or now()).isoformat(timespec="seconds"), "id": qid, "choice": choice,
             "correct": bool(correct), "mode": mode}
    with path.open("a") as f:
        f.write(json.dumps(entry) + "\n")
    return entry


def state(attempts):
    """Per-question state: box, due datetime, attempts, correct count, last result."""
    out = {}
    for a in attempts:
        if a.get("mode") == "formula":  # formula recall is tracked separately
            continue
        s = out.setdefault(a["id"], {"box": 0, "attempts": 0, "correct": 0, "last_correct": None, "last": None})
        s["attempts"] += 1
        s["correct"] += a["correct"]
        s["last_correct"] = a["correct"]
        s["last"] = dt.datetime.fromisoformat(a["ts"])
        s["box"] = min(max(s["box"], 1) + 1, 5) if a["correct"] else 1
    for s in out.values():
        s["due"] = s["last"] + dt.timedelta(days=INTERVALS[s["box"]])
    return out
