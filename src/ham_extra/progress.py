"""Append-only attempt log plus Leitner-style spaced-repetition state derived from it.

Calculation questions: once answered correctly in full ("proven"), later reviews ask only for the
formula (mode "formula"); a wrong formula un-proves it so the full calculation is asked again.

An entry with mode "flag" is not an answer: it marks the question "unsure" (a guess, or the user wants
another look), which resets it to the shortest review interval and halves its credit in the score estimate.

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
TROUBLE_MAX_INTERVAL = 4  # days; trouble questions return sooner, but never every day


def now():
    return dt.datetime.now(dt.timezone.utc)


def load(path: Path = None):
    path = Path(path or PROGRESS_PATH)
    if not path.exists():
        return []
    return [json.loads(l) for l in path.read_text().splitlines() if l.strip()]


def record(qid, choice, correct, mode="study", path: Path = None, ts=None, exam_id=None):
    path = Path(path or PROGRESS_PATH)
    path.parent.mkdir(parents=True, exist_ok=True)
    entry = {"ts": (ts or now()).isoformat(timespec="seconds"), "id": qid, "choice": choice,
             "correct": bool(correct), "mode": mode}
    if exam_id:
        entry["exam_id"] = exam_id
    with path.open("a") as f:
        f.write(json.dumps(entry) + "\n")
    return entry


def state(attempts):
    """Per-question state: box, due datetime, attempts, correct count, last result."""
    out = {}
    for a in attempts:
        if a.get("mode") == "flag":
            # "unsure": review again in a day, don't let the last answer count as solid knowledge
            if a["id"] in out:
                out[a["id"]].update(box=1, unsure=True, last=dt.datetime.fromisoformat(a["ts"]))
            continue
        formula = a.get("mode") == "formula"
        # A formula answer only counts once the calculation was "proven" by a correct full answer;
        # before that it is practice and is tracked separately (see report.formula_recall).
        if formula and not out.get(a["id"], {}).get("proven"):
            continue
        s = out.setdefault(a["id"], {"box": 0, "attempts": 0, "correct": 0, "lapses": 0, "proven": False,
                                     "unsure": False, "last_correct": None, "last": None})
        s["unsure"] = False  # a fresh answer clears an earlier flag
        if formula:
            s["proven"] = a["correct"]  # a wrong formula means: do the full calculation again next time
        elif a["correct"]:
            s["proven"] = True
        s["attempts"] += 1
        s["correct"] += a["correct"]
        s["last_correct"] = a["correct"]
        s["last"] = dt.datetime.fromisoformat(a["ts"])
        if a["correct"]:
            s["box"] = min(max(s["box"], 1) + 1, 5)
        else:
            s["lapses"] += 1
            # a slip on a well-known question costs two boxes, not everything; a new miss starts at box 1
            s["box"] = max(1, s["box"] - 2) if s["box"] >= 3 else 1
    for s in out.values():
        # "Trouble": missed repeatedly and mostly wrong. Review these somewhat sooner, but selection caps how many.
        s["trouble"] = s["lapses"] >= 3 or (s["attempts"] >= 4 and s["correct"] / s["attempts"] < 0.5)
        days = INTERVALS[s["box"]]
        s["due"] = s["last"] + dt.timedelta(days=min(days, TROUBLE_MAX_INTERVAL) if s["trouble"] else days)
    return out
