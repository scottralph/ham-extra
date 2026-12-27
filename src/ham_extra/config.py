"""Study plan settings from data/config.json (committed defaults; edit freely)."""
import json
import os
from pathlib import Path

from .pool import ROOT

CONFIG_PATH = Path(os.environ.get("HAM_EXTRA_CONFIG", ROOT / "data" / "config.json"))
DEFAULTS = {"exam_date": None, "ready_by": None, "first_pass_days_before_ready": 21,
            "study_days_per_week": 7, "goal_rate": 0.9, "daily_questions": 10,
            "shuffle_choices": True,
            "new_per_day_goal": None}


def load(path: Path = None) -> dict:
    path = Path(path or CONFIG_PATH)
    return {**DEFAULTS, **(json.loads(path.read_text()) if path.exists() else {})}
